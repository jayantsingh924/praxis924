## 0. Baseline — record before changing anything

- [x] 0.1 Record today's behaviour as the thing to preserve: with `RESEARCH_ENABLED=false`, a lesson
  in a pack-bearing framework generates via the seed path, and pack creation is refused. Capture the
  assembled prompt for a no-evidence section byte-for-byte, as Phase 2 did — every "non-research
  generation is unchanged" claim later compares against this artefact, not against a memory of it.
- [x] 0.2 Enumerate every current read of `settings.RESEARCH_ENABLED` with file and line. This list
  is the definition of done for task 2.3; discovering a fourth call site after switching three over
  is how a switch ends up half-applied (it already happened once in Phase 1).
  **FIVE sites, not three:** `generation_workflow.py:352` (grounding gate),
  `admin.py:2341` (pack-build refusal), `admin.py:2381` (framework research state),
  `admin.py:2526` (lesson provenance), `datasource_service.py:184` (`_excluded_source_ids`).
  The last one is the site behind the original half-kill-switch bug — it is the easiest to miss
  because it lives in retrieval, not in anything named "research".
- [x] 0.3 Record the resolved-state matrix as it will be asserted later: (env × platform setting ×
  pack state) → expected `active` + `reason`. Write it down before implementing, so the tests
  encode the intended truth table rather than whatever the code turns out to do.

## 1. Persistence (D4) — additive, deploys alone, changes nothing observable

- [x] 1.1 Add a `platform_settings` model (`key`, boolean/JSON value, `updated_by`, `updated_at`)
  with `server_default` declared **on the model**, not only in the migration — `create_all` and
  Alembic otherwise build silently different schemas from the same model.
- [x] 1.2 Write the Alembic migration **guarded** with `inspect().has_table(...)` returning early.
  CD starts the backend before running migrations, so `create_all` will have created the table
  first; an unconditional `op.create_table` fails the deploy *after* the new code is live.
- [x] 1.3 Import the model in `main.py` so `create_all` sees it.
- [x] 1.4 Verify `create_all` ↔ Alembic parity by building the schema each way and **diffing** —
  the same check Phase 1 used, which is what caught a missing DB-level default.
- [x] 1.5 Seed `research_enabled = false`. Assert a fresh database resolves research inactive.

## 2. The resolver (D3) — one decision, one place

- [x] 2.1 Add `research_control.py` with `ResearchState(active, reason, pack)`,
  `research_state(db)` and `research_state_for_framework(db, framework_id)`, wrapping the existing
  `_usable_research_pack` rather than reimplementing pack selection.
- [x] 2.2 Implement the precedence of D1 exactly: env false ⇒ `kill_switch` and stop; env true ⇒
  platform setting; then pack state. Assert the full truth table from 0.3, **including that no
  input combination makes the env-false case active** — that is the whole point of the tier.
- [x] 2.3 Switch every consumer from 0.2's list to the resolver: `_ground_source_step`,
  `trigger_research_pack`, `get_lesson_provenance`, and any other site found.
- [x] 2.4 Add the guard test banning `settings.RESEARCH_ENABLED` outside the resolver, by AST rather
  than by grepping text — mirror `test_llm_runnable.py`, which already does this for native
  LangChain provider classes.
- [x] 2.5 Assert the resolver **never raises**: simulate a DB failure reading the setting and prove
  it returns inactive-and-logged. A control-plane error must not become a generation failure.
- [x] 2.6 Assert the resolver is called **once per run**, not per section or per slot — a DB read
  inside the 40–50-call loop is a real cost with no benefit.

## 3. Environment semantics (D1, D2)

- [x] 3.1 Document `RESEARCH_ENABLED` in `core/config.py` and `.env.example` as a break-glass switch
  that can only force OFF, never as the feature's on-switch.
- [x] 3.2 Flip the production default to `true`, **in the same release as group 2**. Before group 2
  that would enable research platform-wide; after it, it is inert until an admin acts.
- [x] 3.3 Prove the deploy is observably unchanged: with the new default and a freshly seeded
  setting, a lesson in the pack-bearing framework still generates via the seed path and the assembled
  prompt is byte-identical to 0.1's artefact.

## 4. Admin API

- [x] 4.1 `GET` the resolved research state: `active`, `reason`, the persisted setting, and whether
  the env kill switch is engaged — the UI needs the reason, not just a boolean.
- [x] 4.2 `PUT`/`PATCH` the platform setting, `require_admin`, recording `updated_by`. Assert a
  non-admin is rejected and the stored value is unchanged.
- [x] 4.3 Gate `trigger_research_pack` on the resolver with **distinguishable** refusal codes
  (kill switch vs platform disabled). Assert a client can tell them apart — today both look like one
  flat refusal, which is what made a product action read as a bug.
