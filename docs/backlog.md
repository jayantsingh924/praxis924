# Engineering Backlog — Praxis924

> **The single index of planned/deferred engineering work** that isn't done yet. If you're looking
> for "what should we pick up next," start here. Product/feature direction lives in
> [product/roadmap-and-sprints.md](product/roadmap-and-sprints.md); this file is for **technical
> work and tech-debt** — refactors, migrations, follow-ups, and deferrals.
>
> **How this works:** each item links to its detailed plan. Substantial changes get a full OpenSpec
> change under `openspec/changes/<name>/` (proposal + design + tasks); smaller ones are described
> inline here. When an item is finished, move it to the "Done" section (or delete it once archived).
> Keep this file current — it's only useful if it's trusted.

## Legend

- **Risk:** Low (mechanical / isolated) · Medium (touches several modules) · High (cross-codebase, prod-data, or behavioral)
- **Status:** Planned · In progress · Blocked · Done

---

## Active / planned

### 0. Learner Intelligence & Mentor Engine — ✅ **v1 SHIPPED** (Phase A complete; Phase B partial)
**Status (2026-07-25):** Product-owner-declared **"Mentor OS v1 Reference Implementation — Complete."**
Architecture is **frozen** — the freeze banner below is historical (kept for the design rationale);
implementation happened and the freeze itself is lifted. **Current source of truth:**
[`docs/architecture/subsystems/mentor-os.md`](architecture/subsystems/mentor-os.md) (pipeline +
invariants + ownership), ADRs [0018](decisions/0018-mentor-os-skill-graph-schema.md) (+ Amendment 1),
[0019](decisions/0019-mentor-os-learner-skill-state.md), [0020](decisions/0020-lucy-mentor-os-integration-contract.md),
and the [curriculum onboarding runbook](ops/mentor-os-curriculum-onboarding.md). The vision/design docs
below are **historical** — read them for the *why*, not for current status; several concrete decisions
they proposed were later revised in the ADRs (notably: the skill taxonomy shipped as a two-level
**canonical/framework** model, not the vision doc's single hybrid-LLM taxonomy — see ADR 0018
Amendment 1 — and the daily-plan route shipped as `GET /mentor/presence`, not `GET /mentor/today`).
**Vision doc:** [`docs/product/mentor-engine-vision.md`](product/mentor-engine-vision.md) — thesis,
envisioned components, design constraints, first slice.
**Design doc:** [`docs/plans/learner-intelligence-mentor-engine-design.md`](plans/learner-intelligence-mentor-engine-design.md)
— the original Phase 0-2 design; superseded in the specifics above.

**Phase A — build order** (all shipped; struck through items were superseded, not skipped):
- [x] **Phase 0 — Skill graph:** `skill_nodes`/`skill_edges`/`content_item_skills` + `exercises.skill_id`
  — shipped, then evolved to the two-level canonical/framework model (ADR 0018 Amendment 1). Backfill
  tagging is **hand-authored per curriculum** (`app/scripts/seed_rest_api_skills.py` is the reference),
  not an automated pipeline — that stays frozen to post-beta (uniform extraction), a deliberate scope
  cut, not a gap.
- [x] **Phase 1 — Mastery engine:** `learner_skill_state` + BKT×decay (`mastery_service` +
  `mastery_repository`, single-writer-enforced) hooked into `record_attempt`. Backfill from
  pre-tagging attempt history ships as `app/scripts/backfill_mastery_state.py` (idempotent, replay-only).
- [x] **Phase 2 — Daily plan + surface:** deterministic `planner_service` + `GET /mentor/presence`
  (not `/mentor/today` as originally planned); Lucy's dashboard presence card + an app-wide floating
  indicator. A progress-page skill view is **not** built yet (tracked below).

- [x] **Mixed-evidence rebuild gap — ✅ RESOLVED 2026-07-27** (found in the PR #28
  self-review; owner ruled **OQ#2 Option A: historical challenge replay is first-class**,
  decision analysis in [`plans/oq2-mixed-evidence-rebuild-decision.md`](plans/oq2-mixed-evidence-rebuild-decision.md)).
  Shipped as OpenSpec `fix-mixed-evidence-rebuild` (PR #29, merge `fcaac98`, archived):
  `_observations_for` now merges passing challenge Submits with MCQ attempts (live-path
  parity incl. first-Submit semantics), the fold reconstructs `non_mcq_attempts`, and
  `rebuild_and_persist` writes it — INV-B holds for mixed evidence, pinned by parity tests.
  Decided while prod challenge history was a null set (zero retroactive effect).
  **`backfill_mastery_state.py` is now safe on mixed-evidence learners** — the Skill
  Tagging Expansion rollout is unblocked (taxonomy review is the only remaining gate).

**Longer arc — the mentor "heart" (vision doc §9, the 5-engine loop Observe→Understand→Decide→Coach→Measure):**
- **Phase B — Signals & goals:** Observe Engine's **event log itself ships** (`learner_events`,
  append-only, `mentor_events.py`) and feeds Lucy's continuity narration. **Not yet built**: the
  Restraint Gate has zero producers wired (it exists, tested, feature-flagged off — silence-default
  until a real push producer lands and is validated); Goal Engine, Reflection Engine,
  Confidence/self-efficacy, multi-signal weakness detection beyond the skill-state signal.
  Goal Engine **P0 is PROVEN** (2026-08-20) — see [`plans/goal-to-path-engine.md`](plans/goal-to-path-engine.md)
  §"P0 Status". JD -> requirement skills -> learner gap -> existing content -> adaptive path,
  demonstrated live (4 actions -> 1 action after 8 real exercise attempts) and pinned by 7 tests.
  Learner surface is `/goal` ("My Goal" in nav), NOT `/roadmap` — that is a permanent redirect to
  the track-first `/journey` (ADR 0031 Am.3 R1); which surface finally owns the goal path is an
  open question in the plan. **Next step is LLM requirement extraction, not PDF/DOCX upload:**
  extraction is still a deterministic vocabulary match, which is why a JD naming e.g. Bedrock
  Knowledge Bases maps to nothing. The boundary holds either way — the LLM reads the JD, the
  Goal Engine decides the path.
  **Journey Authority — SHIPPED 2026-08-20.** `services/current_journey.py` is the single
  resolver: active GoalTarget -> the Goal Path IS the journey; no goal but never had one ->
  legacy track journey; no goal after having had one -> nothing. `/journey`, the dashboard's
  Continue, Today's Mission and the planner's candidate universe all read it. Verified in a
  browser: a Backend-Engineer goal that used to render 110 unrelated Python lessons now renders
  its own 4, archiving the goal leaves 0, and the mission moved from "Effective Code Review
  Practices" to "Validation, Response Models & Error Handling". 12 tests
  (`test_journey_authority_goal_first.py`). Design: [`plans/journey-authority-goal-first.md`](plans/journey-authority-goal-first.md).

### 11. Retire legacy roadmap authority/storage — *deferred on purpose*

**Status: Planned, NOT scheduled** (owner, 2026-08-20). `roadmap_data` is no longer the current
journey — no goal-aware surface consumes it — but it is still generated at onboarding and on a
track switch, so a goal-lifecycle learner carries a roadmap nothing reads (observed: 31 weeks
sitting behind a 4-action goal journey).

**Do not fold this into goal/journey work.** Removing it now buys nothing and costs migration
complexity, risk to legacy learners, and the onboarding/track-switch contracts that still call
`POST /roadmap/generate`. The rule that matters is already enforced: *legacy roadmap storage may
exist, but it must not control the current journey.*

Risk: Medium (touches onboarding + legacy learners; needs its own migration story).

### 12. Journey Authority — the old five-way split (historical)

  **Journey Authority was split five ways** — `/journey`, `/roadmap`, dashboard Continue and
  Today's Mission each answer "what next?" from a different input (`learning_track`,
  `roadmap_data`, lesson progress, touched skills), and none of them reads the GoalTarget. Design
  for making the goal path the single current journey: [`plans/journey-authority-goal-first.md`](plans/journey-authority-goal-first.md).
  Design only, nothing scheduled. Its Task 1 (the `GET /roadmap` auto-regeneration leak that made
  onboarding reset un-stick) is already shipped.
  **Content supply/demand + admin pipeline — SHIPPED 2026-08-20/21.** A goal's required skill
  with no published, tagged lesson records demand once per (learner, goal, skill) and surfaces
  at **Admin -> Content Gaps**, highest demand first; a second queue ("Not modelled yet")
  surfaces requirements Praxis has no canonical SKILL for, which previously reached nobody.
  Admin can define the canonical skill, inspect what already exists (published / drafts /
  untagged candidates), tag an existing lesson, or create a draft that enters the NORMAL
  generate -> review -> publish pipeline. Browser-verified: one tagged lesson appeared in three
  separate learners' journeys. Migration `d4e6f8b1c3a7`.
  **Diagnostic evidence acquisition — SHIPPED 2026-08-21** ([ADR 0032](decisions/0032-diagnostic-evidence-contract.md)):
  diagnosis runs ONLY on skills the Assertion Policy calls UNKNOWN, answers are marked
  `source="diagnostic"` and flow through ADR 0019's single writer, and the resulting evidence
  feeds Mentor OS so Today's Mission appears. Migration `e5f7a9c2b4d8`. The BLOCKING DESIGN
  DECISION below is now RESOLVED by D1 (diagnose only unknown skills); reopen it before ever
  diagnosing an evidenced skill.
  **Diagnostic Engine (evidence acquisition) — original blocking note, kept for the reasoning** — see the plan's
  "Diagnostic Engine" section. A diagnostic wrong answer means "we now know this is a gap", not
  "this learner got worse", yet today every attempt flows unconditionally into the single mastery
  writer. Decide the event semantics before writing any of it; do not add a parallel writer.
  ⚠️ The engine only works once its inputs exist: a fresh DB needs the idempotent
  `seed_rest_api_skills` / `seed_react_skills` seeds, or every path comes back empty (0
  `skill_nodes` = every requirement unmapped). That, not the engine, was the original blocker.
