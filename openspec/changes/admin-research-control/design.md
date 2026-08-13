## Context

Research-Augmented Generation is implemented (Phase 1, 55/57) and its generation-quality follow-up
is complete (Phase 2, 41/41). End-to-end verification through the admin Regenerate endpoint on
2026-08-12 produced run `dcc14106`: 16 research citations, 16 evidence chunks, `mode=research`,
draft-first intact.

The remaining gap is control, not capability. `RESEARCH_ENABLED` is read directly at these sites
today:

- `generation_workflow._ground_source_step` — decides whether to attempt research grounding.
- `api/v1/admin.trigger_research_pack` — refuses to build a pack when false.
- `api/v1/admin.get_lesson_provenance` — reports it to the UI as context.
- (`datasource_service` retrieval reads pack rows; the `_excluded_source_ids` filter is what keeps a
  non-`ready` pack out, independent of the flag.)

Two constraints shape the design, both learned the hard way in Phase 1:

- **A switch that is re-derived per call site is not a switch.** Phase 1 shipped with
  `RESEARCH_ENABLED=false` while base retrieval still read ready packs, so the kill switch did not
  kill. It was found by a rollout probe, not by review. Adding a *second* source of truth (a DB row)
  on top of the current pattern multiplies that failure mode.
- **Research must stay fail-open.** A missing/disabled/stale/not-ready pack, or any retrieval error,
  falls back to the existing seed-or-dataset path; a research failure must never set
  `generation_status = failed`. A control layer that can throw, block, or hang is therefore a
  correctness risk to *all* generation, including the 24 of 25 Learning Paths that have no pack.

## Goals / Non-Goals

**Goals:**
- An admin can turn research-grounded authoring on and off from the UI, with no `.env` edit and no
  backend restart.
- `RESEARCH_ENABLED` becomes an operator break-glass switch that can only ever force OFF.
- Exactly one function answers "is research active (for this framework)?", and every consumer calls
  it. Direct reads of `settings.RESEARCH_ENABLED` outside it fail a test.
- The resolved state — and *why* it is off — is visible in the admin UI.
- Generation behaviour for a research-active run and for a non-research run is unchanged.

**Non-Goals:**
- No change to retrieval, trust ranking, licence policy, the research DBOS workflow, the evidence
  prompts, the MCQ anchoring gate, or the provenance response shape.
- No per-framework "research on/off" *setting*. The per-pack `is_disabled` flag already provides
  framework-level control; a second framework-level knob would be a fourth tier with no new power.
- No per-lesson override. Out of scope until an author actually asks for one.
- No general-purpose feature-flag framework. One setting, resolved narrowly.
- No scheduled/automatic pack rebuilds.

## Decisions

### D1 — Precedence: env can only narrow, never widen

```
RESEARCH_ENABLED=false  ->  OFF, unconditionally. Nothing can re-enable it.
RESEARCH_ENABLED=true   ->  the DB setting decides.
    DB setting off      ->  OFF (product decision).
    DB setting on       ->  per-framework: a `ready`, non-disabled pack must exist.
```

Chosen because it is the rule this codebase already uses for the other research switch:
`RESEARCH_ALLOWED_LICENSES` can only narrow the registry's permitted set, never widen it. One
precedence idiom for both switches means an operator does not have to remember two.

*Alternative rejected — "DB setting wins, env is just a default":* then an emergency shutdown could
be silently undone by a stale DB row or by an admin who does not know an incident is in progress.
A break-glass switch that another surface can override is not a break-glass switch.

*Alternative rejected — env removed entirely:* an operator needs a way to stop the subsystem without
DB access, which is exactly the situation (bad data, runaway behaviour) where DB writes are least
trustworthy.

### D2 — `RESEARCH_ENABLED` defaults to `true` in production

It currently defaults to `false` because it *was* the on-switch and the feature was unproven. Once
it is kill-switch-only, leaving it `false` makes the admin toggle inert and recreates today's
confusion in a worse form: an admin flips the UI control, nothing happens, and there is no error to
read. The DB setting carries the "off by default" caution instead — **it ships defaulting to off**,
so the observable behaviour on deploy is unchanged (research inactive) while the *reason* moves to a
surface an admin can see and change.

### D3 — One resolver, returning a reason, never raising

```python
@dataclass(frozen=True)
class ResearchState:
    active: bool          # platform-level: may research be used at all?
    reason: str           # "kill_switch" | "platform_disabled" | "no_pack" | "pack_disabled" | "active"
    pack: DataSource | None = None
```

- `research_state(db)` — platform-level.
- `research_state_for_framework(db, framework_id)` — platform + pack resolution, wrapping the
  existing `_usable_research_pack`.

Returning a **reason** rather than a bare boolean is what lets the admin UI say "off because the
platform kill switch is engaged" instead of showing a toggle that looks broken, and lets provenance
explain a `standard` lesson. This is the same lesson as the Lucy error codes: a caller that cannot
distinguish "quota exhausted" from "crashed" renders both identically and misleads.