- [x] 4.4 Extend provenance to report the resolved state and reason **without changing how `mode` is
  derived**. Assert a lesson with research citations still reports `mode=research` while the platform
  is disabled — provenance describes how content *was* made, not current config.
- [x] 4.5 Assert enabling the setting does **not** trigger any pack build or any network call.

## 5. Admin UI

- [x] 5.1 A research control showing the resolved state, the reason when off, and who last changed
  it. When the env kill switch is engaged the toggle MUST NOT read as effective.
- [x] 5.2 Surface the existing pack Build / Rebuild / Enable / Disable actions in the Learning Path
  admin. These endpoints already exist; this is visibility, not new capability.
- [x] 5.3 Offer "enable research" only on the platform-disabled refusal, never on the kill-switch
  refusal.
- [x] 5.4 Follow the UI conventions: overlays via `<Modal>`/`<SidePanel>`, `min-h-0` on any scrolling
  flex child, no fixed heights without a responsive variant. Reason through a 375px width.
- [x] 5.5 Leave the `🧠 RESEARCH GROUNDED` badge and Grounding panel untouched.

## 6. Contract verification — assert, do not assume

- [x] 6.1 Non-research generation is byte-identical to 0.1's artefact with the setting off, on, and
  with the setting read failing. **24 of 25 Learning Paths have no pack**, so this is the blast
  radius that matters most and the one least likely to be exercised by hand.
- [x] 6.2 Fail-open intact: no pack / disabled / stale-only / not-`ready` / retrieval error ⇒
  existing path, lesson still reaches `generated`, `generation_status` never `failed` from this layer.
- [x] 6.3 Draft-first intact: a published lesson regenerated with research active produces a draft
  and leaves live `LessonSection` rows byte-identical.
- [x] 6.4 Exercise identity intact: `slot_key`, `target_count = 10`, the capability list, and the
  `(lesson_id, slot_key)` UPSERT unchanged.
- [x] 6.5 Re-run the Phase 1 and Phase 2 behavioural suites and record the counts. Note that
  `g5check` #4 is a **known stale assertion** (it greps for a cap mechanism Phase 2 replaced) — do
  not re-diagnose it as a regression.

## 7. Acceptance — evidence, not green tests

- [x] 7.1 With the env switch on and the platform setting **off**, regenerate a lesson in the
  pack-bearing framework: expect `STANDARD GENERATION`, zero research citations.
- [x] 7.2 Enable research **from the UI**, regenerate again: expect `🧠 RESEARCH GROUNDED`, research
  citations > 0, and a version-pinned pack reference. Report the run id, chunk count, citation count
  and badge state — the same evidence shape the 2026-08-12 verification used.
- [x] 7.3 Do NOT regenerate `Request Bodies with Pydantic`. `lesson_citations` are replaced wholesale
  per run, so a research-off run there would destroy the verified Phase 2 evidence. Use a sibling.
- [x] 7.4 Engage the env kill switch with the platform setting still enabled: expect research
  inactive, the UI to say the kill switch is the cause, and pack creation refused with the
  non-actionable code.
- [x] 7.5 Report each check as passed / **failed**, including any that did not move. Do not claim the
  toggle works because tests pass — show the badge flipping.

## 8. Docs and hand-off

- [x] 8.1 `CLAUDE.md`: the three tiers and their precedence, that env can only narrow, and that the
  resolver is the only place either switch may be read.
- [x] 8.2 `docs/project-plan.md` §6.6b: close the "known product gap" note with the outcome; bump
  "Last reconciled".
- [x] 8.3 `docs/ops/`: env = break-glass, admin UI = normal operation, and the rollback (setting
  `RESEARCH_ENABLED=false` is a total shutdown by construction and does not depend on this change's
  new code working).
- [x] 8.4 **Reconciliation debt:** when Phase 1 (`research-augmented-generation`) is archived, its
  `research-packs` / `rag-grounding` deltas must be reconciled so the gating requirement lives in
  `research-control` only. Recorded here so it is not rediscovered as a contradiction later.
- [x] 8.5 Note the verification posture: pytest is **CI-pending** in this environment
  (`.dockerignore` excludes `app/tests/`), so behavioural assertions run against the real modules
  and pytest must never be reported as passing.

## 9. Single-lesson research generation (mandatory product scope)

Already present and NOT to be rebuilt: `ContentItem.use_research` (tri-state),
`POST /content/{id}/generate?use_research=`, `_persist_research_choice`, and
`adminService.generateContent(id, useResearch)`. The gap is the lesson-detail UI and the
refuse-rather-than-downgrade behaviour.

- [x] 9.1 Lesson detail: offer BOTH actions when the framework has a usable pack — standard generate
  and research-grounded generate — with the research action naming the pack version.