- **Phase C — Adaptivity & memory:** adaptive curriculum · Mentor Memory · personalized coaching
  (strategy selection) · burnout detection · Measure Engine. **Not started.**
- **Phase D — Career mentor:** scored career readiness · interview simulation · project evaluation ·
  hiring readiness. **Not started.**

**Still open, in current scope (product/UX evolution, not architecture — see the subsystem doc's
"Deferred" section):** Journey View, weekly/monthly review surfaces, interview readiness, an LLM
prose layer over Lucy's (currently deterministic) copy, presence card on `/learn` + `/progress`
(coordinate with the Learning State Model / LX redesign — see item below), and onboarding a second
real curriculum (evidence-mapping onto the existing canonical skills, per the runbook — a template
task now, not an architecture task).

### 0b. 🔴 HIGH — CI acceptance must not depend on external LLM quota

**Owner ruling 2026-08-02 (Slice 2 freeze).** `test_lesson_review.py` and
`test_review_admin.py` make REAL LLM calls, so they fail with
`ReviewUnavailableError: AI review call failed (provider down/quota exhausted)` whenever a
free tier is spent. Observed failing 8, then 18, then 7 times across three runs of the
same code — a suite whose result depends on someone else's rate limiter.

**Why this is high priority and not cosmetic:** it directly cost confidence during the
Slice 2 freeze. Seven red tests had to be individually argued down (file-overlap analysis,
failure-name analysis, run-to-run variance) before the freeze could proceed. A suite that
needs an essay to interpret is a suite people learn to skip — and the next real regression
hides inside that noise.

**Second instance of the same class, found 2026-08-02:** the journey e2e suite mints a
fresh learner per check and hits `REGISTER_MAX_PER_IP` (20/hour/IP) after ~20 runs, then
fails with `register failed: 429` — a failure whose message points nowhere near its cause.
The limit is correct and must NOT be relaxed for tests; the suite needs either a seeded
pool of learners or a test-only reset hook.

**Target shape:**
- Unit tests → deterministic, no network.
- Integration tests → a fake/mocked provider (the failure mode itself is worth testing:
  `ReviewUnavailableError` should have a test that FORCES it, not one that suffers it).
- A separate, opt-in smoke suite → the only place a real provider is called.

Production confidence must not depend on quota. Related: the same class already bit the
PR reviewer (see `docs/ops/opencodereview.md` — Groq TPM limits).

### 0c. 🔴 HIGH — auth errors are indistinguishable on screen

The login form renders **"Invalid login credentials."** for every failure path, so a rejected
password and a *blocked or failed response* look identical to the user — and to whoever is
debugging.

**Found 2026-08-02**, the expensive way: an acceptance stack on a non-allowlisted origin had
every API response blocked by CORS. The POST succeeded server-side (HTTP 200, valid
credentials), the browser discarded it, and the screen said the password was wrong. Two full
suite runs were spent chasing a credential problem that did not exist.

This is the **same defect class `CLAUDE.md` already calls out** for `shared/api/stream.ts`
discarding `res.status` — where quota exhaustion (429) renders identically to a crash. One
message for many causes is a diagnosability bug, not a copy choice.

**Fix:** branch on what actually happened — a 401 keeps today's message; a network/CORS
failure (no response at all) says the server could not be reached; a 429 says to wait. The
distinction already exists in the error object; the UI just throws it away.

**Raised to HIGH by the owner (2026-08-02)** — not because it blocks a learner, but because
it is a *diagnosability* defect, and those are paid for repeatedly and silently. Real users on
the correct origin only ever hit the 401 path; the cost lands on operators and on anyone
debugging an environment, which is exactly who a vague error message hurts most. It already
cost two full acceptance runs once.

### 0d. Post-freeze observation — login redirect vs evidence-bearing un-onboarded accounts

**Recorded 2026-08-05 (owner ruling: OBSERVE, do not fix).** `login/page.tsx` redirects any
account with `onboarding_completed=false` to `/onboarding` on the flat boolean, even one
carrying real lesson evidence (state reachable via the "Explore first" escape, and held by
several historical QA accounts). Found during Sprint 2 dashboard verification; it is NOT a
dashboard issue — it lives inside the frozen Journey Authority / Onboarding area, and the
owner's ruling is exactly the freeze discipline: *"Don't fix the onboarding redirect now.
Record it as a post-freeze observation unless you can prove a real production learner can
naturally reach that state."*

**Bar to act:** production evidence of a real (non-QA) learner stuck in this state. Until
then this entry is documentation, not a ticket. If that evidence appears, it enters through
freeze condition 1 with an RCA + pinned repro, per the register.

### 0e. 🟡 Failing test in an untracked, uncommitted diagnostic/mastery feature