**The resolver must never raise.** A DB error while reading the setting resolves to the platform
default and logs, because a control-plane failure must not fail generation for the 24 paths that
never wanted research. Fail-open is preserved end to end.

### D4 — Storage: a narrow, single-row settings table, not a generic KV store

`platform_settings` with one row per named setting (`key`, `bool_value`/`json_value`,
`updated_by`, `updated_at`), seeded with `research_enabled = false`.

Chosen over a generic feature-flag service (overkill for one flag) and over a column on an existing
table (there is no natural owner; bolting it onto `technologies` or similar is the kind of
convenience that becomes a schema smell).

Two repo rules apply and are easy to get wrong here:
- **New tables are auto-created by `create_all` on startup, and CD starts the backend *before*
  running migrations.** So the migration must guard with `inspect().has_table(...)` and return
  early, or the deploy dies with `DuplicateTable` *after* the new code is live — the exact 2026-07-19
  Stage 3 failure.
- **Declare `server_default` on the model, not only in the migration**, or `create_all` and Alembic
  build silently different schemas from the same model.

`updated_by` is included because turning research on has cost implications at pack-build time; who
flipped it is worth knowing.

### D5 — Caching: read once per generation run, not per LLM call

The resolver is called at the start of a run (`_ground_source_step`) and by the admin surfaces. It
must NOT be consulted inside the per-section or per-slot loops — that is ~40–50 calls per lesson and
would put a DB read on the hot path for no benefit, since the answer cannot meaningfully change
mid-lesson.

Deliberately **no in-process cache with a TTL** in this change: a TTL means an admin flips the toggle
and it appears not to work for N seconds, which is the same "is it broken?" confusion this change
exists to remove. One indexed single-row read per run is cheap. If a hot path is later found, that
is its own change with its own measurement.

### D6 — Pack build gated on the resolved state, with distinguishable refusals

`trigger_research_pack` currently refuses when `RESEARCH_ENABLED` is false. It will instead consult
the resolver and return **different, machine-readable refusals**: kill switch engaged vs platform
disabled. The admin UI can then offer "enable research" for the second and must not for the first.
Today both look like one flat refusal, which is what made a product action feel like a bug.

### D7 — Provenance reports the resolved state

`GET /admin/content/{id}/provenance` keeps its response shape and its existing rule — `mode` is
derived from the lesson's own citations, never from any flag. The `research_enabled` field starts
carrying the *resolved* platform state plus its reason, so the Grounding panel can explain a
`standard` lesson accurately ("platform research is disabled" vs "this framework has no pack").

## Risks / Trade-offs

- **A second source of truth for one decision could drift from the env flag.** → D1 makes the
  relationship strictly hierarchical (env narrows), D3 funnels every consumer through one resolver,
  and a test asserts no module outside it reads `settings.RESEARCH_ENABLED`.
- **Flipping the env default to `true` (D2) changes what a fresh deploy permits.** → The DB setting
  ships `false`, so observable behaviour on deploy is identical to today (research inactive). The
  acceptance criteria must prove that, not assume it.
- **A control-plane bug could break ALL generation, including the 24 dataset-less paths.** → The
  resolver cannot raise (D3), is not on the per-call hot path (D5), and the acceptance criteria
  include a seed-grounded lesson generating byte-identically with the setting off, on, and with the
  DB read failing.
- **An admin turning research on has real cost consequences** (pack builds hit Tavily/Jina). → The
  toggle enables *grounding*; it does not build packs. Building stays an explicit per-framework
  action, and `updated_by` records who enabled it.
- **Migration/`create_all` race on the new table.** → D4's guarded migration; verified by building
  the schema both ways and diffing, as Phase 1 did for its own migration.
- **An operator engages the kill switch and the admin UI still shows "on".** → The UI renders the
  *resolved* state with its reason, never the raw DB row.

## Migration Plan

1. Model + guarded migration for `platform_settings`, seeded `research_enabled = false`. Deploys
   alone and changes nothing observable.
2. Resolver + the CI test banning direct `settings.RESEARCH_ENABLED` reads. Consumers switched over
   one at a time; each is behaviour-preserving while the DB setting is false and env is false.
3. Flip the `RESEARCH_ENABLED` production default to `true` **in the same release as step 2**, since
   before step 2 that would enable research platform-wide and after it is inert until an admin acts.
4. Admin endpoints, then the UI control.
5. Surface the existing pack Build/Enable/Disable actions in the Learning Path admin.

**Rollback:** set `RESEARCH_ENABLED=false` — by construction (D1) that is a total shutdown regardless
of DB state, so the emergency path is the pre-existing one and does not depend on any of this
change's new code working.

## Open Questions

- Should the admin setting be **global only**, or global + per-technology? Global only in this
  change; per-technology has no requester yet and adds a tier.
- Should enabling research offer to build packs for frameworks that lack one? Tempting, but it turns
  one toggle into a bulk network/spend operation. Recommend not in this change.
- Does the setting belong in an existing admin settings page, or a new one? Depends on whether an
  admin settings surface already exists; resolve while implementing rather than guessing here.