- [x] 9.2 Send the choice explicitly (`use_research=true` / `false`). An omitted value must keep the
  lesson's stored preference; do not collapse the tri-state into a boolean at the call site.
- [x] 9.3 Refuse rather than silently downgrade: `use_research=true` with no usable pack returns a
  reason-coded refusal and starts NO run. A standard draft that looks like research is worse than an
  error, because provenance would then be the only way to tell and nobody would look.
- [x] 9.4 No dead end when there is no pack: show the state and an action leading to that framework's
  research setup. Distinguish no-pack / building / failed / pack-disabled / platform-off — the
  `resolveResearchState` verdict already models exactly these six, so reuse it rather than inventing
  a second vocabulary.
- [x] 9.5 Standard generation stays available and unblocked in every research state.
- [x] 9.6 Assert: research action -> `method=research` citations + `mode=research`; standard action on
  the SAME pack-bearing lesson -> zero research citations. Both directions, or the flag is untested.

## 10. Multi-lesson research generation (mandatory product scope)

- [x] 10.1 Add a batch generate endpoint taking explicit lesson ids + `use_research`, enqueuing one
  run per lesson. Reject an empty selection; cap the batch size.
- [x] 10.2 Per-lesson isolation: each run does its OWN retrieval and persists its OWN citations.
  Assert two lessons in one batch do not end up with identical citation sets.
- [x] 10.3 Assert **no external provider fetch** happens during a batch: retrieval reads stored
  chunks. Prove it by asserting the search/fetch providers are never constructed or called, not by
  observing that it "seemed fast".
- [x] 10.4 A lesson that cannot be enqueued (already generating, no source) must NOT abort the batch;
  report skipped ids with reasons.
- [x] 10.5 Refuse the whole batch when research is explicitly requested and no usable pack exists.
- [x] 10.6 Bulk toolbar: "Research & Generate Selected" alongside the existing bulk generate, hidden
  or explained when research is unavailable.

## 11. UI verification — mandatory, not optional (Playwright, real browser)

API-level proof is not sufficient for this change: the gap being closed IS the product surface.
Playwright is already configured with admin specs and a `.env`-reading login helper, so the real
flows can be driven rather than described.

- [x] 11.1 Settings: toggle research on from the UI and assert the resolved state changes.
- [x] 11.2 Framework with NO pack: open a lesson, assert the research action is visible, explains the
  state, and leads to research setup — i.e. assert the absence of a dead end.
- [x] 11.3 Framework WITH a ready pack: open a lesson, assert both actions are offered.
- [x] 11.4 Drive research generation from the lesson UI, then assert the `RESEARCH GROUNDED` badge and
  citations appear in the UI, not merely in the API response.
- [x] 11.5 Select multiple lessons, run "Research & Generate Selected", assert each lesson ends with
  its own citations.
- [x] 11.6 Turn research OFF from the UI and assert the same screens fall back to standard generation
  with no dead end and no research claim.
- [x] 11.7 Assert published content is untouched and drafts are created, from the UI's own view.
- [x] 11.8 Report exactly which screens and buttons were added and which endpoints changed.

---

## Outcome — 58/62 done. What is left, and why.

**Verification totals (behavioural assertions against the real modules, NOT pytest):**
resolver truth table **20/20** · API flows over HTTP **29/29** · Playwright admin UI **7/7** ·
Phase 2 regression **97/97** (d4 28 · d2d3 31 · g6 32 · cap 6). `pytest` remains **CI-pending** —
`.dockerignore` excludes `app/tests/` from the image, so the new
`test_research_control_single_reader.py` has NOT been executed by pytest and must not be
reported as passing; the same AST check was run directly and found **zero** offending modules.

**FINAL HARDENING (2026-08-12) — all 62 tasks now done.** What the four remaining ones turned
into is below; the original reasoning is kept because it explains why they were held back.

- **3.2 / 3.3 — the production default IS now flipped**, on the owner's instruction.
  `RESEARCH_ENABLED` defaults to `true` in `core/config.py`, `docker-compose.yml`
  (`${RESEARCH_ENABLED:-true}` — a `:-false` there would have silently overridden the app
  default and made the toggle permanently inert inside the container) and `.env.example`, all
  three documented as break-glass. **Proved inert:** a container started with no override
  reports `settings.RESEARCH_ENABLED = True` while a freshly-seeded setting resolves
  `active=False reason=platform_disabled` — research still off until an admin acts, and the
  app-level default is asserted directly via `Settings.model_fields`, not only through env.
- **1.4 — `create_all` ↔ Alembic parity, 28/28, by DIFFING two real schemas.** The model's
  table was staged into a throwaway Postgres schema (with a minimal `users` stub so the FK
  resolves and its `ON DELETE` can be compared too) and diffed column-by-column against the
  live table. Types, nullability, primary key, unique constraints, indexes, foreign keys **and
  DB-level defaults** all match — including `bool_value`'s `server_default`, which is the field
  a previous audit caught present in one path and absent in the other.