**Recorded 2026-08-22** during the Phase 5A Python-curriculum-in-Hinglish rollout's final
regression-suite audit: `test_diagnostic_evidence_contract.py::test_answer_is_refused_once_the_skill_is_no_longer_unknown`
fails (`assert 200 == 422` — an answer to a no-longer-unknown skill isn't being refused).
`git status` confirms both `backend/app/services/diagnostic_service.py` and the test file
itself are **untracked (`??`)** — uncommitted work-in-progress from elsewhere in this shared
checkout, not from the language-feature session that found it. Confirmed unrelated: the
language-feature session never touched `diagnostic_service.py`, `mastery_repository.py`, or
any skill-state code; the failure reproduces in isolation, not just under the full suite (rules
out simple [[shared-checkout-test-contamination]] file-lock noise — it may still be
work-in-progress logic that isn't finished yet).

**Bar to act:** whoever owns the diagnostic/mastery evidence work should either finish the
logic so this passes, or the file should be committed with the test appropriately
skipped/marked WIP. Do not fix this from inside the language-feature work, and do not let it
block or get bundled into any curriculum-translation rollout — it is unrelated by construction.

### 0f. 🟠 THREE published ENGLISH lessons render as one code blob (stray ```markdown wrapper)

**Found 2026-08-24** during the React Hinglish rollout's code-integrity audit — a **pre-existing
English content defect, unrelated to translation**. Three published `practical_explanation`
sections have their ENTIRE body wrapped in a stray outer ` ```markdown ` fence, so the whole
section renders to learners as a single unreadable code block instead of prose + a code sample:

- `a49de23a-725b-49d6-a334-dcfd76735313` — **dotnet** / *Attribute Routing*
- `916a23fb-9ada-4d69-a20f-e0b1cbfc0772` — **javascript** / *Control Flow*
- `bcfcb0c9-9183-4b3a-bed9-818290732e48` — **javascript** / *What Effects Are For*

**How it surfaced:** the translation code-integrity check flagged an apparent fence-count
mismatch (2 EN vs 1 HI) on *Control Flow*. Investigation showed the **Hindi version is correct
and the English one is broken** — the generator emitted the wrapper into the English source,
the translator faithfully reproduced it, and the stray-fence cleanup applied during the
rollout removed it from the Hindi copy only. (The "mismatch" itself was a measurement
artifact: comparing against the *wrapped* English inflates its fence count by one pair.
Re-checked against unwrapped English, all three lessons' Hindi code blocks are **byte-identical**
to their English originals — no code was harmed. The defect is purely that English still
carries the wrapper.) Same root cause as the wrapper defect already hardened against in
`llm_service.translate_section`, but on the **content generation** path, which was never given
the equivalent guard.

**Scope note:** deliberately NOT fixed from inside the language feature (that work must not
mutate canonical English content). Two things to decide:
1. Strip the wrapper on these 3 sections (a content edit — admin section-update path).
2. Whether the *generation* prompts need the same "never wrap the section in a fence" guard
   that the translation prompts got, so new lessons can't reintroduce it. 3 of 724 published
   sections (~0.4%) suggests it is rare but live.

⚠️ If (1) is done, the Hindi translations of those sections will become **stale**
(`source_version` bump) and must be regenerated/republished through the normal workflow.

> 🔒 **OWNER RULING 2026-08-24 — do NOT fix this during a language rollout.** Modifying
> canonical English source mid-rollout creates unnecessary churn (every touched section's Hindi
> goes stale and needs regeneration + re-review). This is a **separate content-quality task**
> with its own ordered sequence:
> **fix canonical English lesson → regenerate affected Hindi translation → review → republish.**
> Until that task is explicitly scheduled, leave all three lessons alone. A curriculum
> translation batch must never opportunistically "also fix" one of them.

### 0h. ✅ Lesson `visual:` blocks destroyed by regeneration — CLOSED 2026-08-26

**The regression (found 2026-08-25):** hand-authored ```` ```visual:<kind> ```` teaching blocks
live *inside* `LessonSection.content` markdown — there is no schema field for them (see item 8,
LVS integration). The AI generator's prompt only knows `mermaid`, so any path that overwrites a
section's content wholesale silently deleted them. Two distinct failures, fixed in order:

1. **Visual disappears entirely** — `preserve_visuals()` splices each block back byte-for-byte.
2. **Visual survives but lands in the wrong place** — a naive append-at-end detached every
   visual from the concept it illustrates. Now anchored by heading, deterministically.

Both fixes are deterministic on purpose — the LLM is never asked to reproduce a visual or to
decide placement. `services/visual_preservation.py` + `test_visual_preservation_regression.py`.

**Second pass (2026-08-26) — the fix was only half-wired.** The original change guarded the
GENERATE path (`_persist_sections_step`) only. Three *revise* paths still overwrote section
content from an LLM rewrite containing no `visual:` fences, each a live way to delete visuals:

| Path | Was |
|---|---|
| `content_generation.revise_section_content` | `section.content = revised` |
| `content_generation.preview_section_revision` | returned raw `revised` — so the diff the admin **accepted** silently differed from what got written |
| `generation_workflow._persist_revised_section_step` | `section.content = content` |

All three now route through `preserve_visuals()`. Pinned by an **AST wiring guard**
(`test_every_section_content_overwrite_routes_through_preserve_visuals`) in the same style as
`test_llm_runnable.py` — it fails the build if *any* future code assigns into section content
without preserving, so a newly-added overwrite path cannot silently reopen this. Guard was
verified to actually fail by re-introducing the bug (it named the exact file:line).
Regression: 11 + 28 + 37 tests green.

**Owner-verified (screenshots, 2026-08-26):** flow reads Concept → explanation → relevant visual
→ next concept; visuals no longer pile up at the end. **Regression closed.**

**⚠️ Still open, tracked separately — do NOT fold back into this item:**
- ✅ **Teaching connection — DONE 2026-08-26.** Root cause was specific, not vague quality:
  `grep` confirmed the generator prompt had **zero knowledge** of `visual:` blocks (it only
  knows `mermaid`), so a regenerated section was written blind to the diagram
  `preserve_visuals()` then spliced in. Evidence: hand-authored *Why Prompts Fail* reads
  "Watch two attempts:" → visual → "No translation. It just... chatted"; regenerated
  *How ChatGPT Actually Thinks* reads "One picture to keep:" → visual → straight to a new
  topic, never interpreting it.
  **Fix:** `describe_visuals()` exposes minimal metadata (kind + anchor heading + ≤120-char
  gist) and `llm_service._visual_block()` renders a CONDITIONAL prompt fragment instructing a
  lead-in before and an interpretation after — wired into `generate_section`,
  `improve_section` and `revise_section`, plus a `_existing_visuals_step` DBOS step feeding
  the workflow loop. Boundary preserved exactly: the LLM writes prose only; it is explicitly
  forbidden to author, move, or invent a `visual:` fence, and `preserve_visuals()` remains the
  deterministic owner of placement. Metadata is context, never a second source of truth — the
  block itself stays authoritative and is spliced back byte-for-byte.
  **Renders "" with no visuals**, so a section without any produces a byte-identical prompt to
  before (pinned in both directions by `test_prompt_block_is_empty_without_visuals`).
  🔴 **Found while testing:** the placement heuristic inserted after the FIRST paragraph, which
  is now the model's lead-in — so the visual landed *before* the sentence introducing it.
  Fixed with lead-in-aware placement (`_lead_in_split`: a paragraph ending in `:` is an
  introduction, so the block goes after it). Caught by the round-trip test, not by review.
  15 visual tests; **full suite 1518 passed**.
- ⏸️ **AI-generated visuals: deliberately NOT started** (owner ruling 2026-08-26 — wrong
  priority at the time; the existing visual system had to be made genuinely strong first,
  which it now is). When it IS picked up it is a **separate feature**, with this shape:

      identify a concept with NO visual -> admin explicitly triggers Generate
        -> draft -> review -> approve -> publish

  🛑 **Non-negotiable constraint (owner, 2026-08-26): it must NOT be able to replace or
  overwrite an existing hand-authored visual.** Generation applies only where a visual is
  genuinely absent. A hand-authored block is the authoritative artifact — the same rule
  `preserve_visuals()` enforces against the generator today, and the whole reason the
  0h regression was damaging in the first place. Anything that can silently substitute an
  authored visual reintroduces that class of loss with an approval step bolted on top.
  Admin-triggered and review-gated, never automatic, never as a side effect of regeneration.

### 0i. 🟠 Published lessons' exercises are missing `Exercise.skill_id`, so their skills can NEVER be diagnosed

**Recorded 2026-09-10 (STEP 14 / Pass 13 "Finding B"; found by the full single-learner
lifecycle run, not by any slice test).** `diagnostic_service.select_items` picks diagnostic
items on the **exercise-level** column `Exercise.skill_id` — NOT on the lesson-level
`ContentItemSkill` tag that `goal_path_service` uses to decide teachability. Measured live
against the dev database:

| skill | exercises tagged with `skill_id` |
|---|---|
| HTTP API Design | 30 |
| Error Handling | 4 |
| RAG Evaluation | 0 |
| Agentic AI | 0 |
| .NET | 0 |
| C# | 0 |

A skill in the zero column returns `reason="no_items"` and stays `needs_assessment`
**permanently** — no learner can ever clear it, because Praxis has nothing to ask. That is
honest, documented behaviour on the diagnostic side (`"no_items is not a failure — it is the
honest answer that Praxis cannot ask about this skill yet"`), and `/diagnostic/plan` correctly
reports `complete: true` once nothing askable remains. **This is a content/data-quality gap,
not an assessment-engine bug**, so it must NOT be "fixed" by making the engine infer evidence
from untagged exercises, nor by tagging exercises inside a test fixture.

**Why it mattered enough to record:** combined with `/goal`'s (now removed) all-or-nothing
assessment gate, it made a *permanently* unreachable state — a learner whose goal contained
any zero-column skill could never see the "Start here" lesson list at all, even for skills
Praxis genuinely could teach. That gate is fixed (Pass 13, Finding A); this data gap is not.

**Likely cause:** lessons generated `sections_only=true` (Pass 10's admin-generation
acceptance path) carry no exercises at all, and some older/imported lessons have exercises
whose `skill_id` was never populated even though the LESSON is tagged to the skill.

**Bar to act:** an authoring/backfill decision, not a code fix — either backfill
`Exercise.skill_id` from each exercise's lesson's `ContentItemSkill` where unambiguous, or
accept that such skills are teachable-but-not-diagnosable and make that explicit in the
diagnostic copy. Needs an owner ruling on which, since a blind backfill would attribute
evidence for a skill an exercise may not actually test.

### 0g. 🟠 Path B — canonical translation promotion (translations must travel with content_pool)

**Recorded 2026-08-25**, deliberately deferred so it does not block the Path A production
rollout (owner ruling).

**The gap:** `export_content_pool`, `import_content_pool`, `pool_service` and `content_sync`
contain **zero references** to `lesson_section_translations` / `exercise_translations`. The
canonical content promotion path (Git pool = source of truth, DB = projection — ADR 0015/0016)
therefore does **not carry translations at all**. Two consequences:

1. A future pool-driven rebuild of production would silently drop every published `hi`
   translation — the content would come back, the translations would not.
2. Path A's frozen artifact (`translations_hi.json`) is, strictly, a **second copy of content
   outside the pool** — the exact drift hazard ADR 0015 exists to forbid. Acceptable as a
   one-time tactical promotion; not acceptable as the steady state.

**Goal:** extend the canonical export/import + `ci_content_gate` so published translations
travel with canonical content and survive pool rebuilds, keyed by the same business key the
pool already uses (`tech.slug → domain.slug → framework.slug → lesson.slug →
section_type | slot_key`).

**Design notes carried over from the Path A work (reuse, don't re-derive):**
- Business key, never UUID — `import_content_pool` mints fresh UUIDs per environment.
- Equality across environments is a **content hash**, never `ContentItem.version` (that is an
  environment-local counter; local v8 and prod v3 can hold byte-identical English).
- `answer` / `slot_key` / option order are never carried as translatable — they are the
  scoring identity (ADR 0010, and `correct_option_index`).
- `ci_content_gate`'s 100% round-trip assertion must be extended to cover translations, or the
  gate will keep passing while translations silently fail to round-trip.

**Do not start this during a curriculum rollout or a production promotion.**

### 1. Database schema standardization — *remaining phases*
**OpenSpec:** [`openspec/changes/standardize-db-schema/`](../openspec/changes/standardize-db-schema/) (proposal · design · tasks) — active
**Origin:** the 2026-07-13 DB architecture audit. Schema is fundamentally sound (UUID PKs, real FK delete rules, reversible migrations); these items close the consistency gaps.

Already **done & verified** this cycle (see the change's `tasks.md` for detail):
- ✅ Missing FK indexes (`chat_sessions.user_id` + 5 others) — migration `b1c2d3e4f5a6`
- ✅ Timezone-aware timestamps + DB defaults across all models — migration `c2d3e4f5a6b7`
- ✅ `docs/architecture/database-design.md` refreshed to match the schema + new "Schema conventions" section

**Deferred (each should be its own focused, individually-verified pass):**

| # | Task | Risk | Why deferred / what to watch |
|---|---|---|---|
| 1a | **Enum columns → validated strings.** Convert the ~15 native PG `Enum` columns (`role`, `status`, `experience_level`, `generation_status`, …) to `String` validated in Pydantic/services. | **High** | Silently breaks every `col == SomeEnum.member` comparison across services/schemas. Needs a grep-driven audit of all comparison sites + tests before touching the migration. |
| 1b | **`content_items.glossary` / `exercises.options` → JSONB-variant.** Move from `Text`+`json.dumps` to `JSON().with_variant(JSONB, "postgresql")`. | **High** | Ripples across ~6 files (content_generation, generation_workflow, pool_service, content_repository, lucy_service) + tests. Missing one `json.loads`/`dumps` site → crash or double-encoded JSON. |
| 1c | **Naming consistency renames.** `engagement.content_id` → `lesson_id`; `chat_audit_log` → `chat_audit_logs`. | **High** | Breaking, cross-codebase (backend repos/services + frontend types) + Alembic renames. Do each atomically (model + refs + migration together). |
| 1d | **Shared `UUIDPrimaryKeyMixin`.** Dedup the identical `id` column across ~30 models. | **Low** | Pure cosmetic DRY, ~55 mechanical edits, zero behavior/schema change. Lowest value — do only if bundling with other model edits. |
| 1e | **`hnsw` ANN index on `content_chunks.embedding`.** Cosine-opclass index so RAG retrieval stops full-scanning. | **Medium** | Unit tests run on SQLite (can't build hnsw) and `alembic check` mis-compares opclass indexes → false drift. Needs `include_object`/comparison config in `migrations/env.py` (or an events-based PG-only index). "Acceptable at current scale" per the audit. |

**Recommended order:** 1e (self-contained) → 1b (JSON) → 1a (enums) → 1c (renames) → 1d (cosmetic, optional). Each ships via the GitHub checkout → CD; migrations must be tested up+down against the local Docker DB and pass the CI drift check before merge.

### 2. Direct messaging (real-time DMs)
**OpenSpec:** [`openspec/changes/archive/2026-07-18-add-direct-messaging/`](../openspec/changes/archive/2026-07-18-add-direct-messaging/) — **shipped & archived** (2026-07-18). Spec: [`openspec/specs/direct-messaging/spec.md`](../openspec/specs/direct-messaging/spec.md); feature doc: [`docs/features/direct-messaging.md`](features/direct-messaging.md).
**Status:** Shipped. Backend verified (REST 9/9 + live WebSocket 4/4 through the Redis backplane); nginx WS block committed; pytest suite in place; frontend builds & type-checks clean. Tables `conversations`/`conversation_participants`/`messages` live. **What remains below is follow-up work, not delivery work.**
**UI:** `/messages` is the inbox list; threads open in a **floating ChatDock** (`domains/community/components/chat-dock.tsx`, mounted in the dashboard layout) that persists across navigation and owns the single app-wide WebSocket — Messenger/Instagram-style "chat while you work".
**Audit follow-ups — DEFERRED (from the 2026-07-14 audit; the High/impactful ones were fixed):**
- **DM dedup race** (Medium): concurrent "start chat" between the same two users can create two 1-on-1 conversations — no DB-level uniqueness. Fix = a deterministic ordered-pair `dm_key` column + unique index (schema change).
- **Multi-tab room eviction** (Medium): `ws_manager._rooms` is keyed by user_id, not per-socket — closing one tab evicts a second tab's live typing/presence for the same conversation. Fix = per-(user, socket) room refcount.
- **Idle token / socket** (Medium): if the JWT expires while idle with zero REST traffic, the WS reconnect loops on the stale token until a REST call refreshes it (largely mitigated in practice by the 30s heartbeat/notification polls refreshing the token). Fix = trigger a refresh on an auth-style WS close.
- **Focus-mode / layout socket churn** (M6): the socket/dock/toaster unmount in distraction-free lesson mode and reconnect on every dashboard↔admin navigation (both layouts mount their own ChatDock). Fix = mount the socket owner in the root layout.
- **Minor**: messages inbox double-fetch on mount; new-message picker + dock/toaster use `fixed` not `createPortal` (CLAUDE.md overlay rule — fragile if a transformed ancestor is added); MessagesNavBadge count briefly lags on open before the read is processed.

**Deferred follow-ups (not in v1 — pick up later):**
- Multiple simultaneous floating windows (v1 shows one at a time); auto-pop/notify the dock on an incoming message when it's closed.
- Rate-limiting / anti-abuse on message send (mutual-follow gating is the only v1 guard).
- Media/attachments, message edit/delete, reactions, threads.
- Per-member group read receipts (v1 uses one `last_read_at` per participant).
- **Web push** (notify when the tab/app is closed) — pairs with the existing PWA work; needs a browser push service (VAPID). v1 relies on in-app notifications only.
- hnsw-style scaling review if concurrent WebSocket connections grow large.

### 3. Fold the People section into Messaging (one social hub)
**OpenSpec:** [`openspec/changes/archive/2026-07-18-fold-people-into-messaging/`](../openspec/changes/archive/2026-07-18-fold-people-into-messaging/) — **shipped & archived** (2026-07-18).
**What:** retire the standalone People page/nav; make Messaging the single social hub — discover + search people, follow/unfollow, a **lite social profile in a right-side SidePanel** (identity + follow + followers/following with follow-from-there + Message on mutual), and start chats. Extract a shared `PersonRow` (kills the People-page / follow-list-modal / messaging-search triplication). Redirect old `/people*` links → `/messages`. Mostly frontend; backend already has all endpoints (`social-service` incl. `follows_me`).
**Risk:** Medium · UX/nav churn + nested overlays (followers list over the profile panel) + must not 404 old deep links. Rich profile (progress/achievements) intentionally dropped from the messaging profile.

### 4. Separate notifications from messages + scale the notification center
**OpenSpec:** [`openspec/changes/archive/2026-07-18-separate-notifications-and-messages/`](../openspec/changes/archive/2026-07-18-separate-notifications-and-messages/) — **shipped & archived** (2026-07-18). (Deferred: dock scroll-up "load older" — dock already loads a bounded latest page.)
**What:** stop putting direct messages in the general notification bell (they duplicate the dock/toast/inbox); make the bell a proper notification center — **latest ~15 + "Load more"** (cursor pagination), **per-item dismiss + clear-all**, **retention purge** of old read notifications, and **type-driven rendering** so new kinds need no schema change. Messages stay their own surface (unread count + toast + dock); wire conversation "load older" and make `aggregate_unread` a single query.
**Risk:** Low-Medium · mostly additive; one intentional removal (messages out of the bell). No schema change. Retention must only delete **read** rows.
**Deferred within this:** live push of non-message notifications over WebSocket (bell still polls + `notifSignal` nudge); per-user row cap.

### 4. Lucy error-correction answer cache
**OpenSpec:** [`openspec/changes/add-lucy-error-correction-cache/`](../openspec/changes/add-lucy-error-correction-cache/) — proposed, **not yet implemented** (`/opsx:apply` to start)
**What:** cache the LLM explanation for "why did I get this wrong?" keyed by `(exercise_id, is_correct, normalized_answer)` so repeat identical error-correction turns are served from the DB with zero LLM call. Includes invalidation-on-exercise-edit + TTL.
**Risk:** Medium · **Why:** cuts repeated LLM cost (many learners make the same wrong choice); watch cache-staleness on content edits.

### 5. SEO & marketing site — follow-ups
**Feature doc:** [`docs/features/seo-and-marketing-site.md`](features/seo-and-marketing-site.md) — the core work shipped 2026-07-16; these are the known gaps left behind.

| # | Task | Risk | Notes |
|---|---|---|---|
| 5a | **`www` → apex 301 in nginx.** `praxis924.com` and `www.praxis924.com` both serve 200 with no redirect = duplicate content. | **Low** | Canonical tags mitigate it, but the redirect is the real fix. Host-managed config — update [`docs/ops/nginx/praxis924.conf`](ops/nginx/praxis924.conf) *and* re-apply on the box (keep certbot's TLS block). Cert SAN already covers both. |
| 5b | **Plausible account + `NEXT_PUBLIC_PLAUSIBLE_DOMAIN` repo variable.** | **Low** | Code is shipped and inert until the variable is set — no analytics data is being collected today. Bare domain, no scheme. |
| 5c | **Search Console + Bing verification tokens** (`NEXT_PUBLIC_GOOGLE_SITE_VERIFICATION` / `..._BING_...`). | **Low** | Until these are set there's no visibility into impressions/queries/coverage — i.e. no way to tell if any of the SEO work is working. |
| 5d | **Per-lesson metadata.** `generateMetadata` on `/learn/lessons/[id]` (+ frameworks/technologies). | **Medium** | Lessons are in the sitemap but every one shares the generic title/description/OG card — the main reason indexed lessons won't rank on their own topic. Highest-value item here. |
| 5e | **Lawyer review of `/terms` + `/privacy`.** | **Low now / High later** | Both carry a visible "not lawyer-reviewed" note. Becomes blocking before paid plans or a real EU user base. |
| 5f | **Self-serve account deletion + data export.** | **Medium** | `/privacy` currently documents both as *manual requests* because no endpoint exists. If the manual path gets slow, this becomes a compliance problem, not a nicety. |
| 5g | **Admin UI for contact messages.** | **Low** | `GET/PATCH /contact/admin/messages` exist; triage is Swagger-only today. Admins are emailed each message, so this is convenience. |

### 5c. Disarm the destructive reset before curriculum generation
**Origin:** V2 baseline migration, 2026-07-21 ([postmortem](postmortems/2026-07-21-v2-baseline-migration.md)).
**Status:** Planned — do before or alongside v2 curriculum generation.

`backend/app/scripts/reset_content.py` did its one-time job and its destructive path is still
runnable. Today that is not an accident risk (four explicit flags, and there is no content to
delete), but **the moment the v2 curriculum exists, a re-run deletes it.** The change's own spec
says a destructive reset is permitted "at most once, pre-launch only" — so the guarantee should be
enforced in code, not left to discipline. Add a permanent kill-switch to the `--execute` path (e.g.
a hard refusal unless an explicit, deliberately-awkward override is set, or a persisted "already
performed" marker). **Keep** the `--grant-founding-testers` recovery utility and the script's tests
and audit value — only the destructive path needs disarming. `send_v2_notification.py` is also a
spent one-time utility; its ledger lives on the uploads volume, and it can be removed once there is
no chance of a re-send being wanted.

### 5b. Streak reminders have never been sent (silently dead scheduled job)
**Status:** Fixed on the `fix-streak-reminder-scheduler` branch; **not deployed**.
**Found:** 2026-07-18, reading backend logs during the Stage 2 observation window — not by any alert.

`send_streak_reminders_scheduled` was decorated `@DBOS.scheduled` but not `@DBOS.workflow()`. The scheduler builds each run's workflow id from `get_dbos_func_name()` on the decorated function, so every 18:00 UTC firing raised `DBOSWorkflowFunctionNotFoundError` and the job never ran.

**Why it hid for so long:** the scheduler thread catches the exception and logs it at **WARNING**. Nothing 500s, nothing alerts, the feature is simply absent. DBOS conductor connection spam (an unrelated, separate issue — roughly one ERROR line per second) buries it further.

**Real impact is small but not zero:** VAPID keys are configured and production holds **2 push subscriptions**, so two learners would have received reminders and never did. That is the argument for shipping it soon and *not* the argument for breaking Batch A's config-only contract — see the sequencing note below.

An AST guard (`test_scheduled_jobs_are_workflows.py`) now fails the build if any `@DBOS.scheduled` function is not also a workflow, plus a companion test asserting the discovery still matches something so it cannot pass vacuously.

**Adjacent, not fixed:** the DBOS conductor spam itself. `DBOS_CONDUCTOR_KEY` is unset/invalid (`application practice_ai not found`), producing a continuous ERROR-level reconnect loop that makes real errors hard to see — as this bug demonstrates. Worth either configuring or disabling.

### 6. Stage 2.1 — post-observation maintenance (before Stage 3)

**Origin:** the 2026-07-18 Stage 2 production deploy + smoke test (`openspec/changes/preserve-exercise-attempts-on-regeneration`, [ADR 0010](decisions/0010-exercise-identity-slot-key-vs-uuid.md)). Deliberately **not** shipped inside the Stage 2 observation window — none of these is urgent enough to justify another deploy while the identity change is being watched.

| # | Task | Risk | Notes |
|---|---|---|---|
| 6a | ✅ **DONE 2026-07-19.** `GROQ_MODEL` was a dead model name — `meta-llama/llama-4-scout-17b-16e-instruct` returns HTTP 404 `model_not_found` on every call; the chain then fails over to NVIDIA, which is slow. Confirmed live in prod 2026-07-18. | **Low** | Config, not architecture — see [SRE playbook Play 9](ops/sre-troubleshooting-playbook.md). Highest ROI item here: one prod lesson regeneration took **~12 minutes**, nearly all of it paying the failed-Groq → slow-NVIDIA cascade on each of ~15 LLM calls. **The stale name lives in THREE places, and a push fixes none of them on prod:** `config.py:59` (field default), `docker-compose.yml:70` (`${GROQ_MODEL:-<stale>}`), and the server's git-ignored `.env`. Compose interpolates `.env` into a container env var, and an env var beats the pydantic field default — so **editing `config.py` and pushing is a no-op in production**. The real fix is an on-box `.env` edit plus `docker compose up -d backend`; the two committed defaults are fixed in the same batch only so a fresh environment doesn't inherit the dead name. Pick a currently-listed model from `console.groq.com/docs/models` — do not trust any name written in this repo. |
| 6b | ✅ **DONE 2026-07-19 (deployed + verified).** `order_index` collided on lessons with legacy exercise kinds — both persistence paths assumed a lesson's positions start at 0 and run contiguously (`_persist_exercises_step` passed the enumerate index; `_persist_fill_exercises_step` passed the exercise *count*), so planned mcq slots landed on positions the legacy `fill_blank`/`calculation` rows already held. Observed in production on the smoke-test lesson: positions 3–6 each holding two rows. **Implemented on the `batch-b-presentation-order` branch; not yet deployed.** | **Low** | Ordering ambiguity only — no data loss, no attempt loss, no identity error. Fixed as one authority (`app/services/presentation_order.py`), not two patches: `allocate_presentation_order()` seeds from `MAX(order_index)` over *all* exercises including admin-authored ones, and hands out positions lazily so only inserts consume one. An AST test fails the build if any `Exercise(order_index=...)` bypasses it — `LessonSection` is deliberately out of scope. The `existing_exercise_count` field was removed from the fill-gaps plan entirely: it *was* the bug's source, and leaving it invites its reuse. |
| 6c | ~~**Tag the release** `v2.0-exercise-identity` at `76f710d`.~~ **Done 2026-07-18** — pushed during the observation window after verifying it ships nothing: CI triggers only on `push: branches: [main]` and PRs, and Deploy is gated on CI's `workflow_run`, so a tag push starts no workflow (confirmed against the Actions run list). | **Low** | Gives Stage 3 and any future rollback a named reference point for the architectural boundary. |
| 6d | **Release retrospective:** `docs/releases/v2.0-exercise-identity-retrospective.md`, written at the **end** of the observation window (it needs the window's findings to be worth writing). 1–2 pages: problem statement, Stage 1, Stage 2, production verification, bugs found, lessons learned, why Stage 3 exists. | **Low** | Deliberately a different document from [ADR 0010](decisions/0010-exercise-identity-slot-key-vs-uuid.md): the ADR answers *what was decided and why*, the retrospective answers *how we got here* — the sequencing, the failed assumptions, the cost. Six months from now "why do exercise revisions exist?" is answerable from OpenSpec; "why did this take three stages and what did we learn?" is not answerable from anything currently written. Needs a `docs/releases/` directory (first of its kind) — add it to [`docs/README.md`](README.md)'s index when it lands. |

**Replacement `GROQ_MODEL` candidates — researched 2026-07-18 from `console.groq.com/docs/models` and `/docs/rate-limits`. RE-VERIFY before using: this list is exactly the kind of written-down model name that Play 9 exists because of.** The current value `meta-llama/llama-4-scout-17b-16e-instruct` does **not** appear in the production list at all, which is consistent with its HTTP 404.

| Model ID | TPM | TPD | Notes |
|---|---|---|---|
| `llama-3.3-70b-versatile` | 12K | 100K | Highest TPM. Was the default *before* the switch to scout — known-good with this codebase's strict-JSON prompting. |
| `openai/gpt-oss-120b` | 8K | 200K | Double the daily budget; different model family. |
| `openai/gpt-oss-20b` | 8K | 200K | Same limits as 120b, smaller model. |
| `llama-3.1-8b-instant` | 6K | 500K | Highest daily budget, lowest TPM, weakest model — poor fit for lesson prose. |

**DECIDED 2026-07-19: `llama-3.3-70b-versatile`**, subject to one gate — **re-confirm it is still in Groq's active model list immediately before the deploy**, and pick the current supported equivalent if it has been retired or renamed. Forcing a name from a table written the day before is the same mistake this whole item exists because of.

`openai/gpt-oss-120b` was considered and **deliberately deferred**: switching to it changes two variables at once — the model family and its behavioural characteristics (JSON adherence, output style, latency). Batch A's job is to return a broken configuration to a working state, not to evaluate models. Revisit only if TPD actually binds during V2 bulk generation, and treat it as a change needing a generated lesson reviewed for quality, not a config tweak.

**Why `llama-3.3-70b-versatile`:** TPM is the limit that actually binds per-call here, because the grounded source (capped at `MAX_SOURCE_CHARS`) is re-sent in every prompt, and 12K is the highest available. It is also the model this codebase ran on before, so the JSON-strict prompting in `review_lesson` / `classify_technology` / `generate_syllabus` and Lucy's `[[TOOL]]` marker are all known to work with it.

The known catch: its 100K TPD is what the original switch to scout was trying to escape (see Play 7). That is acceptable now and worth re-testing at V2 bulk generation, for two reasons — exhausting Groq's daily budget is a **slowdown, not an outage** (NVIDIA answers on failover, which is exactly what production is doing today), and `openai/gpt-oss-120b` is available as a 2× TPD fallback. Treat a family switch to `gpt-oss` as a real change, not a config tweak: it needs a generated lesson reviewed for quality and a check that JSON parsing still holds.

**BATCH A RESULT — executed 2026-07-19, verified.** Model gate re-checked first (`llama-3.3-70b-versatile` still a production model, not deprecated). Docs push → CI 10m47s green → Deploy 59s green. `.env` backed up to `.env.bak-2026-07-19`, one line changed, backend recreated.

| Check | Result |
|---|---|
| Container took the new value | ✅ `printenv GROQ_MODEL` = `llama-3.3-70b-versatile`; startup logs `Using Groq for LLM generation (model=llama-3.3-70b-versatile)` |
| `model_not_found` 404s | ✅ **0** (was every single call) |
| `nvidia answered after groq produced nothing` | ✅ **0** — Groq is back in the path, not being stepped over |
| Any failover at all / all-providers-failed | ✅ 0 / 0 |
| **Latency, same lesson, full regeneration** | **16m 19s → 55.2s (17.7× faster)** |
| Learner data | ✅ unchanged: 52 attempts, 0 orphans |
| Stage 2 upsert still correct | ✅ 14 exercises, 0 null slot keys, mcq content rewritten, legacy `fill_blank`/`calculation` untouched |

**New behaviour to watch:** Groq now returns **429 rate-limited** and `_chat` backs off and retries (8 backoffs across the run) instead of failing over. That is the 12K TPM ceiling, and it is a *retry*, not a failover — qualitatively different from the 404. It did not prevent completion and the run was still 17.7× faster, but TPM is now the thing to watch during V2 bulk generation, exactly as predicted. `openai/gpt-oss-120b` remains the 2× TPD fallback if daily budget becomes the binding limit instead.

**Trap found while executing (now in Play 9):** a bare `docker compose up -d backend` on the server tries to BUILD (the base compose file has a `build:` section) and dies at `failed to fetch oauth token: denied`, leaving the OLD container running with the OLD environment. It reads as a failed command rather than a failed change. Always pass `COMPOSE_FILE=docker-compose.yml:docker-compose.prod.yml`, as CD does. Verifying with `printenv` is what caught it.

**BATCH B RESULT — deployed and verified 2026-07-19.** Merged into `main` (one docs conflict in this file, resolved by taking each side's true version), full suite green on the **merged** result (283 passed) before pushing — the merged combination had never been tested until then. CI 10m18s, Deploy green.

Verified against a falsifiable prediction rather than a smoke test. Target: `CRUD Operations with Python` (`3c4b847b`), a draft lesson holding 4 legacy `fill_blank`/`calculation` exercises at positions 0-3 and **zero** mcq — so regeneration had to INSERT all 10 planned slots, which is precisely the case that used to collide.

| | Predicted pre-Batch-B | Actual post-Batch-B |
|---|---|---|
| Legacy rows | 0, 1, 2, 3 | 0, 1, 2, 3 — untouched |
| 10 new mcq slots | 0-9 (colliding) | **4-13** |
| Collisions | 4 | **0** |

14 rows, 14 distinct positions. Learner data unchanged (52 attempts, 0 orphans); no Groq 404s, no failovers, no unexpected errors; run took ~55s, consistent with the Batch A latency finding.

**Batch B is preventive, not curative — and one lesson still shows the old damage.** The allocator only assigns a position on INSERT; regeneration UPDATES existing slots, which keep the position they already hold. So `8825a9a6` still carries its 4 collisions (14 rows, 10 distinct positions) and regenerating it will not repair them. That is the only affected lesson in production, it is a draft, and the v2 baseline reset removes it — so it is deliberately left alone rather than hand-patched. If the reset slips and it starts to matter, the repair is a one-off renumbering of that lesson's `order_index` values, not a code change.

**STAGE 3 — deployed 2026-07-19, with an incident. Read this before writing another migration.**

Merged on an integration branch, full suite green on the merged result (326 passed), both migrations round-tripped on a scratch Postgres (forward → downgrade ×2 → forward) and drift-checked clean. The merged suite earned its keep immediately: Batch B had removed `_persist_fill_exercises_step`'s `start_order` while a Stage 3 test still passed it — different files, so git merged them with no textual conflict and only running the merged suite found it.

**Then the deploy failed anyway, and left production half-changed.** CD starts the backend *before* it runs migrations. `create_all` therefore created `exercise_revisions` (a new table — that is the documented hybrid model), and the migration's unconditional `op.create_table` then hit `DuplicateTable`, failing the whole migration step. Net state: new code live, revisions table present, **`exercise_attempts.exercise_revision_id` absent** — so `record_attempt` wrote a column that did not exist and every attempt 500'd. Exposure was small (0 attempts in the preceding 32h) but real.

**Remediation, fix-forward:** before stamping, the live table was diffed against a migration-built one (`pg_dump --schema-only -t exercise_revisions`, both sides). One real difference — `hash_version` had no DB default, because the model said `default=1` (Python-side) while the migration said `server_default="1"`. Stamping over that would have frozen the divergence invisibly. So: `ALTER ... SET DEFAULT 1` → `alembic stamp b8e5f2a4c6d7` → `alembic upgrade head`. Verified after: head `c9f6a3b5d8e2`, column and FK present, `hash_version` default 1, and a **real attempt submitted through the API returned 200 and carried its snapshot** (`has_snapshot = t`, question text stored) — which also confirmed the lazy get-or-create path giving pre-Stage-3 exercises their first revision.

**Three fixes so it cannot recur** (all in the follow-up commit): the migration now skips when the table already exists; the model declares `server_default="1"` so `create_all` and Alembic build the same schema; and `CLAUDE.md`'s hybrid-schema section carries both rules.

**Production data note:** the end-to-end check submitted one real attempt from the admin account, so the count moved **52 → 53**. Left in place rather than deleted — it is genuine data and hand-deleting learner-shaped rows is its own risk — but the baseline for any future comparison is 53, not 52.

**Release sequencing (frozen 2026-07-18).** Observation window baseline is **2026-07-18 11:26 UTC** — the last container recreate, caused by a docs-only push (see the CD-gating note in `CLAUDE.md`). After the window:

1. **Batch A** — push the held docs commits together with the `config.py` / `docker-compose.yml` default fixes, **and** edit `GROQ_MODEL` in the server `.env` + recreate the backend. Note the `.env` edit is the part that actually fixes prod (see 6a); the push alone would change nothing. Then regenerate one representative lesson, measure end-to-end latency against the ~12-minute baseline, and confirm from the logs whether Groq now answers or still fails over.
2. **Batch B** — `allocate_presentation_order()` (6b) with its regression tests and a mixed-legacy-lesson smoke test. Kept separate because it is a functional change and deserves its own verification.
3. **Retrospective** (6d) — written after, not bundled with either deploy; it needs the window's observations to be worth writing.

   **Where the scheduler fix (item 5b) goes:** deliberately NOT folded into Batch A. Batch A's whole value is being config-and-docs only, so that if production misbehaves afterwards the cause is unambiguous; quietly adding a code change because "we're deploying anyway" destroys exactly that. It is a one-line fix with its own build-failing guard and a blast radius of two subscribed learners, so it can ride its own small deploy whenever convenient. If it is ever bundled, say so explicitly — "Batch A now also includes a scheduler fix" — rather than letting the batch's meaning drift silently.
4. **Stage 3** — immutable exercise revisions. **Implemented and living on the `stage-3-exercise-revisions` branch, not on `main`.** CD is gated on the branch, not on what changed (see `CLAUDE.md`), so leaving Stage 3 on `main` would have shipped it — with its two migrations — inside the "zero code risk" Batch A deploy, destroying the attribution that motivated splitting the batches at all.

   **That branch also carries `277ef26`, an unrelated fix** that registers `contact` and `push_subscription` in `app/models/__init__.py`. It rides along only because it was found while testing the Stage 3 migration; it is not Stage 3 work, and it must not be dropped when the branch is merged. Until it lands, `alembic revision --autogenerate` emits `drop_table('contact_messages')` and `drop_table('push_subscriptions')` — harmless while nobody runs autogenerate, which is why it was safe to hold. Cherry-pick it onto `main` for Batch A if that changes.

   Re-run the suite and the migration round-trip **on the merged result** before deploying Stage 3: the green run recorded for those commits happened while they sat on `main`, and by then `main` will have moved.

**Design note carried forward from the Stage 2 review:** keep three concepts separate as this evolves — `slot_key` is *identity*, the planner's slot position is *logical plan position*, and `order_index` is *presentation order*. They coincide today for freshly generated lessons, which is exactly what makes 6b easy to reintroduce. Note the backfill (`f6c3d0e2b4a5`) derived slot keys **from** `order_index` for pre-Stage-2 rows, so the two were genuinely coupled at one instant in history — that coupling is now frozen in the backfilled keys and must not be re-created going forward.

---

### 7. Domain `kind` picker needs author-facing guidance — *UX, not urgent*

The domain create/edit form exposes the raw `DOMAIN_KINDS` values verbatim:

```
core · specialization · framework · library · tool
```

That is the storage vocabulary, not authoring vocabulary. Nothing on screen tells a content
author when a domain is a `specialization` versus a `framework`, and the distinction is not
self-evident — "Web Development" and "Django" could each plausibly be argued into either. The
field also has no functional consequence today (unlike the branch-XOR-leaf rule, which the UI
does explain at the point of action), so a wrong choice is silent and only shows up later as an
inconsistent catalogue.

Adequate for a solo admin who set the vocabulary; a problem as soon as anyone else authors
content, or when the syllabus generator starts proposing domains and needs a rule for which
kind to emit.

**Not a code change now** — noted deliberately during the Phase 3 close-out so it is not
rediscovered later. Options when it is picked up, roughly in order of cost:

- Helper text under the select, one line per kind.
- Rename the options to author-facing labels while storing the same values
  (e.g. `specialization` → "Specialization — a branch of the subject").
- Document the vocabulary once in the taxonomy brief and link it from the form.
- Decide whether `kind` should drive anything at all (icons, ordering, learner-facing grouping).
  If it stays purely descriptive, that is worth stating explicitly too.

Related: [`plans/v2-curriculum-taxonomy-brief.md`](plans/v2-curriculum-taxonomy-brief.md),
[ADR 0011](decisions/0011-content-v2-domain-hierarchy.md) §D11 (kind is a validated string, not
a PG enum).

---

### 8. 🟡 DECISION NEEDED — Generator-side Lesson Visual System (LVS) integration

**Status: blocked on a product/pedagogy decision, not on engineering.** Investigated read-only
2026-08-17 (no code changed, no generation run, no published content touched); do not implement
any of the options below without that decision first.

**Current finding.** The Lesson Visual System's renderer is real and already
production-capable: `frontend/src/shared/ui/markdown/lesson-visuals.tsx` implements **7 visual kinds**
(`flow`, `reveal`, `memory`, `bars`, `compare`, `tokens`, `spectrum` — the file's own header
comment is stale and lists only 6), each with a line-based DSL that degrades to a legible plain
fallback for any renderer that doesn't recognize it. **6 of the 7 kinds already appear in real,
hand-authored content** (`content_pool/python/genai-fundamentals/sections.json`), confirming the
format and rendering path both work end-to-end today — verified directly, not assumed:
`markdown.tsx` routes ` ```visual:<kind> ` fences to it via the `code` block's language string
(only `remarkGfm` is loaded, no `rehype-sanitize` strips unknown fence languages), and nothing in
`content_generation.py` / `content_hash.py` / pool export-import mutates or truncates generated
section content (`MAX_SOURCE_CHARS` caps prompt *input*, never generated *output*).

**The actual gap:** `llm_service.py`'s `_rich_formatting_guide()` — the shared instructions
appended to every section generate/improve/revise prompt — only ever mentions `mermaid`.
`visual:` is not mentioned anywhere in any generation prompt, so the AI generator has never once
produced one; every existing use is hand-authored.

**Why this is deferred rather than just wired up.** Adding generator awareness is not a small
technical integration — it changes *teaching/pedagogy policy* by letting generated lessons
decide when and where a visual block belongs. Two existing owner-ruled documents govern this,
and both predate this investigation:
- [`plans/lvs-learning-visual-system-charter.md`](plans/lvs-learning-visual-system-charter.md)
  (2026-08-05) explicitly authorized building the renderer's "minimum visual vocabulary" —
  covers what already exists — but its own Layer-1 definition says the generator emits
  *pedagogical intent*, decided by design, not autonomously.
- [`product/learning-visual-system-proposal.md`](product/learning-visual-system-proposal.md)
  (same date) records an **EXECUTION FREEZE**: *"no more architecture, no more pedagogy
  changes, no more visual ideas... until the F1 retrospective,"* plus the owner's own explicit
  caveat — *"ye AI se automatically nahi aayega"* — the teaching language must be designed
  first; the generator follows it, rather than the AI deciding visual pedagogy itself.
- Per [`project-plan.md`](project-plan.md) §7 ("Future — not scheduled"), the **F1
  retrospective this freeze is conditioned on has not happened yet** — it's sequenced after
  publish + a 2–4 week observation window, neither of which is marked done.

**Proposed future decision (do NOT implement any of these now):** once the F1 retrospective
happens, decide whether the generator should (1) remain visual-agnostic permanently, (2)
receive explicit deterministic visual-authoring rules (a rule engine deciding kind-per-concept,
not a free-form prompt instruction), or (3) receive a constrained visual-selection policy (the
generator picks from a short, pre-approved list of kind↔pattern mappings, never invents new
pairings). **If any option is approved, reuse the existing renderer/DSL as-is** — the 7 kinds
and their formats are proven; this decision is about generator POLICY, not new visual
architecture.

**Sequencing note:** if the pending 7-lesson `control-structures-and-functions`
research-regeneration batch (see `project-plan.md`'s content-regeneration tracking) is intended
to establish the platform's final generation-quality baseline, resolve this decision first —
generating those 7 now and adding visual awareness later would mean regenerating them again to
match whatever baseline gets decided.

**Related fix, already shipped (2026-08-25) — do not re-open:** regeneration used to silently
delete pre-existing hand-authored `visual:` blocks (found on `How ChatGPT Actually Thinks`,
whose flow + context-window visuals vanished after Research & Generate). Fixed deterministically
in `services/visual_preservation.py` — `_persist_sections_step` now extracts any `visual:`
fences from the section being replaced and re-splices them onto the freshly generated content of
the same `section_type`, never asking the LLM to reproduce them.

A second regression surfaced the same day on manual preview of that fix: preservation alone
dumped every recovered block after the whole regenerated section, detached from the concept it
illustrated (present on the page, not teaching at the right moment). Also fixed in the same
module: each block is re-anchored to the new section's matching **heading** (deterministic word-
overlap match against the heading text, not the LLM), then spliced in right after that heading's
first paragraph — "explanation, then its visual" — instead of at the end. A heading that no
longer exists anywhere in the regenerated content (concept genuinely dropped, not just reworded)
falls back to append-at-the-end rather than being dropped. Both regressions covered by
`test_visual_preservation_regression.py` (10 tests: preservation, anchored placement, and the
no-match fallback, across both the live-overwrite and draft-first paths).

**Not yet wired into `content_generation.generate_all_pending`** — that path only ever touches
lessons that have never been generated (`pending`/`failed`), so there is nothing to preserve or
anchor there today. If a future "regenerate all existing lessons" bulk feature is built, it must
call `preserve_visuals()` the same way, or both regressions reopen at bulk scale.

Risk: N/A until decided (this is a decision gate, not scheduled engineering work).

---

### 9. Generation Run History Index — *admin observability, non-blocking*

**Status: Planned. Explicitly non-blocking** (owner, 2026-08-17) — recorded while fixing the
dashboard's generation framing, deliberately not built then.

`/admin/runs/[runId]` (a single run's detail) already exists, so the concept and the route
namespace are in place; there is **no index/list page** at `/admin/runs`. Today the only
run-level view is the last 10 runs embedded in the dashboard summary, and the per-lesson
`RunHistory` disclosure — neither answers "show me every failed run this week."

Shape when it's worth building:

```
/admin/runs
Filters: [All] [Queued] [Generating] [Completed] [Failed]
Lesson | Type | Status | Attempt | Started | Duration
```

Needs a paginated list endpoint over `generation_runs` (the model already carries everything
the columns need: `kind`, `status`, `attempt`, `queued_at`, `error`, `result_summary`).

**Do not build this to diagnose "N failures" on the dashboard** — that read is already
answered by `generation_queue.needs_attention` (item in Done below). This is for volume/workflow
observability once generation throughput actually matters.

Risk: Low (read-only admin surface, no schema change).

---

### 10. LessonRevision retention / pruning policy — *data-growth decision, non-blocking*

**Status: Planned (needs a decision before code). Non-blocking** (owner, 2026-08-17).

`lesson_revisions` rows are written by `snapshot_lesson()` before every overwrite (regenerate,
fill_gaps, revise, manual edit, restore, sync_pull) and carry the full `sections` + `exercises`
+ `citations` JSON of the lesson as it was. **Nothing ever deletes or prunes them** — there is
no retention code anywhere in `services/lesson_revisions.py`.

Why this is the real growth vector, and why the obvious suspect is not:
- `generation_runs` is **metadata only** — no prompts, no raw LLM responses, no generated
  payload. A failed attempt costs a few hundred bytes. Leave it alone; it is the audit record,
  and it is cheap.
- `lesson_revisions` is where content volume actually accumulates: ~435 lessons × every
  overwrite × full lesson JSON, unbounded, on the **same 50 GiB root volume as production
  Postgres** (see CLAUDE.md — there is no separate data EBS and no scheduled backups).

Decide, then implement:
1. Retention rule — keep last N per lesson? keep everything newer than X? always keep the
   restore-relevant ones regardless of age?
2. Whether pruning is a scheduled job or runs opportunistically at snapshot time.
3. What a pruned lesson's history UI says, so a gap doesn't read as data loss.

⚠️ Restore is the constraint: `LessonRevision.citations` is nullable-on-purpose (`NULL` = "not
recorded", `[]` = "explicitly none"), so any pruning must not orphan a revision an author can
still see and click Restore on.

Risk: Medium (deletes learner-adjacent content history; needs the policy agreed first).

---

### 13. Coding Mentor — editor-aware Lucy, hint ladder, behaviour tests, voice — *future, not scheduled*

**Status: On hold (owner, 2026-12-18: polish the existing product first). Each item later gets its own OpenSpec change + owner review.** Added 2026-12-17
after reviewing an external reference project ("Ducky", a LiveKit voice coding mentor). We adopt
**ideas only**: its mentor prompt, notes and scenarios are unlicensed, so do not copy them.
**Full design note:** [`plans/coding-mentor-future-work.md`](plans/coding-mentor-future-work.md).

**The gap:** Lucy never sees a coding challenge. Challenge Runs/Submits live in `ChallengeAttempt`,
but Lucy's error-correction context only loads quiz `ExerciseAttempt`s, and the practice page sends
the learner out to `/chat` with lesson grounding only.

| # | Item | Effort | Risk | Order |
|---|---|---|---|---|
| C1 | **Editor-aware Lucy**: ask Lucy inside the practice page; send code + cursor + last run as per-turn context (not persisted, fenced, caller-scoped, still one LLM call) | M | Medium | 1st, with C2 |
| C2 | **No-spoiler hint ladder for challenges**: question → concept → pseudocode → max one line; refuse the full solution under pressure | S | Medium | with C1 |
| C3 | **Lucy behaviour suite**: simulated-learner scenarios + LLM judge, `pytest -m behaviour`, never gates CI | M | Low | can start now |
| C4 | **Lucy acts in the editor**: highlight a line, one-line ghost suggestion (Monaco inline completion) via AG-UI events | M | Medium | after C1–C3 |
| C5 | **Voice mode for Mock Interview**: needs an owner decision + ADR on stack, cost and privacy first | L | High | last |
| C6 | **Per-challenge private mentor notes** (insight, pitfalls, hint rungs, optimal), server-side only | M | Medium | with/after C2 |

**Not adopted:** a browser Web Worker test runner (our sandbox is stronger), and a proactive idle
nudge (conflicts with "notices, never pesters"; only a non-interrupting "stuck? want a hint?"
affordance may be evaluated, as an owner decision).

---

## Done (recent, for reference — prune when archived)

- **Admin dashboard generation framing + `needs_attention`** (2026-08-17) — the dashboard's "Generation Queue" card was showing **lifetime `generation_runs` counts** as if they were queue depth, so "Failed 30/116" made a healthy platform look broken. A failed *run* is not a failed *lesson*: attempts 1–3 dying before attempt 4 succeeds leaves 3 failed rows behind a perfectly good lesson. Card renamed to **Content Generation**; `generation_queue` gained `active` (queued+generating = actually in flight) and `needs_attention` (**lessons** still at `generation_status = failed`, counted once each); the red banner now fires only on `needs_attention` and deep-links to `/admin/content?generation_status=failed`, otherwise a quiet "N failed runs in history — all retried successfully." Content Library rows label both dimensions (`AI Queued` + `Content Draft`) since generation state and publication state are independent. Covered by [`test_dashboard_needs_attention.py`](../backend/app/tests/test_dashboard_needs_attention.py) (5 tests, incl. rescued-by-retry and many-failed-runs-one-lesson). Second pass same day closed the dashboard's **information architecture**, not just the generation wording: a Published / AI Drafts / Needs Review hero row now leads (content is the product; generation runs are an implementation detail), the two side-by-side run lists merged into ONE chronological **Recent Activity** feed carrying lesson *titles* instead of truncated UUIDs, and the duplicated Pending Review / Generating cards were dropped. New `content_counts.ai_drafts` = `generated AND draft` — the raw `draft` count was wider and would have claimed a review queue that included lessons with nothing generated yet. A third pass found the SAME runs-vs-lessons bug in the review pipeline: `Needs Review` counted open review RUNS (86) while `Never Reviewed` counted LESSONS (403), so the buckets never summed to the 435 lessons shown elsewhere on the page. All four `content_quality` buckets are now lesson-scoped with explicit precedence (open > failed > resolved), partition the catalogue exactly, and the card states its denominator. Recent Activity capped at 5 with one row per lesson (newest event wins) and an exact timestamp on hover; Content Library tabs say **AI Generated / AI Failed** so lesson state cannot be read as run state. **The boundary this dashboard now holds everywhere: runs are operational history, lessons are product state** — violating it is what produced both misleading metrics. 9 tests. Deliberately **not** done: a lesson-level research status column (research truth stays with the resolver's `no_pack`/`pack_not_ready` reasons and the pack's own state — a second representation would drift).

- **Exercise identity (Stages 1–2)** — attempts survive regeneration (`SET NULL`, Stage 1) and regeneration is now a `(lesson_id, slot_key)` upsert that never deletes (Stage 2). Deployed and verified in prod 2026-07-18: a regenerated lesson kept every exercise UUID, inserted only the genuinely new slots, left non-planned legacy rows untouched, and held `exercise_attempts` at 52 with zero orphans. See [ADR 0010](decisions/0010-exercise-identity-slot-key-vs-uuid.md). Stage 3 (immutable revisions) is still open in the change's `tasks.md`; follow-ups are item 6 above.
- **SEO & marketing site** — contact form (public API + `/contact`), full metadata/OG/Twitter, robots, sitemap, `next/og` OG image, JSON-LD, legal pages, Plausible wiring, and CI guards against the de-index trap (2026-07-16). See [`features/seo-and-marketing-site.md`](features/seo-and-marketing-site.md); follow-ups are item 5 above.
- **DB: timezone-aware timestamps** — migration `c2d3e4f5a6b7` (2026-07-13).
- **DB: missing FK indexes** — migration `b1c2d3e4f5a6` (2026-07-13).
- **DB: design doc refresh** — `docs/architecture/database-design.md` re-synced to schema (2026-07-13).
- **Lucy safety-fallback fix** — cheat requests no longer get the crisis-line reply; change `add-lucy-ai-teacher` archived (2026-07-12).
