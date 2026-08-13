## Why

Research-Augmented Generation works end-to-end. Verified 2026-08-12 through the admin
Regenerate button's own endpoint (`POST /admin/content/{id}/generate` → `202` → run
`dcc14106`): pack `4b8ee3be @ 0.115` resolved, 16 citations all `method=research`, 16 distinct
evidence chunks, provenance `mode=research`, draft-first held (lesson stayed `published`, live
sections byte-identical, open drafts 0 → 1).

**The engine is done. The product control is missing.** Turning research on today means editing
`.env` and restarting the backend. That is not something an admin can or should do, and it was
mistaken for a broken feature: a lesson was regenerated from the UI, the system honestly reported
`STANDARD GENERATION`, and the natural reading was "research is broken" when the truth was
"research is switched off, on a framework that has no pack anyway".

**The root cause is that `RESEARCH_ENABLED` carries two unrelated jobs at once:**

1. *Platform safety* — an operator's emergency switch to shut the whole subsystem down.
2. *Product configuration* — whether the business wants research-grounded authoring on.

Because they are the same flag, three things go wrong:

- **The only on-switch is a developer-level file.** No admin surface can enable the feature.
- **A product action is blocked by a safety flag.** With `RESEARCH_ENABLED=false` the admin UI
  refuses even to *build* a pack. Building a pack is an authoring decision; it is not the thing
  an emergency switch should be preventing.
- **The flag is read independently in several places** (`generation_workflow._ground_source_step`,
  the pack-build endpoint, `_usable_research_pack`, the new provenance endpoint). Each site
  re-derives the answer, which is exactly how the kill switch failed once already: Phase 1 shipped
  with `RESEARCH_ENABLED=false` still allowing base retrieval to read ready packs, so the switch
  was not actually a switch. Adding a second source of truth to that pattern without consolidating
  it would reproduce the bug with more moving parts.

Now, because the feature is proven and the next thing an operator will reach for is the toggle.

## What Changes

Introduce a **three-tier resolution** for "should this run use research?", with one resolver that
every caller uses.

1. **`RESEARCH_ENABLED` (env) becomes an emergency kill switch ONLY, and can only force OFF.**
   `false` ⇒ hard off, and nothing — no DB row, no admin action, no per-framework setting — can
   re-enable it. `true` ⇒ delegate to the admin setting. This mirrors the rule the licence policy
   already follows (`RESEARCH_ALLOWED_LICENSES` can only *narrow* the registry's permitted set,
   never widen it), so it is an existing house rule applied to a second switch rather than a new
   concept to learn. **Its production default flips to `true`**, because it stops being the
   on-switch: leaving it `false` in prod would make the admin toggle inert and reintroduce exactly
   today's confusion.
2. **A DB-backed platform setting becomes the product on/off**, readable and writable by an admin
   from the UI. This is what an operator flips day to day.
3. **Per-pack `is_disabled` stays the framework-level control** — it already exists
   (`POST /admin/research/packs/{id}/disable` / `/enable`) and needs no behavioural change, only
   to be surfaced properly in the Learning Path admin UI.

**One resolver, three consumers.** A single function answers the question, and generation, pack
build and provenance all call it instead of reading `settings.RESEARCH_ENABLED` directly. A grep
for `settings.RESEARCH_ENABLED` outside that resolver becomes a test failure, in the same spirit as
the existing AST check that keeps native LangChain provider classes out of everything but
`llm_service.py`.

Generation behaviour itself does not change. Research remains **automatic and fail-open**: platform
on + framework has a `ready`, non-disabled pack ⇒ the lesson is research-grounded; otherwise the
existing seed/dataset path runs, unchanged and byte-identical.

**Explicitly out of scope:** any change to retrieval, ranking, licence policy, the research
workflow, the evidence prompts, the MCQ anchoring gate, or the provenance endpoint's response shape.
This change moves a decision; it does not touch what happens after the decision is `yes`.

## Capabilities

### New Capabilities
- `research-control`: how the platform decides whether research-augmented generation is active —
  the env kill switch, the DB-backed admin setting, the per-framework pack control, their
  precedence, the single resolver every consumer must use, and the admin surface that exposes them.

### Modified Capabilities
None as a delta spec — deliberately, and this needs stating because it looks like an omission.

The behaviour being changed (pack creation gated on `RESEARCH_ENABLED`; the env flag read at each
grounding call site) is specified in the **unarchived** Phase 1 change
`research-augmented-generation`, under `research-packs` and `rag-grounding`. Neither capability has
research requirements in `openspec/specs/` yet, so a MODIFIED delta would have no baseline to modify
and would validate against nothing.

Instead `research-control` **owns the gating decision** for all three consumers (generation, pack
build, provenance) as ADDED requirements. When Phase 1 is archived, its `research-packs` /
`rag-grounding` deltas must be reconciled so the gating requirement lives in `research-control` only
— tracked as a task here rather than left to be discovered later.

## Impact

**Backend**
- `app/core/config.py` — `RESEARCH_ENABLED` semantics documented as kill-switch-only; production
  default becomes `true`.
- **New** `app/services/research_control.py` (or equivalent) — the single resolver.
- **New** persistence for the platform setting. There is **no general app-settings table today**,
  so this needs either a new table or a narrow research-settings row; the design must choose and
  justify one. New tables are auto-created by `create_all`, so a migration for it must be guarded
  with `inspect().has_table` and declare `server_default` on the model, per the hybrid-schema rule.
- `app/services/generation_workflow.py` — `_ground_source_step` / `_usable_research_pack` call the
  resolver.
- `app/api/v1/admin.py` — research trigger gated on the resolver; new read/write endpoints for the
  setting; provenance reports the *resolved* state, not the raw flag.
- Caching: the resolver is consulted per generation run, so it must not become a per-LLM-call DB
  hit; the design must state the caching and invalidation approach.

**Frontend**
- A Research control in the admin settings area (toggle + current resolved state, including *why*
  it is off when the env kill switch is the reason — an admin must not be left toggling a control
  that cannot take effect).
- Learning Path admin: surface the existing pack Build / Rebuild / Enable / Disable actions.
- The existing `🧠 RESEARCH GROUNDED` badge and Grounding panel are unchanged.

**Operational**
- `.env.example` and `docs/ops/` updated: env = break-glass, admin UI = normal operation.
- An operator flipping the env switch off must see the admin UI reflect that, not silently disagree
  with it.

**Not affected**
- Learner surfaces. Existing lessons, drafts, citations and provenance rows. Tavily/Jina usage,
  which happens only at pack *build* time — lesson generation makes no network calls, so this
  change alters no external spend per lesson.