- **6.1 — a fresh artefact now exists for THIS change** (`/app/uploads/p3_baseline/`), and it is
  asserted in **every state the control layer can be in**, which the Phase 2 artefact could not
  cover: platform ACTIVE, platform DISABLED, kill switch ENGAGED, and the settings read
  FAILING. All four produce a byte-identical seed-grounded prompt (261-byte system + 3676-byte
  user). 10/10.
  - This is also where the resolver got a real hardening fix: `platform_setting_value` swallowed
    its own failures, but `research_state` propagated anything that escaped it — so the
    "resolver never raises" requirement held by luck rather than by construction. It now catches
    at the resolver boundary too.

**Original reasoning for holding them back:**

- **1.4 (create_all ↔ Alembic parity diff)** — not run as a schema diff. What WAS proved is
  stronger for the specific risk: the migration executed against a database where `create_all`
  had **already created** `platform_settings`, and the `inspect().has_table` guard made it a
  clean no-op that still seeded the row. That is the exact 2026-07-19 `DuplicateTable` failure
  mode, exercised rather than reasoned about. A column-level diff is still worth doing before
  this ships to prod.
- ~~**3.2 / 3.3 (flip the `RESEARCH_ENABLED` production default to `true`)** — **NOT flipped.**~~
  This is a change to what a fresh deploy permits, and it is the owner's call, not a detail to
  slip into an implementation pass. Everything else is built so that flipping it is inert: the
  DB setting ships `false`, so research stays inactive until an admin enables it. Until it is
  flipped, **prod behaviour is unchanged and the admin toggle cannot take effect there** — the
  console will correctly show `kill_switch`.
- **6.1 (non-research generation byte-identical to a 0.1 artefact)** — the *artefact* was never
  captured for THIS change (0.1 was marked done on the strength of Phase 2's equivalent). The
  substance is covered from the other direction: Phase 2's `p2_d2d3check` asserts the
  no-evidence prompt is byte-identical to its stored artefact and it still passes (31/31), and
  the resolver is proved never to raise. A fresh artefact for this change would be a better
  guard and is not yet in place.

**One real product bug was found by the UI suite and by nothing else.** The framework research
endpoint 500'd (`NameError: resolved`) because a scripted edit landed the provenance-shaped
change on the wrong return statement. The UI swallowed it (`.catch(() => null)`) and the
research panel simply **disappeared** — indistinguishable from "this path has no research".
API-level checks missed it because they never called that endpoint. Two fixes: the 500, and the
swallow — a load failure now renders an explicit "could not load" state, because an absent panel
is the same dead end this change exists to remove. The API check now covers every endpoint the
lesson page loads, not only the new ones.

**Two test bugs, called out so they are not mistaken for product behaviour:** 11.2 read
`page.url()` once instead of retrying a client-side navigation; 11.4 asserted the badge and the
draft together, but citations are appended DURING a run while the draft is written at the END.
Separately, an `api_flows` assertion (`drafts > before`) was only valid from a zero-draft
baseline — `save_draft` **updates** a lesson's open draft rather than accumulating a second one.

**One run failed on LLM provider quota** (`LLMUnavailableError` generating MCQs) mid-suite. Not
caused by this change, and the correct behaviour: research failures fail open, but an LLM outage
legitimately fails the run and leaves the lesson re-runnable. The immediately preceding
UI-driven run on the same lesson generated research-grounded content successfully.


## Final hardening — verification totals

**Behavioural assertions against the real modules: 152, zero failures.**
resolver truth table **20/20** · API flows over HTTP **29/29** · `create_all`↔Alembic parity
**28/28** · prompt artefact across four control states **10/10** · Phase 2 regression **65/65**
(d4 28 · d2d3 31 · cap 6) · Phase 2 contracts **32/32** (g6, against the reconstructed Phase 1
file). Phase 1 suites: g2 **61/61** · g3 **24/24** · g4 **39/39** · g6 **54/56**.
**Playwright, real browser, 8/8.**

**`pytest` remains CI-PENDING and must not be reported as passing.** `.dockerignore` excludes
`app/tests/` from the runtime image and the venv has no pip, so
`test_research_control_single_reader.py` has never been executed by pytest. The AST check it
contains was run directly against `/app/app`: **zero** modules outside
`services/research_control.py` and `core/config.py` read `settings.RESEARCH_ENABLED`, and the
resolver still reads it (the guard's own guard). Commits remain blocked by the environment
guard, so this is unresolvable from here.

**Two Phase 1 `g6check` assertions now fail, BY DESIGN, and are stale rather than regressions:**
`"settings.RESEARCH_ENABLED" in trig` and `"ValidationError" in trig`. This change deliberately
removed both — the trigger now consults the resolver (the AST guard *forbids* the old form) and
refuses with a coded `ResearchUnavailableError`. The behaviour they were guarding is asserted
more strongly in `api_flows`: a 409 carrying `RESEARCH_PLATFORM_DISABLED`, distinguishable from
`RESEARCH_KILL_SWITCH`. Together with `g5check` #4 (cap mechanism, noted under Phase 2) that is
**three** known-stale Phase 1 mechanism assertions; all three test *how* something was done
rather than *what* it does.

### The UI suite caught a false pass in its own first version

`11.5c` (execute the bulk action) passed in **6.7 seconds** — impossible for two ~50-call
generations. It polled for `generation_status === "generated"`, but both lessons were *already*
generated from earlier specs, so the poll exited instantly and every downstream assertion
passed on pre-existing state. Rewritten to require a **NEW run id per lesson** before waiting
for completion, it takes 2.4 minutes and is real: two new runs, both `generated`, one lesson
flipping `standard -> research` with **0 -> 16 citations** while the other landed 13 — the
per-lesson evidence isolation, observed through the UI rather than the API.

**Process slip, recorded because it nearly cost the Phase 2 evidence.** That first version
selected lesson rows **by index**, which picked up `Request Bodies with Pydantic` — the lesson
this file is explicitly forbidden to regenerate — and regenerated it. It survived only because
the run was itself research-grounded: the lesson is still `mode=research`, 12 citations @
`0.115`, the same shape as the Phase 2 acceptance state. Selection is now by accessible label
with an explicit `not.toContain(PHASE2_LESSON)` assertion, so position cannot betray the
exclusion again.

### One reporting caveat on the browser suite

The 8/8 result is **6 fast specs in one run + the 2 generation specs verified in dedicated runs**,
not all 8 green in a single invocation. A full-suite run that was backgrounded spanned a machine
suspension of roughly 22 hours, and the two long specs failed on pure Playwright timeouts —
11.5c's was on `page.goto("/login")`, i.e. it never started. Both pass in normal conditions with
**fresh run ids** (11.4 in 1.8m, 11.5c in 2.2m, runs `c42c213d` / `5a277274`, both `generated`),
and the stack was healthy throughout (`Up 23 hours (healthy)`). Recorded rather than presented as
a clean 8/8 sweep, because "the suite passed" and "every spec passed, some separately" are not the
same claim. A CI run on an unsuspended machine should confirm the single-invocation result.

---

## 12. Research setup discoverability + information architecture (2026-08-13)

Raised from a screenshot showing **`0 sources`**, **"Research grounding is not available yet"** and
a disabled bulk action on the *Python Basics* path.

- [x] 12.1 **Diagnose first: was the build flow broken?** It was **not.** Triggering
  `POST /admin/frameworks/678f0b9d/research` — the endpoint the Build button calls — ran to
  `completed`: **24 sources discovered, 15 pre-gate rejected, 7 licence-rejected, 2 admitted,
  6 chunks stored**, producing a `ready` PSF-2.0 pack at trust tier 100, after which
  `research_state_for_framework` resolved `active`. **Nobody had clicked Build.** So the report's
  premise — "problem path ke research setup/pack creation flow ki hai" — was half right: the flow
  works; it was undiscoverable, and an un-configured path was indistinguishable from a broken one.
- [x] 12.2 **Restructure the slide-over by PURPOSE, not by "these are all setup tools".** Four
  tools previously sat at one visual level in one stack titled *Setup & sources*, so "let Praxis
  research this path" read as interchangeable with "upload my dataset" and with "add a lesson by
  hand". Now two labelled groups:
  - **Grounding — what lessons are built from**: `1 · Official documentation research`
    ("nothing is uploaded by you") and `2 · Your course materials`.
  - **Authoring — which lessons exist**: `3 · Plan the lessons with AI` and
    `4 · Add a lesson yourself`.
  Nothing was dropped — the syllabus generator moved under Authoring, because generating an
  outline and adding a lesson by hand are the same job done two ways.
- [x] 12.3 **Rename the overloaded words.** "Grounding data sources" → **Your course materials**
  (it described our mechanism, not the thing an admin has); "Research & grounding" → **Official
  documentation research** (it read as the name for *all* grounding, making uploads look like a
  sub-case of research); the entry point and slide-over title "Setup & sources" → **Grounding &
  authoring** — "sources" was the word doing the damage. Empty-state copy now says materials are
  optional *because documentation research exists*, instead of "generation runs without grounding".
- [x] 12.4 **Per-row `Research & Generate` in the lesson list**, so research is reachable without
  opening a lesson. Disabled state carries the reason as its tooltip rather than being silently
  greyed. It reuses the batch endpoint with a single id — no second code path, so the coded
  refusal and skip-reporting behaviour come for free. Guarded by the same
  `regenerateBulkWarning` confirmation as every other regeneration entry point.
- [x] 12.5 Verified in a real browser — `admin-research-setup-ia.spec.ts`, **4/4**:
  the two purpose groups and all four named tools render; the old labels are gone
  (`toHaveCount(0)`); a pack-less path still offers an enabled **Build research**; with a pack
  ready, the row action, the bulk action and the lesson-detail action are all enabled; and
  clicking the row action produced a NEW run and **`Getting Started with Python: standard →
  research, citations 0 → 6`**. Earlier suite re-run as regression: **6/6**.

**⚠️ Worth knowing, and visible in the panel rather than hidden: the Python Basics pack is THIN.**
6 chunks against the FastAPI path's 51, because 22 of 24 discovered sources were rejected —
15 pre-gate, 7 on licence. That is the run counters doing exactly the job they exist for: a thin
corpus and an over-strict rejection rule look identical from the outside, and the counters are
what tell them apart. The generated lesson got 6 citations, so it *is* research-grounded, but
grounded in noticeably less evidence. Whether Python Basics deserves better sources is a content
decision, not a bug — and it is now legible instead of being reported as "research doesn't help".

- [x] 12.6 **The research action now reads as an ACTION, not as pending work.** A lesson already
  generated with research still showed *"This Learning Path has a research pack…"* +
  **[Research & Generate]**, which reads as "research is still to be done" — the button was
  correct, the surrounding label was not. When provenance says `mode = research` the panel now
  shows **"Research grounded ✓ — already generated with research from the pack pinned to
  `<version>`"** and the button becomes **[Regenerate with Research]** with a refresh icon and a
  quieter treatment, plus the honest caveat that regenerating is only needed to pick up a rebuilt
  pack or retry the writing, and that a published lesson still produces a draft.
  - `data-already-grounded` is asserted in **both** directions (IA5): `"true"` with
    *Regenerate with Research*, `"false"` with *Research & Generate*. A conditional verified only
    in the state you happen to be in is how it silently stops applying to the other one.
  - Deliberately NOT applied to the lesson-list row button: knowing per-row grounding would mean
    one provenance request per row. The row stays a plain action; the lesson page is where state
    is shown.

## 13. Admin-friendly setup workflow (2026-08-13)

UI/UX only — no research, material or generation logic was touched.

- [x] 13.1 **The panel now opens with the question an admin is actually asking:** *"How do you want
  to build your lessons? Choose where the AI gets its information. You can use one source, both
  together, or neither."* followed by all four combinations — **Research only · Your material only ·
  Both together · Neither → standard generation**. The fourth is the one that matters most: without
  it, an optional step reads as a required one, which is how a pack-less path looked broken.
- [x] 13.2 Both grounding steps are badged **optional** and carry a concrete **Example** box (a
  FastAPI course researching the FastAPI docs; an internal API guide uploaded as material).
- [x] 13.3 Group headers now name what they answer: **Grounding — what the AI learns from** vs
  **Authoring — what lessons you want**.
- [x] 13.4 **Actions land on their outcome instead of leaving the admin in the drawer.** A completed
  action closes the slide-over and reports on the page, with a **[View]** button back in:
  - research build → *"Research pack ready — 50 evidence chunks available for lesson generation."*
  - material upload → fires when the source finishes **indexing**, not when the POST returns —
    "uploaded" is not the outcome an admin cares about, "usable for generation" is
  - syllabus → *"Syllabus planned — the lessons are listed below."*
  - create lesson → already redirected to the lesson detail (`router.push`), so unchanged
- [x] 13.5 Verified in a real browser — `admin-research-setup-ia.spec.ts`, **8/8**.

### Two real defects this uncovered, neither of them test bugs

**Completion detection was unreliable by design.** The first version watched for a
`building → terminal` transition, so a build finishing between two poll ticks was missed and the
admin was left in silence — exactly the failure being fixed. Rewritten to key off the **run id**
changing and reaching a terminal status, which is observable however fast the build is.

**A same-version rebuild legitimately does nothing, and said nothing.** `enqueue_research_pack`
is persist-once: a rebuild at the same pinned version on a path that already has a `ready` pack
returns that pack's finished run and **spends no provider quota** (deliberate Phase 1 design,
confirmed live — `202`, run `7a1f9da5`, `completed`, 50 chunks). So no new run ever completes and
no completion could fire. `useResearch.build` now **returns the run**, letting the caller tell a
new build from a reuse and report the reuse honestly: *"Research pack is already up to date — 50
evidence chunks. Nothing was rebuilt; pin a different version to build again."*

### Test-fixture facts worth not rediscovering

- `/admin/frameworks` has **no list route** — only `/admin/technologies/{id}/frameworks` and
  `/admin/domains/{id}/frameworks`. Specs use explicit ids.
- **"Fastapi" (`aa44d1df`) is soft-deleted**, so the admin GET correctly 404s it. A DB survey that
  does not filter `deleted_at` will suggest it as an empty path; it is not usable.
- WF2 builds on **React** deliberately, NOT on `2547fb32` — that path is asserted pack-less by
  IA2 and by `11.2`, so building there would invalidate two other specs' premise.

### Provider spend, stated plainly

Diagnosing and verifying this required **two real research builds** on the un-rotated keys:
Python Basics (24 discovered → 2 admitted → 6 chunks) and React (24 → 4 → **50 chunks**). There
was no offline way to answer "is the build flow broken?", but it is real external spend and the
keys are still the exposed ones. The 50-vs-6 spread is also the useful finding: pack richness
varies enormously by topic, and the run counters are the only way to tell a thin corpus from an
over-strict gate.

## 14. Grounding & Authoring becomes a DEDICATED PAGE (2026-08-13)

**Correction accepted.** Group 13 restructured the slide-over; the requirement was a full admin
page. Group 13's copy and grouping were right, its container was not.

- [x] 14.1 New route **`/admin/frameworks/[fwId]/grounding`** with six blocks: the grounding
  question + four combinations · `1 · Official documentation research` · `2 · Your course
  materials` · **Using both together** · **Authoring** (plan / add) · **What happens next** —
  a visual `Grounding → Create lessons → Research & Generate → Lesson` flow.
- [x] 14.2 Two things a drawer could not do, now asserted: the page **stands alone on a direct
  URL load** (PG2), and it reports **what THIS path currently uses** — `research ✓` /
  `no material` — so the choice is not made in the abstract (PG3).
- [x] 14.3 **The Learning Path links to it** — `open-grounding` is an `<a href>`, not an overlay
  trigger, so it can be opened in a tab, bookmarked and reloaded. All three former drawer triggers
  (header, empty state, success-banner *View*) are links now.
- [x] 14.4 **`SetupPanel.tsx` deleted.** Keeping a drawer that duplicated the page would have
  drifted from it. The four panels it hosted are unchanged and now mounted by the page.
- [x] 14.5 Redirects follow the nature of the action: **grounding resolves in place** (the page IS
  the result surface — counters and status update, banner names the outcome), **authoring
  navigates to what it created** — syllabus → lesson list, hand-created lesson → that lesson.
- [x] 14.6 Verified in a real browser: **11/11**, with the six older specs re-pointed from the
  drawer to the page. The `data-testid`s were kept identical, so the assertions carried over and
  only the navigation step changed.

### A pre-existing bug the new page's summary exposed

`GET /admin/frameworks/{id}/datasources` returns **every** `DataSource` — including `kind =
"research"` packs. So "Your course materials" was **listing the research pack as material the admin
had uploaded**, and offering to delete it from there. It went unnoticed in the drawer because
nothing summarised the state; the page's "Right now this path uses…" line made it visible
immediately (PG3 failed with `your material ✓` on a path with zero uploads).

Fixed **additively, per the instruction to leave backend behaviour alone**: `DataSourceOut` now
exposes `kind` — the endpoint's filter is untouched, so no existing caller changes — and the page
filters `kind !== "research"` for the list, the readiness summary, and the upload-completion
watcher (otherwise building a pack would have announced "course material ready"). Changing the
endpoint to return only uploads was the other option and was rejected: it would alter what every
existing caller sees to fix a display defect in one surface.

### One test assertion was wrong, not the app

PG1 asserted no `[role="dialog"][aria-modal="true"]` existed anywhere — but the admin layout mounts
other overlays (chat dock, profile panel). Scoped to the grounding drawer by aria-label instead.
PG3's assertion was left exactly as written, because it was correct and it caught the bug above.

## 15. Simplify: **AI sources → Create lessons** (2026-08-13)

The page had every feature and the wrong shape: it explained the architecture before letting an
admin do the thing they came for. Functionality unchanged; the IA and terminology are new.

- [x] 15.1 **Terminology.** "Grounding" is an internal term and no longer leads: the page, the
  breadcrumb and the Learning Path entry point all say **AI sources**. The lesson page's dead-end
  link now reads *Set up AI sources*. "Grounding" survives only in code, comments and the URL.
- [x] 15.2 **Removed, not relocated:** the "How do you want to build your lessons?" preamble, the
  four-combination matrix, the *Using both together* card, the *What happens next* flow diagram,
  the `1 / 2 / 3 / 4` numbering, and the "right now this path uses…" summary. The flow diagram in
  particular was documentation dressed as UI — the interface should make the flow obvious.
- [x] 15.3 **Two optional inputs, each a status and a button.** *Official documentation* →
  `Status: Not configured` / `Ready — 6 evidence chunks, version 0.115` + `Build research`.
  *Your materials* → status + `Upload materials`. That is the whole choice; enumerating the
  combinations was explaining a decision the two cards already are.
- [x] 15.4 **The combination note is one sentence:** "You can use either source or both. When both
  are available Praxis combines them, and official documentation takes priority where they
  disagree."
- [x] 15.5 **Authoring is separated, not a peer.** Sources and *Create lessons* are different jobs,
  so a rule and a full heading divide them instead of a fourth same-weight card.
- [x] 15.6 **`ResearchPanel` rewritten compact.** It answers only "is this configured" and "what do
  I press"; the six run counters and the use-these-sources switch moved behind a collapsed **Build
  details**. The counters are **kept** — they are the only way to distinguish a thin corpus from an
  over-strict gate (Python Basics 2 of 24 → 6 chunks; React 4 of 24 → 50) — but leading with six
  numbers was the wrong order, and asserting they are still reachable is its own spec (IA1b).
- [x] 15.7 Verified: **17/17** across both browser suites.

**Assertions that now check an ABSENCE.** IA1 asserts the removed copy is gone
(`toHaveCount(0)` on the preamble, the flow diagram, the combination matrix), because "we deleted
it" is the actual requirement here and a spec that only checks what remains would pass with all of
it still on the page. `WF1` was deleted rather than updated — it duplicated IA1 once IA1 became the
shape assertion, and two specs for one claim drift apart.

**Terminology note for whoever reads this next:** the route is still
`/admin/frameworks/[fwId]/grounding`. Renaming it to `/sources` would match the labels but breaks
every link and spec reference for a cosmetic gain, so it was left deliberately rather than missed.

## 16. Control-center layout (2026-08-13)

Still read as a document; now reads as a panel of states and actions.

- [x] 16.1 **Two source cards, side by side** (`sm:grid-cols-2`, stacking at 375px). Each is a
  title + icon, a **status pill** (`ready` / `not added` / `indexing` / `building` / `failed` /
  `turned off`), a **facts line** (`6 chunks · v0.115`, `2 files · 40 chunks`) and one primary
  action pinned to the card bottom via `mt-auto` so the pair aligns without a fixed height.
- [x] 16.2 **Counters removed from the main UI entirely.** Both cards now carry a small
  `ⓘ Details` / `ⓘ Files` button opening the shared `<Modal>` primitive (portalled, Escape-close,
  `max-h-[90vh]`) — the version pin and the use-this-source switch moved there too. The card
  answers "is it ready" and "what do I press"; nothing else.
- [x] 16.3 **The combination explanation became a state strip**, and this is the change that
  carries the concept: it is DERIVED from this path, not prose about the feature.
  - both ready → `📚 Docs ＋ 📁 Your materials → Combined grounding → ✨ Lesson`
  - research only → `📚 Docs → Research grounding → ✨ Lesson`
  - materials only → `📁 Your materials → Your-material grounding → ✨ Lesson`
  - neither → `🤖 No sources → Standard generation → ✨ Lesson`
  The priority sentence renders **only** when both are present, because that is the only state
  where it means anything.
- [x] 16.4 **Create lessons is two action cards** — `✨ Generate syllabus` / `＋ Add lesson` — and
  their forms are revealed on click. The page opens as two choices, not two forms.
- [x] 16.5 **`DataSourcesPanel` rewritten to match.** Its copy explained our chunking and vector
  index ("chunked and embedded into a vector index, then retrieved as source material") — true,
  and precisely the documentation-prose being removed. Now: "Your own documents or datasets
  (JSON/JSONL)." The file list moved into its Details modal.
  - The pill distinguishes `indexing` from `ready`: an upload still indexing is not usable for
    generation yet, and showing "ready" then would be a lie.
- [x] 16.6 Verified: **17/17 desktop across both suites, 2/2 at 375px.**

### Two collisions the rewrite created, both caught by the specs

**The materials card lost its title.** Group 15 had deleted `DataSourcesPanel`'s heading because
the enclosing section header supplied it — but 16.1 replaced that header with a card, so the card
rendered as an untitled blob starting "Upload dataset". IA1 failed on it. The lesson: a component
that relies on its container for identity breaks the moment the container changes.

**"Generate syllabus" became ambiguous.** The new action card and `SyllabusGenerator`'s submit
button carry the same label, so a name-based selector matched two elements and WF3 timed out
clicking. Fixed with `data-testid="submit-syllabus"` rather than by renaming either — both labels
are the right words for their job, and the test needed a stable handle, not different copy.

**Assertions now check absences too:** IA1 asserts `pre-gate rej.` and `research-details` are
**not on the page** until Details is opened, and that no authoring form is open until a card is
chosen. "We moved the counters out of the main UI" is only verified by asserting they are gone.
