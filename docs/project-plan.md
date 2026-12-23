# Project Plan — Praxis924 (canonical work tracker)

> **This is the single source of truth for "what is done, what is next, and what is left" — from
> the start through beta and into the future.** Start here to see the whole arc on one page.
>
> **How this relates to the other docs (this doc links *out*, it does not duplicate):**
> - [`project-status.md`](project-status.md) — the *weekly snapshot* (percentages, feature matrix, known issues). Point-in-time; this plan is the durable arc.
> - [`backlog.md`](backlog.md) — the *detailed technical backlog* (per-item risk, migration notes, sequencing). Each gate below links to the relevant backlog rows.
> - [`product/roadmap-and-sprints.md`](product/roadmap-and-sprints.md) — what's *shipped* vs near-term follow-ups, in product terms.
> - `openspec/changes/<name>/` — the *full proposal + design + tasks* for substantial changes.
> - `docs/plans/*.md` — code-grounded design docs for specific pieces of work.
>
> **Maintenance contract:** whenever you **start** or
> **finish** a tracked item, update its checkbox + status **here** before ending the session. If a
> gate's scope changes, edit the gate. This file is only useful if it is trusted — keep it current.

**Last reconciled:** 2026-12-17

---

## Legend

- **Checkbox:** `[ ]` not started · `[~]` in progress · `[x]` done · `[🧊]` **design frozen —
  blueprint complete, implementation deliberately deferred, NOT a blocker.** A `🧊` item needs no
  work and blocks nothing; it exists so the design is findable when its trigger fires. Do not read
  it as `[~]`. All `🧊` blueprints are indexed in the **Frozen Design Library**
  ([`plans/knowledge-system.md`](plans/knowledge-system.md) §5.1).
- **Risk:** Low (mechanical/isolated) · Medium (several modules) · High (cross-codebase / prod-data / behavioral)
- **Beta-blocking?** Yes = must ship before opening the beta · No = can trail into/after beta

---

## 1. Where we are today

| | |
| --- | --- |
| Product stage | Advanced MVP / early Phase 1 SaaS |
| Approx version | ~v0.8 |
| Feature-complete (Phase 1) | ~70–75% |
| Production-ready (Phase 1) | ~55–65% |
| Production data state | **Python Fundamentals LIVE (2026-07-23)** — 1 technology, 7 learning paths, 62 lessons, 248 sections, 619 exercises, all published. |
| Active branch | `main` (pushed commit `992f3c9`) |
| Current focus | **Experience Phase** — both blocking P0s + one owner-caught regression CLOSED 2026-08-04; Sprint 2 unblocked |

### Current Production Version
- **Backend/Frontend Code Commit:** `992f3c9` (*fix(onboarding): has_roadmap() didn't recognize the
  envelope roadmap format*) — end of a 5-commit closure series on top of the already-deployed
  `28862e5` roadmap-cache fix: `29cef7e` mobile-lane fix, `a1e3fa3` roadmap-slug hardening +
  acceptance-test fix, `9b249ed` WS guard, `b2e9282` docs, `992f3c9` the onboarding regression fix
  (found by the owner rejecting a premature "verified end-to-end" claim — see the closure entry
  below).
- **Documentation Commit:** this commit (records the closure below)
- **Production Status:** ✅ **Deployed and verified live** (final CI run `30906576959` green → CD run
  `30907459190` succeeded; all three fixes browser-verified against `https://praxis924.com`
  post-deploy, 2026-08-04)

---

### Current Experience Sprint Status
- ✅ **Foundation** (Mentor OS, Journey Authority, Onboarding, Dashboard IA, Beta Banner)
- 🧊 **Lucy Sprint 1 (Frozen)** — Pass 1–4 complete, 400ms stance crossfade + surface integration deployed (`bb2eec6`)
- ✅ **Learner Initialization P0 + Mobile Lesson Layout P0 — CLOSED 2026-08-04** (see below). Sprint 2 is UNBLOCKED.
- ✅ **Learner State Consumer Audit — CLOSED 2026-08-04** (owner-directed, same day as JA 2.0.2
  exposed the class): every learner-facing surface now either reflects the active track or labels
  itself as history — full trace, rulings, and production evidence in
  [`plans/learner-state-consumer-audit.md`](plans/learner-state-consumer-audit.md). Commits
  `83907fc`+`62805ca`, deployed + production-verified (JS→Python→JS round-trip, all widgets).
  Two pre-existing items surfaced and parked there: the skill-tagging coverage gap (~16% of
  exercises) and the Lucy-presence-vs-Mentor-Notes evidence-floor mismatch (Sprint 4 candidate).
  Watch item: two transient 500s on a brand-new account's first authenticated writes
  (attempt/complete), retried clean — check backend logs if it recurs under real load.
- ⏳ **Sprint 2 — Dashboard Polish** — ready to start. Mantra: *"Remove. Don't add."*
- 🟡 **Design Benchmark → Landing Simplification (Slice 1)** — BUILT + VERIFIED 2026-08-05
  (`feat/landing-simplification`: one-idea hero, prod build + Playwright 375/1280px green);
  **merge parked** until the `main` worktree is idle. Owner-fixed queue for the rest of the
  track: merge → observe real usage → Product Narrative Audit → Learning/Mentor-Mode ADR →
  outcome-metric counters → UI Polish. Rulings + official UI-element principle:
  [`product/design-benchmark-chai-visual.md`](product/design-benchmark-chai-visual.md).
- ⏳ **Sprint 3 — Roadmap UX** — Pending Sprint 2
- ⏳ **Sprint 4 — Mentor Experience** — Pending Sprint 3

---

### Core Journey P0 Rule
> **No experience sprint may begin while a P0 affecting the learner's core journey remains open.**
> Core journey: Register → Onboarding → Dashboard → Roadmap → Lesson → Practice.

This is the project governance expression of "Confidence over capability": polishing or expanding
experience surfaces waits until the learner can reliably move through the core chain.

---

### Production Verification Tracker
> Both blocking P0 items are verified live. Lucy Sprint 1's Dashboard/Practice/Chat surfaces were
> NOT re-verified this pass (out of scope for the P0 closure work below) and remain open items —
> not a blocker for Sprint 2, since the Core Journey P0 Rule only gates on P0s, not on this tracker.

- [ ] **Lucy Sprint 1** (Dashboard, Lesson, Practice, Chat) — not verified this pass
- [x] **Mobile Lesson Layout** (375px+ responsive parity) — verified 2026-08-04, see closure below
- [ ] **Dashboard** — not verified this pass
- [ ] **Practice** — not verified this pass
- [ ] **Chat** — not verified this pass

---

### Current Known Issues / High Priority Backlog

> ⚠️ **Unresolved git merge conflict markers found in this file** (lines below, `<<<<<<< HEAD` /
> `=======` / `>>>>>>> 5d5c13e`) — pre-existing, not introduced by the language-feature work below.
> Left untouched here since it's unclear which side is authoritative; needs a human/owner pass to
> resolve before this doc can be trusted again.

- [ ] **P0/P1 hygiene — resolve the `docs/project-plan.md` merge conflict above before final
  merge/release.** Tracked separately on purpose (owner ruling, 2026-08-21): unrelated to the
  learner-language feature, must not be mixed into that work, but must not ship to production
  with unresolved conflict markers either.

#### [~] Learner language (English + Hindi) — vertical slice IN PROGRESS, started 2026-08-21
> **Owner review (2026-08-21): Slice 1 architecture APPROVED, do not redesign.** Explicitly
> praised: `preferred_language` on the learner (not a separate learner state), additive
> translation tables (no lesson duplication), English canonical, `answer` never duplicated
> (scoring can't diverge), the fallback chain, the isolated overlay service, Lucy kept at the
> delivery layer, Mentor OS/mastery/planner untouched, and the EN→HI→EN-never-touches-progress
> test. **Next ordered steps (do not skip ahead to bulk translation):** Phase 2 — one real
> production lesson + its quizzes, translated properly and verified in the actual learner UI
> (markdown/code-block/table rendering, MCQ option length, mobile layout — synthetic fixtures
> can't catch these). Phase 3 — admin workflow (English published → generate Hindi draft →
> review → publish) with translation-vs-source staleness tracked (**done below**, ahead of
> bulk translation as requested). Phase 4 — static UI string localization. Phase 5 —
> list/syllabus/search surfaces made language-consistent.
- **Goal:** learners choose English or Hindi (onboarding + header `EN | हिंदी` toggle); lessons,
  quizzes, and Lucy respond in the chosen language; technical terminology stays English; language
  is presentation-only and never touches Mentor OS/mastery/progress. Full spec: see the "Praxis924
  English + Hindi Learning Language Feature" note carried into this session.
- **Shipped so far (backend, additive/no-migration-risk):**
  - `users.preferred_language` (`en`/`hi`, default `en`) — Alembic
    `a1b2c3d4e5f6_learner_language_preference.py` (+ `create_all` guard, same pattern as every
    other hybrid-schema column here). `UserUpdate`/`UserOut` updated; `PATCH /users/me` already
    persists it via the existing generic `setattr` loop — no new endpoint needed.
  - Two additive translation tables — `lesson_section_translations`,
    `exercise_translations` (`app/models/content.py`) — keyed by `(section_id|exercise_id,
    language)`, `status: draft|published`. English stays the canonical row; a translation is
    consulted only when `status=published`, else the lesson silently falls back to English.
    `answer` is NEVER duplicated/overlaid — scoring identity stays English-only by construction.
  - `app/services/content_localization.py`: `resolve_language()` (explicit query param > stored
    user preference > `en`, unsupported values collapse to `en`) + `localize_learner_content()`
    (overlay onto `ContentLearnerOut`, never touching ids/answers). Wired into
    `GET /content/items/{id}?lang=` (`app/api/v1/content.py`).
  - Lucy: `_language_instruction(user)` appends a Hindi-delivery instruction (keep terminology in
    English, natural Hindi/Hinglish, no formal/literary Hindi) to `_build_system_prompt` at both
    call sites in `lucy_service.py` — English path is byte-identical (no instruction appended),
    same "conditional never applies silently to everyone" rule as the research evidence blocks.
  - **Staleness (investigated before touching bulk translation, per owner ask):** "how do we know
    a Hindi translation is stale when the English canonical changes?" — checked what already
    exists first rather than inventing a parallel scheme. `ContentItem.version` is ALREADY the
    answer: every content-changing path (admin section/exercise edit, `content_generation.py`,
    `generation_workflow.py`) bumps it. So each translation row snapshots `source_version` (the
    lesson's `version` at translation time); `localize_learner_content` compares it against the
    lesson's CURRENT `version` and sets `ContentLearnerOut.translation_stale`: `None` = served in
    English (nothing to compare), `False` = translation matches current English, `True` = English
    moved on since this translation was made — served (never silently dropped to a 404) but
    flagged so the UI can show "may be outdated" rather than present it as equivalent. No new
    versioning system, no schema beyond one `source_version` int column per translation table.
  - Tests: `app/tests/test_learner_language.py` (9 tests — default/persist/switch preference,
    fallback-to-English, published-overlay-with-answer-untouched, draft-never-served,
    resolve_language precedence, `GET /content/items/{id}` end-to-end, EN→HI→EN never touches
    progress/mastery columns, stale-translation-still-served-but-flagged). All passing; ran
    alongside `test_lucy_agui_stream.py` / `test_exercises_p1.py` / `test_content_projection.py` /
    `test_exercise_revision_model.py` as a regression slice (26 passed) — clean.
- **Shipped so far (frontend):**
  - `UserProfile.preferred_language` on the auth store; onboarding gets a one-time language-choice
    screen right after Lucy's welcome beat (NOT one of the four required onboarding facts —
    presentation-only, no progress dot, never blocks resume); dashboard header gets an `EN | हिंदी`
    toggle (`LanguageToggle` in `app/(dashboard)/layout.tsx`) that PATCHes the profile inline.
  - `LearnerLesson.translation_stale` typed on the frontend (`content-service.ts`) so the field
    isn't dead end-to-end — no UI banner built on top of it yet (deferred to Phase 2, once a real
    lesson exists to show it on).
  - No i18n library exists yet for STATIC UI strings (`dashboard.title` etc.) — confirmed via repo
    scan, not guessed. Static-UI localization is NOT done yet; only content (lessons/exercises)
    and Lucy are localized so far.
#### [x] Phase 2 — real production lesson, translated + verified end-to-end (2026-08-21)
> **STOP condition reached, per the owner's Phase 2 brief.** One real lesson works correctly
> end-to-end. Bulk translation and the admin translation workflow are explicitly NOT started —
> see the open items below.

- **Lesson selected:** *"Request Bodies with Pydantic"* (`python / building-rest-apis-with-fastapi`,
  id `aae287a3-2321-4d39-8f18-6e4c669668b4`) — the same lesson CLAUDE.md's MCQ-anchoring note
  already uses as its canonical example. Picked for coverage-per-risk: 4 sections (concept/demo/
  key-principles/summary), multiple Python/JSON/bash code fences, a markdown table, 10 MCQs mixing
  translatable prose options with untranslatable code/identifier options, and `version=2` (already
  regenerated once — useful for the staleness check). Full human-quality Hindi/Hinglish translation
  written for all 4 sections + all 10 exercises (question/options/solution), published against the
  real running dev stack (Docker `db`/`backend`/`frontend`, rebuilt to ship this session's code) —
  not synthetic fixtures.
- **🔴 Architectural finding — MCQ grading breaks under localized options, fixed:** the frontend
  (`exercise-item.tsx`) graded an MCQ by comparing the picked option's DISPLAYED text against
  `Exercise.answer`. That's fine in English (options and answer are the same language) but breaks
  the instant `options` is localized and `answer` correctly stays English (answer identity must
  never diverge by language) — a Hindi learner picking the right answer would be graded wrong.
  Concretely: **4 of this lesson's 10 questions have a translated-prose correct option, and would
  have graded a correct Hindi pick as incorrect; the other 6 happened to keep an untranslated
  code/identifier as the correct option (e.g. `completed`, `app = FastAPI()`) and coincidentally
  still matched — which is exactly the kind of latent bug synthetic fixtures don't surface.** Fixed
  by computing `ExerciseOut.correct_option_index` server-side from the CANONICAL English
  options/answer (`content_localization._compute_correct_option_index`, always populated,
  language-independent) and grading by POSITION on the client (`isCorrectOption` in
  `exercise-item.tsx`) instead of by text. The option shuffle (`shuffledOptions`) now carries each
  option's original index through the shuffle so the position mapping survives it.
  `answer`/`slot_key`/difficulty/skill mapping are untouched — this is a grading-correctness fix,
  not a scoring-identity change, and it benefits English too (it was a latent bug there whenever
  an option's casing/whitespace drifted from `answer`, just never triggered).
- **Verified end-to-end** (no `chromium-cli`/browser automation available in this environment —
  verified at the exact contract the UI consumes instead: real HTTP calls against the rebuilt
  Docker stack, using the frontend's own grading algorithm): register → login → `GET` lesson in
  English (default) → `PATCH preferred_language=hi` (same call the header toggle makes) → re-`GET`
  the lesson with NO `lang` override (proves stored-preference resolution, not just the explicit
  query param) → all 4 sections + all 10 exercises resolve in Hindi, same ids, same `answer` values
  as English → markdown table + code fences intact in the Hindi text (fence-count parity checked
  programmatically) → simulated the exact client grading algorithm against the server's
  `correct_option_index` for all 10 exercises → recorded a real attempt answering the first MCQ
  correctly *in Hindi* → switched back to English → confirmed English content and the attempt/
  progress record were byte-identical before and after the round trip → re-fetched the profile
  ("refresh") and confirmed `preferred_language` persisted as `en`. All assertions passed.
  `translation_stale` read `false` for the fresh translation (matches `ContentItem.version`).
- **UI-quality inspection (markdown/table/code-fence structure, since no visual browser check was
  possible):** all 4 Hindi sections have balanced code-fence counts (verified programmatically —
  no section is left with an unterminated ` ``` `); the key-principles table's header row was kept
  in English (`Field Name` / `Type` / `Description`) rather than translated, sidestepping a real
  risk noted for future tables — `<th>` uses `whitespace-nowrap` (`markdown.tsx`), so a long
  translated header could widen a table, but tables already render inside their own
  `overflow-x-auto` wrapper (existing CLAUDE.md convention), so this is a non-issue as authored and
  only a watch-item for future translations with translated headers. No stale-translation banner
  was built — not needed for this slice (fresh translation, not stale) and the spec said to add one
  only if the UI needs it to avoid misleading a learner.
- **Tests:** `test_learner_language.py` (10 tests now — added
  `test_correct_option_index_grades_by_position_not_localized_text`, which reproduces BOTH the
  prose-option and code-option cases from the real lesson's actual MCQs). Full regression across
  `test_exercises_p1.py` / `test_exercise_planner.py` / `test_exercise_coercion.py` /
  `test_exercise_revision_model.py` / `test_content_projection.py` / `test_lucy_agui_stream.py` /
  `test_progress_integration.py` / `test_lesson_attempts_read_path.py`: **56 passed, 1 skipped**
  (integration marker, expected).
- **Hygiene fix found + applied while doing this:** the `source_version` column (added to the two
  translation tables AFTER their migration first ran in dev) is exactly the hybrid create_all/
  Alembic race CLAUDE.md warns about — the migration's table-level `has_table()` guard skipped
  re-adding a column to a table that already existed without it. Added a column-level guard (same
  pattern as `users.preferred_language`) so this can't recur; patched the running dev DB directly.
- **Architecture verdict for Phase 3: current Slice 1 design is SUFFICIENT, no redesign needed.**
  The one real gap Phase 2 was meant to find (MCQ grading identity) is now closed at the delivery
  layer (frontend grading + a computed, language-independent server field) — it did not require
  touching `answer`, `slot_key`, translation-table shape, or the staleness mechanism. Phase 3 (admin
  generate → review → publish workflow) can build directly on `LessonSectionTranslation` /
  `ExerciseTranslation` / `source_version` as they stand.
- **Explicitly NOT done yet (next steps for whoever picks this up):**
  - Only ONE lesson has real Hindi content (this one) — deliberately, per the Phase 2 stop
    condition. No bulk translation.
  - No admin UI to author/review/publish a translation row yet — this session seeded the one
    lesson directly via a script against the dev DB, not through any admin surface.
  - No offline/validated translation-GENERATION pipeline yet (Phase 3) — this session's Hindi text
    was hand-written for quality, not produced by an automated draft→review→publish flow.
  - Static UI string localization (`en`/`hi` string tables) not started.
  - `GET /content/frameworks/{id}/items` (list) and the syllabus/exercise-attempt-review paths are
    not yet localized — only the single-lesson `GET /content/items/{id}` is.
  - No stale-translation banner in the UI yet (not needed for this slice; build it in Phase 3/4 if
    a genuinely stale translation ever needs to be shown to a learner).

> 🔒 **LOCKED RULE (owner correction, 2026-08-21) — read before ANY further language work,
> especially Phase 4:** "Hindi mode" on Praxis924 is **Hinglish, not formal/pure Hindi
> localization**. Default register: an English sentence skeleton and vocabulary with Hindi
> mixed in for the explanation — e.g. *"Dependency Injection ka simple matlab hai ki class apni
> dependencies khud create nahi karti, balki unhe bahar se receive karti hai."* — NOT a wall of
> Devanagari prose with a few English nouns dropped in. This governs lesson/exercise translation
> (`llm_service.translate_section`/`translate_exercise`) AND Lucy's Hindi delivery
> (`lucy_service._LUCY_HINDI_INSTRUCTION`) — both prompts updated same day to state this
> explicitly, because an unqualified "translate into Hindi" reliably drifted toward formal
> Devanagari (observed on this platform's own first live generation run, then confirmed fixed by
> regenerating with the corrected prompt and diffing the output — see Phase 3 below).
> **Extends to Phase 4 (static UI strings): common product/UI labels — Submit, Try Again,
> Correct, Review, Next, Continue, Practice, Start Learning, View Progress, etc. — stay in
> English in Hindi mode too. Do NOT translate UI labels into Devanagari unless explicitly asked
> for later.** The goal is "understand the concept in Hinglish while keeping the English
> vocabulary used in software jobs," not "translate the application into Hindi."

#### [x] Phase 3 — admin generate → review/edit → publish workflow (2026-08-21)
> **Owner brief honored exactly: AI-generated Hindi is NEVER auto-published.** `generate` always
> writes/updates `status="draft"` rows only; `publish` is the sole call that makes them
> learner-visible, and only for rows whose `source_version` matches the lesson's CURRENT version —
> a stale draft is blocked, reported by id, and left untouched until regenerated. Admin can edit a
> draft's text/options before publishing (editing always reverts the row to `draft`, so an edit is
> never silently re-live). Built directly on Slice 1 / Phase 2's tables (`LessonSectionTranslation`,
> `ExerciseTranslation`, `source_version`) — **no schema change needed**, confirming the Phase 2
> architecture verdict.
- **Backend:** `translation_service.py` (`generate_translation_draft`, `get_translation_review`,
  `update_section_translation`, `update_exercise_translation`, `publish_translation`) + two new
  `llm_service.py` methods (`translate_section`, `translate_exercise` — return `None` on any
  provider failure, NEVER a placeholder, so a failed call can't accidentally get treated as a real
  draft) + 5 new admin routes under `/admin/content/{id}/translations/{language}/...`, mirroring
  the EXISTING "AI proposes / admin previews / admin accepts" pattern already used for section
  revise (`ReviseRequest` / `SectionRevisionPreviewOut`) rather than inventing a new one.
  - **Regenerating a language that's already PUBLISHED takes it OFFLINE** (falls back to English
    for learners) the instant the new draft is written, rather than overwriting a still-published
    row's text in place — same "AI can never overwrite published work" rule this project already
    applies to research citations. Verified live: publish → learner sees Hindi → English version
    bumps → regenerate → learner immediately back to English (draft, not yet republished) →
    publish → learner back on Hindi.
  - **A malformed AI reply is discarded, never persisted:** if a translated exercise's `options`
    doesn't have EXACTLY the same length as the English row, that exercise is reported in
    `generate`'s `failed` list and the existing row (if any) is left untouched — option
    count/order is the exercise's grading identity (`correct_option_index`), so a corrupted count
    is treated the same as "translation failed," not "translation succeeded with an edit."
  - **A total-failure `generate` (provider down) returns 503 and writes NOTHING** — no
    `db.rollback()` is called in that branch (nothing was ever `db.add()`-ed to roll back;
    calling it anyway was found, during testing, to needlessly expire the whole session — removed).
- **Frontend:** `TranslationPanel.tsx`, a new standalone panel in the admin lesson page (added
  after Advanced/Details, before Citations — this page has no tab system, so it follows the
  existing stacked-panel convention of `GroundingPanel`/`CitationsPanel`, not a new tab). Generate
  draft / per-section+exercise status+stale badges / inline edit-and-save (reverts to draft) /
  Publish, with blocked-count surfaced in the result message.
- **Verified against the REAL running Docker stack with a REAL LLM provider** (not mocked) —
  translated `"Why Migrations Matter"` (a lesson not touched in Phase 2, python /
  building-rest-apis-with-fastapi's sibling path): `generate` → 4 sections + 10 exercises drafted.
  - **🔴 Real content-quality finding, exactly what the review step exists to catch:** the LLM
    wrapped one entire section in a stray outer ` ```markdown...``` ` fence that doesn't exist in
    the English original (Devanagari body text, not code, ending up fenced). Caught at the review
    step, fixed via the admin edit endpoint (`PATCH .../translations/sections/{id}`) before ever
    publishing — a direct, real demonstration of why "generate → review → publish" and not
    "generate → publish" is the right rule, on the very first real generation run.
  - `publish` → learner endpoint served the corrected Hindi with `translation_stale: false`,
    `answer` unchanged, `correct_option_index` correctly computed.
  - Lesson version bumped → learner endpoint immediately read `translation_stale: true` (still
    served, not pulled) → `publish` reported the stale rows in `blocked_sections`/
    `blocked_exercises` and published nothing → `generate` again (fresh) → learner fell back to
    English (draft, not yet published) → `publish` → `translation_stale: false` again. Full cycle
    verified end-to-end on live infra.
- **Tests:** `test_translation_workflow.py` (8 tests — never-auto-publish, 503-writes-nothing,
  admin-edit-reverts-to-draft, option-count-mismatch-rejected, malformed-AI-reply-discarded,
  publish-matches-answer-identity, stale-draft-blocked-then-unblocked-by-regenerate,
  regenerate-takes-published-offline-until-republished). **Full backend regression: 1479 passed, 2
  skipped, 1 deselected** — zero regressions from this change across the entire suite.
- **Explicitly NOT done yet:**
  - No bulk translation — still ONE lesson from Phase 2 plus ONE lesson from this Phase 3 run
    have real Hindi content.
  - No batch/multi-lesson generate — the endpoints are per-lesson; a "generate for every published
    lesson in a path" bulk action is future work, deliberately not built yet.
  - Static UI string localization, syllabus/list-endpoint localization, and the stale-translation
    UI banner remain not started (per the owner's explicit "don't start these yet" instruction).
  - **Backlog item (does not block anything):** browser/E2E UI verification once
    `chromium-cli`/browser automation is available in this environment — this session verified via
    the real Docker stack + exact HTTP/grading/admin-workflow contract instead.
- **Hinglish-register lock applied retroactively, same session:** after the owner's correction
  above, both lessons' Hindi drafts were REGENERATED with the corrected prompt and re-published —
  `"Why Migrations Matter"` (this lesson) came back with NO stray fence and a genuinely Hinglish
  register (`"Base.metadata.create_all() existing tables ko modify nahi kar sakta..."`) instead of
  the earlier heavier-Devanagari style; verified by diffing the regenerated output against the
  pre-lock version. `"Request Bodies with Pydantic"` (Phase 2's hand-written lesson) was already
  written in Roman-script Hinglish and needed no rework.
- **Last reconciled:** 2026-08-21

#### [x] Phase 4 — static UI localization infra, deliberately kept small (2026-08-21)
> **Owner brief: keep this boring.** "Static UI localization infrastructure → but Hindi mode
> mostly keeps familiar English UI labels. Don't waste time translating every button." Built the
> lookup infra + ONE real vertical slice (same discipline as every prior phase — prove it on one
> real thing before scaling), then stopped, per the explicit "ship learner-visible value quickly,
> not more architecture" instruction.
- **Infra:** `frontend/src/shared/lib/i18n.ts` — a plain `{key: {en, hi?}}` dictionary + `t()`/`useT()`/
  `useLanguage()` (reads `preferred_language` straight off the existing auth store, no separate
  "UI language" state to drift out of sync with it). Deliberately NOT a full i18n library — this
  repo has none yet and doesn't need one for a small, curated string set (per CLAUDE.md, "do NOT
  duplicate UI components just because they have two languages" — this is a string lookup, not a
  second component tree). Missing `hi` copy silently falls back to English; an unknown key
  renders itself (visible dev-time signal, never a blank).
  - `PRODUCT_CHROME_STAYS_ENGLISH` is an explicit, documented list (Submit, Next, Continue,
    Review, Practice, Try Again, Start Learning, View Progress, Correct, Dashboard) of labels
    that are NOT looked up through `t()` at all — components keep rendering literal English text
    exactly as before this feature existed. Listed so "not translated" reads as a reviewed
    decision, not a gap someone forgot.
- **The one slice:** the Progress page's motivational line (`app/(dashboard)/progress/page.tsx`)
  — chosen because it's genuinely prose (not a label), self-contained, and NOT governed by the
  dashboard's Journey Authority ADRs (the dashboard itself was deliberately avoided for this —
  too heavily ADR-governed for a "keep it boring" slice). 4 variants translated to natural
  Hinglish (e.g. `"Every lesson is a step forward. Keep going!"` → `"Har lesson ek step forward
  hai. Aise hi lage raho!"`), everything else on that page (labels, stat names, "Progress" itself)
  untouched.
- **Verified:** `next build` type-checked clean (this repo's `typescript.ignoreBuildErrors` gate
  is OFF, so a red `tsc` would have failed the build); rebuilt + redeployed the real frontend
  container and grepped the served `.next` bundle for the Hinglish string to confirm it actually
  shipped (the CLAUDE.md "a started, healthy container is not proof the code shipped" rule).
- **Explicitly NOT done (intentionally, per the owner's "keep it boring" + "ship value, don't
  keep refining architecture" instructions):**
  - No sweep of the rest of the app — this was one page, one motivational line, as a deliberate
    stopping point, not a partial rollout that got cut short.
  - The heavily-ADR-governed dashboard (Journey Authority / Lucy Mentor Home copy) was
    deliberately NOT touched in this pass — any future Hinglish pass there needs to go through
    that surface's own review process, not be folded into a "boring infra" phase.
  - No admin UI to manage `STRINGS` entries — it's a plain source file, edited like any other
    code, which is appropriate at this size.
- **Priority now, per the owner: bulk Hindi/Hinglish LESSON content is the major task from here**
  — not further static-UI sweep, not further architecture. The Phase 3 admin workflow
  (generate → review → publish) is what scales that; static UI stays a minor, occasional
  follow-up touched only where a specific page's copy genuinely calls for it.
- **Last reconciled:** 2026-08-21

#### [x] Phase 5A — complete Python curriculum in Hinglish (2026-08-22)
> **Python declared complete.** 111/111 published Python lessons processed via the Phase 3
> `generate → draft → review → publish` workflow — never bulk-published without the automated
> integrity gate, and every flagged/failed item was individually investigated (not blanket-retried)
> before deciding publish vs. leave-as-English-fallback. Other technology curricula (JavaScript,
> React, etc.) are explicitly NOT started — Python-only per the owner's scoped instruction.
- **Coverage:** 110/111 lessons fully published (all sections + all exercises); 1 lesson
  (`RAG Evaluation basics`) has zero sections/exercises at all — a **pre-existing platform gap**
  (`generation_status: pending` despite `status: published`), not a translation defect, flagged
  and deliberately left unfixed (out of this feature's scope); 1 lesson (`Context Managers for
  Safe File Handling`) has 9/10 exercises published — the 10th's English options are literal
  Python code containing nested single-quotes, which reliably breaks the LLM's JSON output
  (confirmed non-stochastic via 3 direct manual retries, not a transient failure). Falls back to
  English for that one exercise, verified safe (`correct_option_index` still computes correctly)
  — no bulk-publish-anyway override was used.
- **🔴 Two real bugs found and fixed during the bulk rollout, both with regression tests:**
  - **Connection-pool leak** in the bulk driver's own `admin_token()` helper (opened a
    `SessionLocal()` per lesson, never closed) — crashed the batch at lesson 18 with
    `QueuePool limit ... reached`. Fixed with `with SessionLocal() as db`.
  - **🔴 Check-then-insert race in `translation_service.generate_translation_draft`**
    (`app/services/translation_service.py`): two overlapping `generate` calls for the SAME
    lesson (root cause: a `TaskStop`'d background job's *host-side* wrapper died but its
    *container-side* `python3` process kept running and inserting rows late — `docker exec`
    does not propagate the kill into the container; confirmed via `ps aux` showing two live
    `bulk_translate_python.py` processes) could both decide "no row exists yet" and collide on
    INSERT, raising an unhandled 500 (`UniqueViolation` on `uq_section_translation_lang` /
    `uq_exercise_translation_lang`). Fixed with `_upsert_section_translation` /
    `_upsert_exercise_translation`: a `SAVEPOINT`-wrapped insert attempt that catches
    `IntegrityError` and converts a lost race into the UPDATE it should have been, instead of
    failing the request. Regression test:
    `test_upsert_section_translation_survives_a_lost_race` (forces the exact stale-read →
    INSERT-conflict path via a monkeypatched query). **Operational lesson: `TaskStop` on a
    `docker compose exec` background task does NOT kill the process inside the container —
    verify with `docker compose exec backend ps aux` and `kill -9` the PID directly if a task
    needs to actually stop.**
  - Also hardened (same rollout): the Phase 2/3 LLM prompts now explicitly forbid echoing the
    `Lesson:/Topic:/Section:` context lines as literal output headers (found twice, both fixed
    in-place before this batch — see Phase 3 above), plus a defensive
    `_strip_echoed_context_header` post-processor and one JSON-parse retry in
    `translate_exercise` as a second line of defense.
- **Content quality: 0 defects** across the full published set — 440 sections + 1089 exercises
  scanned for echoed headers, stray/unbalanced fences, empty content, and malformed options.
- **Learner-side verification: PASS** on a 10-lesson sample spanning every major Python framework
  (mypy, FastAPI basics/REST/auth/testing, OOP, relationships, modules, and the one known
  mixed-language lesson) — EN/HI resolve correctly, `answer` identity preserved,
  `correct_option_index` computed, grading correct in Hindi, EN↔HI switching preserves
  progress/attempts exactly, `translation_stale` reads `false` throughout (no stale published
  rows found: 0/0 across the whole curriculum).
- **Full backend regression: 1490 passed, 2 skipped, 1 deselected, 1 failed.** The 1 failure
  (`test_diagnostic_evidence_contract.py::test_answer_is_refused_once_the_skill_is_no_longer_unknown`)
  is in `diagnostic_service.py` — an **untracked file this session never touched** (confirmed via
  `git status`), belonging to separate, uncommitted work elsewhere in this shared checkout (see
  [[shared-checkout-test-contamination]] memory). Flagged, not fixed — out of scope.
- **Explicitly NOT done:** JavaScript/React/other technology curricula (Python-only per scope);
  bulk generation tooling was not made a permanent admin feature (the driver script is a one-off
  utility, not wired into the admin UI — Phase 3's per-lesson panel remains the supported
  interactive path; a "bulk generate a whole path" button is future work if ever needed).
- **Last reconciled:** 2026-08-22

#### [x] Phase 5B — JavaScript Fundamentals curriculum in Hinglish (2026-08-22)
> **Owner ruling: Python is the reference implementation, frozen — reuse the exact pipeline,
> no new architecture.** Confirmed true: zero code changes were needed to translate this
> curriculum. Same `generate → draft → review → publish` workflow, same automated integrity
> gate, same batch discipline (6 + 6, not all 12 at once).
- **Scope:** the `JavaScript Fundamentals` domain specifically (`javascript-basics` +
  `working-with-data`, 12 lessons) — NOT the `React` domain, which also sits under the
  `javascript` Technology but is a separate scope the owner did not select for this pass.
- **Batch 1 (6 lessons, javascript-basics):** 5/6 clean; 1 (`Control Flow`) flagged by the
  automated integrity gate for the same known stray-outer-fence pattern from the Python rollout
  (recurs at a low but nonzero rate even with the hardened prompt) — fixed via the same
  strip-and-republish approach, then published. Rescanned: 24/24 published sections clean.
- **Batch 2 (6 lessons, working-with-data):** 6/6 clean, 0 flagged.
- **Coverage: 12/12 lessons fully published**, 0 incomplete, 0 stale, **0 content-quality
  defects** across 48 published sections.
- **Learner-side verification: PASS on all 12/12 lessons** (not just a sample, since the whole
  curriculum is only 12 lessons) — EN/HI resolve correctly, `answer` identity preserved,
  `correct_option_index` computed, grading correct in Hindi, EN↔HI switching preserves
  progress/attempts exactly.
- **Regression:** `test_translation_workflow.py` + `test_learner_language.py` — 19 passed.
- **No new bugs found** in the pipeline itself this round — the only issue was the pre-known
  stray-fence content defect, caught by the existing gate exactly as designed.
- **Explicitly NOT done:** React (separate domain, not in scope), any other JavaScript-adjacent
  curriculum.
- **Last reconciled:** 2026-08-22

#### [x] Phase 5C — React curriculum in Hinglish (2026-08-24)
> Same frozen pipeline, zero code changes needed. **18/18 lessons** across 3 frameworks
> (`components-and-rendering`, `effects-and-data-fetching`, `state-forms-and-lifting-state`),
> run as 3 batches of 6 with verification between each.
- **Coverage: 18/18 published**, 0 incomplete, 0 stale, 0 leftover drafts, **0 content-quality
  defects** across 72 published sections.
- **Learner-side verification: PASS on all 18/18** — EN/HI resolve, `answer` identity preserved,
  `correct_option_index` computed, grading correct in Hindi, EN↔HI preserves progress/attempts.
- **Regression:** 28 passed (`test_translation_workflow` + `test_learner_language` +
  `test_content_projection` + `test_exercises_p1`).
- **2 lessons flagged by the integrity gate**, both the SAME pre-existing English defect
  (backlog 0f), not translation faults — see below.
- **🔍 NEW CHECK ADDED THIS ROUND — code-block integrity.** React's JSX/TSX is denser than
  Python's, so before trusting the batch a check was added comparing every fenced code block
  EN-vs-HI and run **retroactively across all 512+ published translations** (Python + JS +
  React):
  - **0 executable-code changes anywhere.** No identifier, JSX, keyword, or user-facing string
    literal was ever altered (`'Clicked!'` etc. correctly stay English).
  - **~63 comment-only differences** — inline comments translated
    (`// Update state` → `// State update karo`). Judged **acceptable and arguably desirable**
    for a Hinglish learner; the check now distinguishes translated-comment from changed-code
    rather than flagging both.
  - ⚠️ **Measurement lesson worth keeping:** the check's first version compared HI against the
    RAW English. For the 3 lessons carrying the pre-existing ` ```markdown ` wrapper (backlog
    0f) that inflates English's fence count by one pair and produces a **false** "dropped code
    block" alarm — which was reported before being caught. Always unwrap the English the same
    way before comparing. Re-checked correctly: those lessons' code blocks are **byte-identical**.
- **Explicitly NOT done:** the 3 pre-existing English wrapper defects (backlog **0f**) were
  found by this work but deliberately NOT fixed from inside it — the language feature must not
  mutate canonical English content, and fixing them will make those Hindi translations stale
  (needing regeneration) which is a decision for whoever owns that item.
- **Last reconciled:** 2026-08-24

#### [x] Phase 5D — .NET / ASP.NET Core curriculum in Hinglish (2026-08-25)
> Smallest curriculum so far — **6 lessons**, one batch, same frozen pipeline, zero code changes.
- **Coverage: 6/6 published**, 0 incomplete, 0 stale, 0 leftover drafts, **0 content-quality
  defects** across 24 sections. **Learner verification: PASS on 6/6.** Regression: 28 passed.
- **1 lesson flagged — the known backlog-0f English wrapper** (`Attribute Routing`, section
  `a49de23a`, the exact row already listed in 0f). Handled per the owner's ruling: the wrapper
  was stripped from the **Hindi copy only**, canonical English left untouched (so nothing went
  stale and 0f remains intact as its own task). All 7 C# blocks verified byte-identical first.
- **Code-integrity checker refined (finding, not a defect).** One .NET block flagged as "code
  changed" turned out to be **indentation-only**: the English source has two lines at column 0
  while the rest are indented, and the translation normalised them. Verified line-by-line —
  every line identical after `.strip()`, whitespace-normalised forms equal. C# is
  whitespace-insensitive, so this is harmless (arguably an improvement). **The checker's
  "verbatim code" rule must therefore distinguish three tiers, not two:** byte-identical /
  whitespace-or-comment-only (acceptable) / token-level change (real defect). Only the third
  is a defect. Same class of over-strict alarm as the wrapped-English fence miscount recorded
  in Phase 5C — measurement bugs in the checker have now produced 2 of the 3 "code integrity"
  alarms seen across this whole rollout.
- **Running total: 146 lessons Hinglish-ready** across 147 published lessons in the target
  curricula. ⚠️ **Corrected 2026-08-25** — earlier notes (and the "147" figure repeated in
  chat) counted `RAG Evaluation basics`, which has **zero sections/exercises** and therefore
  nothing to translate. Accurate split: Python 110 translated of 111 published (1 empty),
  JS Fundamentals 12, React 18, .NET 6 → **146 translated, 0 translatable-but-missing, 1
  untranslatable-by-content-gap.**
- **Last reconciled:** 2026-08-25

#### [x] Language toggle UX — instant switching + animation (2026-08-25)
> Owner report: *"toggle par click karo to content turant change nahi hota, page refresh karna
> padta hai"* — plus a request for smoother visuals.
- **🔴 Root cause (real bug, not polish):** the toggle correctly PATCHed `preferred_language`
  and updated the auth store, but **every already-fetched page kept its old text** because
  their fetch effects didn't depend on language. `learn/lessons/[lessonId]` depended on
  `[lessonId, previewRevisionId]` and `practice/[lessonId]` on `[lessonId]` — so the content
  only changed on a manual refresh, which read as "the toggle does nothing".
- **Fix:** `useLanguage()` is now a fetch dependency on both pages. `chat/page.tsx` was
  deliberately NOT changed — it only reads the lesson *title*, which is never translated, so a
  language dep there would be a pointless refetch.
- **Smoothness (two parts, both deliberate):**
  1. **Optimistic toggle** — the pill slides on click, before the PATCH resolves; rolls back
     visibly (red border, 2s) on failure. Making a learner watch a spinner to change wording
     implies something risky is happening.
  2. **No skeleton flash** — a language switch re-fetches the SAME lesson, so tearing the page
     down to a loading skeleton is wrong. The viewer now fades the current content
     (`opacity-40`) and leaves it on screen until the new copy lands.
- **Extracted** the inline toggle from `(dashboard)/layout.tsx` into
  `domains/identity/components/language-toggle.tsx` (sliding-pill indicator via `translateX`,
  `motion-reduce:transition-none`, `aria-pressed`, equal-width grid so the pill aligns).
- **Verified:** `next build` type-checked clean; both images rebuilt and the new strings
  (`Learning language`, `translateX`) confirmed present in the served `.next` bundle.
  ⚠️ **NOT browser-verified** — no browser automation in this environment; the dependency-array
  fix and animation are verified by build + code review, not by driving the UI.

<<<<<<< HEAD
=======
#### ✅ ADMIN ANALYTICS OVERHAUL — COMPLETE 2026-08-16 (final step: Dashboard Layout Redesign, P1.2)
> **Frozen here, deliberately** (owner ruling, 2026-08-16): the foundation below is
> production-ready end to end (events → canonical metrics → KPI → trend chart → drill-down →
> learner/activity detail). Further analytics work is **not** scheduled as more polishing — the
> next round, if any, is **P2** (cohorts/retention/an actual at-risk-learner metric), and it opens
> only in response to a concrete gap surfaced by real admin usage, not preemptively.
- **This closes the entire Admin Analytics overhaul** that began with the owner's original
  complaint about `/admin/analytics`: KPIs were dead-end numbers, the "active learner" definition
  was wrong (exercise-attempts-only, missed completions/challenges, never excluded bare logins),
  and the trend charts were a hand-rolled SVG. P0 (Tiers 1–3) fixed correctness and drill-downs;
  P1.1 fixed the charts; **this change (P1.2) fixes the page's presentation** — purely
  organizational, per the owner's own explicit constraint for this round: **"Do not change
  analytics semantics, event definitions, metric calculations, or existing drill-down endpoints."**
  Zero new backend code this round — verified via `git status` before starting.
- **Solution (`openspec/changes/admin-analytics-dashboard-redesign/`):** restructured
  `/admin/analytics` from a flat stack of unrelated cards into five sections in the order an admin
  actually reasons through the platform: **Platform Overview** (the four headline KPIs, all still
  clickable) → **Learner Activity** (daily active learners + the one range selector that governs
  every trend chart below it, from a single shared `/trends` fetch — never one selector/fetch per
  section) → **Learning Outcomes** (completions + attempts charts, side by side) → **User Growth**
  (signups) → **Recent Activity** (four preview cards — recent completions, recent attempts,
  latest signups, most-completed lessons — each a 5-row preview with a "View all" link to the full
  page P0 tier 3 already built). The old "Content" KPI row (Technologies/Lessons/Published) is
  demoted to a smaller, quieter secondary strip — kept, not deleted, just no longer competing for
  attention with the four questions the redesign centers on.
  - A new shared `PreviewCard` component (icon, title, "View all" link, empty state) is used four
    ways rather than four near-identical bespoke cards.
  - The two new preview fetches (`recentCompletions`/`recentAttempts` at `limit: 5`) call the
    EXACT SAME endpoints P0 tier 3 built, just requesting fewer rows — no schema or service change.
  - **Explicitly cut, not stubbed:** an early sketch of this redesign included a "learners needing
    attention" / at-risk tile. No such metric exists in `analytics_metrics_service.py` — building
    one under cover of "just wiring the redesign" would have violated this round's own "no new
    metrics" constraint, so it was cut outright rather than half-built. The fourth Recent Activity
    slot uses the already-existing "most-completed lessons" data instead. An at-risk cohort
    surface remains a named P2 candidate, same as when it was first scoped out of P0 tier 3.
- **Evidence:** `tsc --noEmit` clean, `next lint` clean on the new/changed files. Frontend Docker
  image rebuilt and confirmed healthy; grepped the running container to confirm the new section
  headers ("Platform Overview", "Learning Outcomes", "Recent Activity") are actually present in
  the served bundle. 375px-width layout reasoned through — every grid reuses this codebase's
  already-proven responsive pattern (`grid-cols-2 lg:grid-cols-4` / `lg:grid-cols-2`), and a
  defensive `flex-wrap` was added to the one new header+control row per this repo's dense-toolbar
  convention. No backend tests needed (no backend code changed) and no Docker backend rebuild
  needed either — confirmed via diff review before starting.
- **Full Admin Analytics overhaul roadmap, now complete through P1:**

  | Phase | Status |
  |---|---|
  | P0.1 Canonical analytics events | ✅ |
  | P0.2 Active learner drill-down | ✅ |
  | P0.3 Learning KPI drill-downs | ✅ |
  | P1.1 Real charting (Recharts) | ✅ |
  | P1.2 Dashboard layout redesign | ✅ |
  | P2 Advanced analytics/cohorts/retention (incl. an at-risk/inactive-learner metric) | Later, not yet scoped |

#### ✅ CLOSED 2026-08-16 — Real Charting with Recharts (P1.1 of the Admin Analytics overhaul)
- **P0 (Tiers 1–3) closed** the data-correctness and drill-down chain. The owner's original
  complaint was about RENDERING, not data: the trend charts were a hand-rolled SVG
  (`area-chart.tsx`) that "looks like someone placed a graph image" — no real axes, no time-range
  control. This change (P1.1) fixes exactly that, and explicitly does not touch what a chart
  plots — only how it's drawn and over what window, per the owner's own instruction ("Do not
  rewrite analytics calculations during P1").
- **Solution (`openspec/changes/admin-analytics-recharts/`):**
  - Added `recharts@3.10.1` (pinned exact; confirmed React 19 peer support before installing).
  - New `TrendChart` component (real `XAxis`/`YAxis`, a custom dark-themed hover tooltip with
    exact date+value, responsive sizing, a real empty state) — carries forward the existing,
    MEASURED house rule (single hue per chart, no legend — this product's brand hue pairs fail a
    ΔE contrast check) rather than re-deciding chart styling from scratch. New `RangeSelector`
    (7d/30d/90d), backed by a new `GET /admin/analytics/trends?days=7|30|90` endpoint kept
    separate from `/overview` so flipping the range doesn't re-run the whole dashboard's headline
    computation.
  - Two of the four trend series are genuinely new AGGREGATIONS, not new definitions:
    `active_learners_by_day`/`completions_by_day` reuse the exact same signal tables/filters as
    the existing `active_learner_ids`/`total_completions`, just grouped by calendar day instead of
    a single window. The other two (`attempts_by_day`/`signups_by_day`) were MOVED, not rewritten,
    out of `/overview`'s previously-inline queries into the same canonical service, parameterized
    by `days` — `/overview` now calls the same functions, so there is exactly one computation
    either series has, not two.
  - The dashboard's four charts are now: daily active learners, lesson completions, exercise
    attempts, signups. "Logins per day" — the one chart NOT on this list — stays computed and
    returned by `/overview` unchanged, but is no longer a headline chart: promoting it back would
    undo the exact noise-vs-signal distinction `canonical-analytics-events` already drew (a bare
    login is explicitly not learning activity).
- **Two real bugs found and fixed by this round's own tests** (not test-authoring mistakes):
  (1) `Literal[7, 30, 90]` as a FastAPI query-param type does not coerce the raw query STRING
  before checking Literal membership here — every valid window 422'd; replaced with `int` + an
  explicit membership check. (2) The dense-day-series fill (`_dense_day_series`, and the
  pre-existing `_daily_counts` it was moved from) keyed its fill dict by whatever
  `func.date(...)` returns — a real `date` object on Postgres (psycopg2 converts DATE results) but
  a plain STRING on SQLite — so every count silently came back 0 under the SQLite test suite;
  fixed by normalizing both sides to an ISO date string. Confirmed fixed against real Postgres
  data too (non-zero signup counts observed live), not just under tests.
- **This session again ran concurrently with another active session in this checkout.** Before
  running my own tests, a stale, unlocked `test.db` from an earlier interrupted run was removed;
  moments later a live full-suite `pytest -q` process appeared with a near-identical timestamp —
  most likely that session's run starting fresh immediately after, not a collision, but this
  could not be verified with certainty from this side. Backend test runs were deferred (checked
  via `tasklist` repeatedly) until that process cleared on its own (~10 minutes), per the
  documented shared-checkout constraint.
- **Evidence:** 26/26 new tests passing (`test_analytics_trends.py`), plus 32/32 across the
  adjacent active-learners/kpi-drilldowns/analytics-events suites confirming zero regression from
  the refactor. `tsc --noEmit` clean (one pre-existing, unrelated error from the other concurrent
  session's in-progress work). Both Docker images rebuilt (frontend `--no-cache`, since
  `recharts` is a new dependency); both healthy; grepped the running containers to confirm the new
  backend/frontend code actually shipped; live-smoke-tested `/trends` for all three windows
  against real Postgres data (real counts, not just zeros) and confirmed a live 422 on an invalid
  window.
- **Out of scope, by design (per the owner's own phasing):** the dashboard layout/section
  redesign (P1.2 — "Platform overview / Learner activity / Learning outcomes / User growth /
  Quick insights" sections — a separate change, next); cohorts/retention/forecasting (P2).

#### ✅ CLOSED 2026-08-16 — Learning KPI Drill-Downs (P0 tier 3 of the Admin Analytics overhaul)
- **P0 tier 2 closed** proved the KPI → list → learner workflow for "Active learners". A full
  audit before starting tier 3 found most of a "complete learner activity" ask was already built
  (per-learner activity timeline, recent completions, attempts via `AttemptCard`,
  `current_lesson`) — so this tier was scoped narrowly to the 3 genuinely missing gaps:
  `current_lesson` naming the domain/framework ("path"), not just technology; a platform-wide
  "recent completions" list (Completions KPI was a dead-end count); a platform-wide "recent
  attempts" list (Exercise accuracy KPI was a dead-end percentage). "New learners" and
  at-risk/inactive drill-downs stayed explicitly out of scope (already served by the linked
  "Latest signups" list / not exposed as metrics at all), as does Recharts/dashboard redesign (P1).
- **Solution (`openspec/changes/admin-learning-kpi-drilldowns/`):**
  - `current_lesson_for_users` (the SAME shared helper backing tier 2's list and the per-learner
    `LearnerReport`) now also selects `Domain.name`/`Framework.name` off the join it already has —
    no new query, and both existing callers gained the richer shape for free. The learner detail
    page's "Currently learning" section and the active-learners list's "Current learning" column
    both now render the full path (`Technology › Domain › Framework — Title`), never just the
    technology.
  - Two new platform-wide, individual-EVENT (not grouped-count) functions in
    `analytics_metrics_service.py`, reusing the canonical services rather than ad-hoc queries per
    the owner's standing instruction: `recent_completions` (join `LessonProgress` → `User` →
    `ContentItem`, newest first, paginated) and `recent_attempts` (same join shape as the existing
    per-learner `user_attempts`, `outerjoin` on `ContentItem` so ADR 0010's nullable
    `lesson_id`/`exercise_id` orphans still appear, reusing `resolve_attempt_content` for the exact
    question snapshot). New `GET /admin/analytics/recent-completions` and
    `GET /admin/analytics/recent-attempts` (admin-gated, paginated).
  - New pages `admin/analytics/recent-completions/page.tsx` and
    `admin/analytics/recent-attempts/page.tsx` (the latter reusing the existing `AttemptCard`,
    extended with optional `learnerName`/`learnerHref` props — rendered as a link with its own
    `stopPropagation` so clicking the learner's name navigates instead of hijacking the card's
    expand/collapse click target; omitted on every pre-existing per-learner usage, so those stay
    pixel-identical). The "Completions" and "Exercise accuracy" StatTiles on `/admin/analytics` now
    link to these two new pages, reusing tier 2's `href`-enabled `StatTile` — zero new component
    work there.
- **This session ran concurrently with another active session in the same checkout** (the
  documented, ongoing constraint below). Checked for live `pytest`/`python` processes before every
  test run throughout (none found at any check this round); Docker/Postgres-based verification
  proceeded regardless since it doesn't share the SQLite test.db risk.
- **Evidence:** 20 new/updated backend tests, all green (`test_learning_kpi_drilldowns.py`'s 16 —
  individual events across learners, exclusion of uncompleted, pagination, empty state, orphaned
  attempt inclusion via outer join, admin-gating — plus `test_active_learners_list.py`'s updated
  domain/framework assertions). `python -m py_compile` clean on every new/edited backend file.
  `npx tsc --noEmit` clean (one pre-existing, unrelated error in
  `admin/content/[contentId]/page.tsx` from the other concurrent session's in-progress work,
  confirmed via `git status` and left untouched). Both Docker images rebuilt and healthy; grepped
  the running backend container for the new route/service code and the served frontend bundle for
  both new page chunks to prove the rebuild actually shipped (not just "container healthy"); both
  new endpoints confirmed live and correctly returning 401 unauthenticated (full authenticated
  data smoke-test skipped — no read access to the admin credentials file this session — but the
  underlying functions are exercised end-to-end by the 20 passing tests above).
- **Out of scope, by design:** the already-working per-learner activity timeline/recent
  completions/attempts sections (audited first, confirmed already complete, untouched); a "New
  learners" drill-down (already served by the existing linked "Latest signups" list); at-risk/
  inactive cohort drill-downs (not currently exposed as metrics at all — would need new metric
  definitions, a P0.4/P1 candidate if wanted); Recharts and the full dashboard redesign (P1, next
  up per the owner's roadmap).

#### ✅ CLOSED 2026-08-16 — Active Learners Drill-Down (P0 tier 2 of the Admin Analytics overhaul)
- **P0 tier 1 (`canonical-analytics-events`) closed 2026-08-15** built the canonical "who is
  active" definition and a metrics layer, but every KPI on `/admin/analytics` was still a dead
  end — a number with no way to see the underlying learners. This change proves the first
  KPI → list → learner workflow, per the owner's own priority order.
- **Solution (`openspec/changes/admin-active-learners-drilldown/`):** a batched (never
  one-query-per-learner, mirroring `progress_repository.leaderboard_summaries`'s proven shape)
  active-learners list — completion %, accuracy %, last learning activity, and current lesson
  (technology + title) per learner — reusing tier 1's `active_learner_ids` for "who counts"
  (never re-derived). New `GET /admin/analytics/active-learners` endpoint. New
  `current_lesson_for_users` shared helper, used by BOTH this list AND an extension to the
  existing per-learner `LearnerReport` (`learner-report-card-v2`) — so the list and the learner
  detail page can never disagree about "what are they working on". "Active learners" StatTile on
  `/admin/analytics` now links to the new list; "Total users" links to the existing, already
  fully-featured `/admin/users` page — zero new backend work, proving not every drill-down needs
  one. New "Currently Learning" section on the learner detail page.
- **This session ran concurrently with another active session in the same checkout** (a
  documented, ongoing constraint — see the entry directly below). Verified test.db collisions
  were avoided by checking for live `pytest`/`python` processes before every test run and
  deferring when one was found; Docker/Postgres-based verification (build, migration, live
  endpoint smoke tests) proceeded throughout since it doesn't share the SQLite test.db risk.
- **Evidence:** 17 new backend tests (current-lesson resolution incl. "picks the most recently
  time-tracked of several in-progress lessons", the batched list's exclude/include scenarios,
  endpoint pagination/window/admin-gating, and a dedicated "list and detail page report the exact
  same `current_lesson`" consistency test) — all passing, plus 71/71 across the full set of
  Tier 1 + Tier 2 + Mentor OS guard tests run together (confirming zero collision with the
  separate `learner_events` log). `tsc --noEmit` clean (one pre-existing, unrelated error in
  `admin/content/[contentId]/page.tsx` from the OTHER concurrent session's in-progress work,
  confirmed via `git status` and left untouched). Both Docker images rebuilt; live-smoke-tested
  `GET /admin/analytics/active-learners` and the extended `GET /admin/users/{id}/report` against
  real Postgres data; confirmed the new page and the "Currently learning" section are both present
  in the served frontend bundle, and the route responds 200.
- **Explicitly out of scope** (per the agreed staging): drill-down on any other metric (cohort
  filters, completions list, accuracy-by-technology), Recharts, time-range selectors, and the
  dashboard-wide restructure — separate, later rounds.

#### 🟡 OPEN 2026-08-16 — Shared checkout is unsafe for concurrent agent sessions (process/infra constraint)
- **Trigger:** mid-way through the Python Basics content-density pilot (see §6.6/content-generation
  entries below), a full backend suite run went from 0 failures to 67, then 261, then 231 failures
  across successive attempts, touching completely unrelated modules
  (`test_diagnosis_service.py`, `test_track_scope_consumers.py`, `test_domain_api.py`) that no
  change in this session's diff came near.
- **Root cause: `backend/app/tests/conftest.py` uses ONE shared file-based SQLite DB
  (`sqlite:///./test.db`)** with a session-scoped `create_all`/`drop_all` fixture — not an
  in-memory or per-worker DB. Two concurrent `pytest` invocations against the same checkout
  (this session's, and another session actively working the SAME checkout in parallel — `git
  status` showed edits to `activity.py`, `admin_analytics.py`, `auth.py`, `login_guard.py`,
  `docker-compose.yml` this session never made) race on that one file: one run's `drop_all`
  yanks tables out from under the other's `create_all`, and a hard-killed process can leave
  `test.db` holding stale tables from a run that never reached its own teardown (measured
  directly: `sqlite3.OperationalError: table lesson_time_spent already exists` on a completely
  fresh, isolated single-test invocation, and `test.db` reported "Device or resource busy" while
  a stray orphaned `pytest` process — from an earlier `run_in_background` call — still held it
  open). One final attempt was cut off mid-run (exit code 4, stopped at 83%) rather than reaching
  a clean number, consistent with continued contention, not a code regression.
- **What this does NOT mean:** the rising failure count is NOT evidence that any code changed in
  this session broke anything — 95 tests covering every file this session actually touched
  (`test_exercise_cardinality.py`, `test_exercise_validators.py`,
  `test_summary_structural_duplication.py`, `test_exercise_reference_prompt.py`, plus the
  generation/pilot test files) passed cleanly in isolation, and an earlier full-suite run in this
  same session (before the shared-checkout collision started) was clean at 1245 passed / 0
  failed. A stray/orphaned `pytest` process was killed once it was confirmed as this session's
  own leftover (same repo directory, same command pattern as this session's prior runs) — no
  other session's process or uncommitted file was touched, per the standing "never take down
  another session's running work" rule.
- **Binding rule going forward:** full-suite test results (and any generated-content
  verification that depends on a clean backend) are **unreliable evidence** whenever another
  session has active `pytest` processes or uncommitted changes in the same checkout — check
  `tasklist`/`git status` for both before trusting a red (or suspiciously-red) run. Prefer an
  isolated checkout/worktree/container for any validation that must be trustworthy, per the
  existing "one initiative → one git worktree" binding rule this generalizes. Not yet fixed:
  `conftest.py`'s single shared `test.db` is itself a pre-existing weakness (no per-run/per-worker
  isolation) that makes this collision possible in the first place — flagged, not resolved, since
  changing the test DB strategy is out of scope for the content-density work that surfaced it.
- **Owner ruling, 2026-08-16: STOP.** No further code changes, backend rebuilds, content
  regeneration, or publishing while another session is active in this checkout. Wait for a clean,
  isolated test environment before resuming the P0.5 final pilot (round 4 — narrow `docs.python`
  fix + exercise cardinality contract + root-cause "never invent a reference" prompt fix, all
  implemented and unit-tested, NOT yet re-validated end-to-end against the 3 pilot lessons).
  **Resolved same day** — checkout confirmed clean (`tasklist` + `git status`), full suite green
  (1282, then 1312 after later fixes), pilot resumed and completed; see below.

#### ✅ CLOSED 2026-08-16/17 — Python Basics content-density + exercise-quality pilot: FINAL VERDICT + 7/9 lessons published
- **Continuation of the Getting Started / Variables / Strings 3-lesson pilot** (prompt-level
  density fixes tracked further up this file, under the original 2026-08-14 entry). This entry is
  the pilot's closing verdict after the shared-checkout interruption above and several more rounds
  of measured, targeted fixes (each gated on real evidence, never spec-only):
  - **Round 5**: redesigned `find_reference_defect` from context-gated (`_DOC_REFERENCE_QUESTION_CUE`,
    which missed "...referencing how they relate to docs.python?") to TOKEN-FIRST — a citation-
    flavored token (`docs`, `wiki`, `help`, …) is suspicious regardless of the sentence around it,
    with a first-label allowlist (`os`, `sys`, `datetime`, `self`, …) so real code identifiers are
    never caught. Caught a truncation regression in its own extraction step
    (`www.python` wrongly "grounded" by `www.python.org`) before it shipped — fixed via
    `_MAXIMAL_DOTTED_CHAIN`. Rescanned the existing drafts with the new validator before
    regenerating anything (per owner instruction) — found defects a shipped `find_reference_defect`
    v1 had missed in a lesson previously reported clean.
  - **Round 6**: raised the bounded replacement budget from 1 to 2 rounds, with a NEW structured
    `rejection_context` fed to each replacement attempt (defect category + the specific forbidden
    tokens already rejected for that slot) — deliberately NOT the raw rejected question/answer,
    which would invite a reword of the same defect rather than avoiding the defect class. Result:
    **Getting Started 10/10, Variables 10/10** (both `generated`, zero hallucinated references) —
    **Strings 8/10** (root cause not yet reached).
  - **Round 7 (root-cause fix)**: live trace diagnosis of Strings' 2 stuck slots found the model
    constructing string-creation exercises around URL/filename-SHAPED literal content
    (`my_string = "index.html"`, `website = "Visit www.python"`) — **traced to a real self-inflicted
    prompt bug**: `_no_invented_reference_block()` named `'docs.python'`/`'www.python'` as
    ILLUSTRATIVE EXAMPLES of what not to invent, and the model, needing SOME string literal for a
    Strings lesson, lifted those exact tokens out of its own prompt as convenient-looking filler
    text — not as citations. Fixed by never writing a literal candidate string in the instruction
    (describes the SHAPE to avoid instead) and extending the rule to every string literal the model
    writes, not only citations/questions. **Result, re-verified by trace: zero "ungrounded
    reference" rejections anywhere in Strings' entire regeneration — the targeted defect class is
    fully closed.** Strings still lands at **9/10**, but the one remaining miss (`mcq.std.09`) is a
    DIFFERENT, unrelated defect (see backlog item below), not a reference hallucination.
  - **Full isolated backend suite green after every round**: 1312 passed, 6 skipped, 0 failures
    (6 unrelated `test_analytics_trends.py` failures seen once mid-pilot were the other session's
    own untracked WIP file — confirmed via `git status`, not touched, not this pipeline's concern).
  - **Draft-first held on every single round, verified programmatically each time**: live/published
    content byte-identical before vs after for all 3 lessons, across all 7 rounds. **Nothing has
    been published.**
- **FINAL VERDICT:**

  | Lesson | Content (density/summary/scope) | Exercises | Hallucinated references | Result |
  | --- | --- | --- | ---: | --- |
  | Getting Started with Python | ✅ clean | **10/10** | 0 | **PASS** |
  | Variables and Basic Syntax | ✅ clean | **10/10** | 0 | **PASS** |
  | Strings and Text Manipulation | ✅ clean | 9/10 | **0** | 1 separate defect (below) |

  **The problem this whole pilot exists to fix — content density/repetition AND hallucinated
  exercise references — is closed on all 3 lessons.** Strings' remaining 1-slot shortfall is
  scoped OUT of this pilot (owner ruling, 2026-08-16): further prompt tweaking here would be
  diminishing returns against a now-unrelated defect class.
- **New backlog item — "Exercise option uniqueness / evidence anchoring"** (Strings'
  `mcq.std.09`, unresolved, not blocking rollout): the model repeatedly used `"Hello, World!"` as
  its string-creation example, then produced a second option that is the SAME value in a different
  quote style (`'Hello, World!'` vs `"Hello, World!"`) — caught correctly by
  `validate_exercise_item`'s duplicate-option check, combined with the question failing evidence
  anchoring. Two independent, later improvements: (1) normalize quote-style variants before the
  duplicate-option comparison (`_norm_equivalent` may need to widen), (2) look at why this
  particular slot's question keeps failing anchoring against retrieved evidence. Deliberately NOT
  mixed into the content-density/reference-hallucination pipeline — different defect class, own
  investigation.
- **Owner-approved next step (2026-08-16): proceed to the remaining 6 Python Basics lessons**
  (Numbers and Basic Math, Booleans and Comparison, Lists and Tuples, Dictionaries and Sets, Basic
  Input and Output, Type Conversion and Inspection) — draft-first, same strict cardinality gate
  (10/10 or `failed`, never a silent partial ship), same validators, **no further prompt changes
  unless a NEW defect class is found**. L1/L2's regenerated drafts are the reference-quality
  baseline for what "done" looks like. Still explicitly frozen: optional-section architecture,
  FastAPI, JavaScript, and the rest of the content pool.
- **First attempt at the 6: 2/6 clean (Numbers, Booleans), 4/6 short by 1-5 slots** (Lists 9/10,
  Dicts 9/10, Basic I/O **5/10**, Type Conversion 9/10). Rescanning logs found the SAME
  external-reference hallucination Round 7 fixed for Strings recurring across all 4 — 40+
  instances (`https://docs.python.org/...`, `www.python`, `index.html`, `introduction.html`,
  `lexical_analysis.html`), **every one correctly rejected, zero reached any draft** — proof the
  tendency is curriculum-wide, not Strings-specific, and proof the validator holds regardless.
  Basic I/O also surfaced a SECOND defect class: generic recall questions answerable from the
  lesson title alone ("Which function is used ... **as demonstrated in the lesson**?").
- **Round 8 (generic policy, not another one-off patch):** (1) new unconditional
  `_self_contained_exercise_policy_block()` in `llm_service.py` — an explicit 5-point contract
  (self-contained, lesson-grounded, no external references by default, not a recall-shape
  question, tests understanding not documentation lookup) alongside the existing reference
  instruction, not replacing it. (2) **Real bug fixed in `exercise_validators.py`**:
  `validate_question_anchoring` used to return `[]` immediately whenever `evidence` was empty —
  which silently skipped the recall-shape template check for EVERY seed-grounded lesson (24 of
  25 Learning Paths). Split into two independent halves: the recall-shape check now runs
  regardless of evidence; only the evidence-TOKEN-anchor check (which genuinely cannot run
  without evidence) stays gated. 16 new regression tests across both files. Full isolated suite
  **1344 passed, 6 skipped, 0 failures** before rebuild.
- **Round 8 result, regenerating only the 4 failed lessons: 3/4 reached `generated` at 10/10**
  (Lists and Tuples, Basic Input and Output, Type Conversion and Inspection) — **zero reference
  hallucinations anywhere in the entire 4-lesson batch** (confirmed via full log scan). Only
  **Dictionaries and Sets** still failed, at 9/10 — but its `mcq.std.09` failure reason was
  "not anchored to retrieved evidence" + repeated near-duplicate "create a set containing unique
  items" phrasings, **not** a reference hallucination — the SAME "exercise uniqueness / evidence
  anchoring" backlog category Strings already has, not a new defect class. Draft-first held on
  all 4 (verified programmatically).
- **FINAL PILOT VERDICT — 7 of 9 Python Basics lessons fully clean (10/10, 0 hallucinated
  references, content density/summary/scope all pass); 2 of 9 (Strings, Dictionaries and Sets)
  land at 9/10 on the SAME unrelated backlog defect class, own investigation, not blocking.**
  Owner ruling (2026-08-16): no further generation rounds against these two — a 9/10 draft with
  a safely-failed run beats burning more quota chasing one MCQ, and the existing published
  versions of Strings/Dictionaries are left untouched precisely because draft-first works.
- **✅ PUBLISHED 2026-08-17 (after a final automated re-review of each draft — TL;DR=1,
  summary-violation=0, exercises=10/10, bad-references=0, confirmed on ALL 7 immediately before
  publishing, not assumed from the generation run alone):** Getting Started with Python,
  Variables and Basic Syntax, Numbers and Basic Math, Booleans and Comparison, Lists and Tuples,
  Basic Input and Output, Type Conversion and Inspection — all 7 published via
  `POST /admin/content/{id}/revisions/{revision_id}/publish-draft`, confirmed live
  (`has_draft: false`, `generation_status: generated`) immediately after. **Strings and Text
  Manipulation and Dictionaries and Sets were explicitly NOT published** — both still show
  `has_draft: true`, `generation_status: failed`, and their pre-pilot published content is
  untouched (verified: this was true throughout every round, draft-first never wavered).
- **New backlog item — "Exercise option uniqueness / evidence anchoring"** (owns BOTH Strings'
  `mcq.std.09` and Dictionaries and Sets' `mcq.std.09`, unresolved, not blocking): quote-style
  duplicate options (`"Hello, World!"` vs `'Hello, World!'`), near-duplicate question phrasings
  across attempts for the same slot ("create a set containing unique items" repeated verbatim-ish
  5+ times), and evidence-anchor rejections on otherwise-reasonable questions. Scope for a later,
  separate task: (1) semantic/intent duplicate detection beyond exact-answer matching, (2)
  normalize quote-style variants before the duplicate-option comparison, (3) investigate why
  these specific slots keep failing evidence anchoring, (4) steer replacement generation toward a
  genuinely different question shape/concept, not just a reworded repeat. Deliberately NOT mixed
  into the content-density/reference-hallucination pipeline this pilot closed.
- **Not yet done, owner's stated next step:** an actual learner-UI before/after review of the
  7 published lessons — the backend pipeline is verified end-to-end, but nobody has yet opened
  `/learn` and confirmed the rendered experience matches the original complaint's goal ("read
  less, understand faster, practice, move on").

#### ✅ CLOSED 2026-08-15 — Canonical Analytics Events (P0 tier 1 of an Admin Analytics overhaul)
- **Product review found admin analytics had no trustworthy foundation**: three independent,
  disagreeing "active/at-risk" definitions existed (`admin_analytics.py`'s exercise-attempts-only
  "active learner"; `progress_repository.list_users_with_streak_at_risk`'s streak-lapse cohort;
  `learner-report-card-v2`'s per-learner engagement grade), every metric was a dead end (no
  drill-down to the underlying learners), and the charts are hand-rolled SVG with no real
  analytics affordances (tooltips/time-range/etc.).
- **Agreed staging** (owner's own priority order): P0 — canonical event tracking + metrics
  (this change); P0 — drill-down navigation on every KPI; P0 — Learner Activity + Learner Detail
  pages; P1 — real charting (Recharts) + time ranges; P1 — 5-section dashboard redesign; P2 —
  cohorts/technology performance/retention. Each tier is its own OpenSpec change, not one giant
  proposal — this entry tracks P0 tier 1 only. **UI is deliberately untouched by this change** —
  same StatTiles, same charts, same shape; only the "Active learners" number's definition changed.
- **Solution (`openspec/changes/canonical-analytics-events/`):** ONE canonical "active learner"
  definition (learning activity — lesson completion, exercise attempt, or challenge submission;
  a bare login does NOT count, same account-vs-learning split `learner-report-card-v2` already
  established per-learner) + a new, separately-named `analytics_events` append-only log (does
  **NOT** collide with Mentor OS's existing `learner_events`/`LearnerEvent` table — different
  table, different single-writer guard test, cross-referenced in design.md) + a canonical
  `analytics_metrics_service.py` the admin analytics overview endpoint now reads from instead of
  inline one-off queries. Emission wired at 5 canonical write points (login, session end, lesson
  completion, exercise attempt, challenge submission), each best-effort at two layers (safe inside
  `emit()` itself, and wrapped again at every call site) so an analytics-log failure can never
  break the learner-facing action it's attached to.
- **Real bug caught and fixed during verification, not code review:** the composite
  `(user_id, occurred_at)` index was declared only in the Alembic migration; when the backend
  container's `create_all` won the CD create_all/migration race (the exact scenario CLAUDE.md
  warns about) and created the bare table first, the migration's `has_table` guard skipped the
  index entirely. Found via `psql \d analytics_events` on the rebuilt dev stack, fixed by also
  declaring the index at the model level (mirrors CLAUDE.md's existing "declare DB-level defaults
  on the model, not only in the migration" rule, applied here to an index instead of a default) and
  making the migration check the index's existence independently of the table's.
- **Evidence:** 36 new backend tests (guard tests for both single-writer logs, emission tests per
  call site, metrics-service tests pinning the exact "logins-only excluded / completions-only
  included" fix, endpoint tests proving the response shape is unchanged). Full single-process
  suite runs show intermittent, non-deterministic SQLite/Windows lock flakiness (a different random
  subset of ~100 unrelated tests fails each 8-minute run) — confirmed pre-existing and unrelated:
  every failing test from two separate full runs passed cleanly when re-run in isolated/grouped
  batches. Live-smoke-tested `GET /admin/analytics/overview` against real Postgres data (108 users,
  227 published lessons) end-to-end. Not yet deployed to production (local Docker only).

#### ✅ CLOSED 2026-08-14 — Learner Report Card v2: admin PDF/dashboard computed two different answers for the same learner
- **Found via manual admin review**, not code review: for a learner with 1 login and zero lesson/
  exercise history, the dashboard showed `Last active: never` while the downloadable PDF (for the
  same account) showed both `Logged in 7/25/2026` and `No activity in 20 days` — self-contradictory.
  Root cause: the PDF's engagement/risk grade (`computeRating()`, formerly `frontend/src/utils/
  user-activity-report.ts`) was the ONLY place this was computed, was invisible on the dashboard,
  and blended `progress.last_active` (learning only) with `activity.totals.last_login_at` (login)
  into one merged figure the dashboard's own `last_active` field never used — plus the PDF dropped
  the learner's real `avatar_url` for initials/a bare `D`, mislabeled 0%-complete curriculum as
  "PENDING 100%", and rendered bare `0s` for untracked time.
- **Solution:** OpenSpec change `learner-report-card-v2` — a canonical, server-computed
  `LearnerReport` (new `GET /admin/users/{id}/report`, `backend/app/services/
  learner_report_service.py`) that both the admin dashboard and the PDF now read from. Four
  previously-conflated concepts are now independent, named fields: `account.status` (enable/
  disable), `presence.is_online`, `engagement` (grade/score, ported from `computeRating()` —
  formula unchanged, ownership moved server-side), and `recent_activity` split into `.learning`
  vs. `.account` events (never merged into one "last active" figure again). The engagement
  verdict is built from `last_learning_activity` alone, so a login-only learner's report can no
  longer say "No activity" while also showing a recent login. `avatar_url` now threads through to
  both surfaces (initials/icon fallback only when absent); curriculum renders as
  "X / Y lessons · Z% completed · N remaining"; session time is `null` ("Not tracked"), not `0s`,
  when there has never been a login.
- **Evidence:** 15 new backend tests (`test_learner_report_service.py`,
  `test_learner_report_endpoint.py`) — the exact bug repro (1 login 20 days ago, zero learning
  history) now asserts grade `D`/score `25` with a "learning activity"-qualified verdict, plus
  grade-boundary cases, the learning/account activity split, and null-vs-zero session time. Full
  backend suite **1208 passed, 6 skipped**. Live-smoke-tested against real Postgres data
  (227-lesson catalogue) via the running Docker stack. `tsc --noEmit` clean across the frontend.
  Not yet deployed to production (local Docker only, per this session's earlier decision to keep
  unrelated pending changes off `main`). Manual in-browser visual check of the rendered PDF
  (task 8.3/8.4 in `openspec/changes/learner-report-card-v2/tasks.md`) is still recommended before
  archiving the change — this session verified via automated tests and a live API smoke test, not
  a rendered PDF file.
- **Round 2 (same day):** a second manual review of the real rendered PDF found the data was now
  correct but the LAYOUT was still an unadapted dashboard-cards-in-a-PDF, and — more importantly —
  a genuinely brand-new/inactive learner (joined recently, one login, zero lessons/exercises)
  could still mathematically score into engagement grade "D" ("At Risk"), which falsely implies
  they were engaging and then dropped off. **Fix:** a new factual
  `learning_progress.status: "not_started" | "in_progress"` field (never a computed grade) that
  `recommendation` checks BEFORE the engagement score — a never-started learner always gets
  `encourage_start`, never `re_engage`. The PDF/dashboard now swap the scored "Engagement" card
  for a factual "Learning Status — Not Started" card in that case; "Top Lessons by Time" (an
  analytics-only section) is omitted entirely when empty instead of rendering a dead empty-state
  row; a real-but-negligible measured `0` for session time now reads as "Not enough activity"
  (same as `null`), never a bare `0s`; curriculum leads with the large "X / Y lessons" figure
  instead of a small all-caps line; "Recommended [action|next step]" is its own section, not
  embedded only inside the at-risk card. 7 more backend tests (25 total for this feature), full
  suite **1215 passed, 6 skipped**, `tsc --noEmit` clean, both Docker images rebuilt. Avatar
  pipeline verified end-to-end this round too: uploaded a real PNG to a test learner and confirmed
  via curl that `report.learner.avatar_url` is populated and fetchable through the frontend's
  `/uploads` proxy with `content-type: image/png` — the exact fetch the PDF's `loadAvatarImage()`
  performs. `openspec/changes/learner-report-card-v2/design.md`'s "Amendment (round 2)" section has
  the full rationale; 4 new spec requirements added, `openspec validate --strict` clean.

>>>>>>> 5d5c13e (chore(config): update environment configuration, deployment scripts, and project documentation)
#### ✅ CLOSED 2026-08-13 — G8: the research refusal was enforced on one door only
- **Found by the local research smoke test, not by code review.** `POST /admin/content/{id}/generate
  ?use_research=true` on a framework with **no pack** returned `202`, ran to `generated` with **0
  citations** (a plain standard lesson), and left `use_research = true` — a lesson claiming a
  grounding it never had. `generate-batch` had the check; the single-lesson door had none.
- **Solution:** `generate_content` resolves `research_state_for_framework()` and raises
  `ResearchUnavailableError`, **before the atomic `generating` claim** (refusing after it pins the
  lesson at `generating` with no run to clear it — a lesson was found stuck exactly that way — and
  lands after `_persist_research_choice`). Only an **explicit** `true` is refused; an omitted flag
  keeps the stored preference and fails open, since research is an enhancement, not a dependency.
  Codes stay reason-specific (`RESEARCH_NO_PACK` / `_PACK_DISABLED` / `_PACK_NOT_READY` /
  `_PLATFORM_DISABLED` / `_KILL_SWITCH`) so a client can branch.
- **Evidence:** 8 new tests (`test_research_generate_refusal.py`) — one per refusal reason asserting
  its exact code, ready-pack → 202, `use_research=false` → 202, omitted → fails open, and a
  structural test that **both** handlers consult the resolver (the defect was a missing check on a
  second entry point). Full suite **1109 passed, 6 skipped**. Live after rebuild: 202 → **409
  `RESEARCH_NO_PACK`**, and `use_research=false` still 202.

#### ✅ CLOSED 2026-08-13 — G7: citations bypassed the draft-first rule (learner-facing)
- **Reason:** draft-first was enforced in `_persist_sections_step` / `_persist_exercises_step` but not
  in `_ground_source_step` / `_append_citations_step`. On a **published** lesson a research run left
  the prose in a draft and wrote citations **live** — and citations are learner-facing
  (`ContentLearnerOut.citations` via the `ContentItem.citations` relationship), so the Sources list
  attributed research documentation to prose the learner could not read, and `/provenance` reported
  `RESEARCH GROUNDED` for content that was not live.
- **Solution:** citations travel with the content they describe. Both citation steps honour
  `lesson_is_published()` and propose onto the open draft (merged across steps, de-duped by chunk);
  `LessonRevision` gains **nullable** `citations` / `citation_count` (`NULL` = "not recorded" so a
  restore leaves live sources alone, `[]` = "explicitly none"); `snapshot_lesson` captures and
  `restore_revision` applies them, which gives `publish_draft` the same behaviour for free;
  `/provenance` gains `draft_pending` / `draft_citation_count` / `draft_research_citation_count` so
  the corrected behaviour cannot be misread as "research did nothing".
- **Evidence:** 8 new tests (`test_citations_draft_first.py`) covering both directions of the
  conditional, publish, carry-across-steps and the NULL-vs-`[]` restore rule; full suite **1100
  passed, 6 skipped**; migration `d2f6a41c8b73` applied on the live stack (both columns nullable,
  re-run a clean no-op, `create_all` confirmed not to add them); the draft-first guard test now
  asserts **per step** rather than counting occurrences — its old `== 2` count fired on this change,
  because a total cannot distinguish "the branch was deleted" from "the branch spread".
- **⚠️ Not retroactive:** 15 lessons are already in the buggy state (live research citations,
  non-research live prose, open draft with the research text). Fixing them is a content decision —
  publish those drafts, or discard them and clear the live citations. Detail:
  [`architecture/content-lifecycle-audit.md`](architecture/content-lifecycle-audit.md) §1b.

#### ✅ CLOSED 2026-08-13 — F1: CCSS sync reporting omitted DB-only content
- **Change:** `openspec/changes/sync-cover-db-only-content` (reporting only — no apply, publish,
  serializer or auto-export change).
- **Reason:** `/admin/sync/status` enumerated scopes from the **pool directory** (`manifest.json`
  presence), not the DB, so a technology/domain that existed only in the DB was never diffed — not
  reported as `db_ahead`, simply absent. Measured: the badge read "147 `in_sync` · 5 `diverged`" =
  **152 lessons**, while **352** were live. The report was a partial count with nothing saying so.
- **Solution:** reporting enumerates **pool ∪ DB** (`list_all_scopes`; `list_pool_scopes` keeps its
  pool-only meaning because `ci_content_gate` asserts a claim about the shipped artifact). DB content
  in a scope with no pool manifest reports a fifth state **`unmanaged`** — distinct from `db_ahead`
  on purpose — with `recommended_action: sync_to_pool` but `selectable: false`, so first-time
  canonicalisation of a whole domain can't happen via bulk select. `unmanaged` also blocks the
  `synced` verdict. Never implies deletion (contract §7).
- **Runtime evidence:** `test_content_sync.py` 14 → **20 passed** (5 new F1 tests + the deliberately
  updated freeze test, kept at exact key-set equality); CI content gate re-run against the real pool
  → **PASSED, 0 findings**, 6 scopes / 152 lessons (unchanged meaning); `tsc --noEmit` clean.
- **Live evidence (rebuilt backend, code presence grepped in the container):** reported lessons
  152 → **352**; the previously-reported 152 unchanged in their own states (147 · 5);
  `javascript/core` now **200 `unmanaged`**, `managed: false`, all non-selectable; latency
  773/805/822 ms → 850/931/944 ms (+~15% for 2.3× the lessons); **nothing written** —
  `git status content_pool/` clean and the newest DB write predates the deploy.
- **Follow-ups (sequence agreed with the owner):** ~~**F3** legacy `/pool/*` Markdown routes vs the
  canonical JSON pool (they report a silent `0`)~~ **CLOSED 2026-08-14**, see below → ~~**F2**
  decide whether research provenance is content or runtime metadata~~ **INVESTIGATION CLOSED
  2026-08-14, implementation DEFERRED** (see below) → **F4** production authoring governance.
  Separately, **research-grounded
  fill-gaps** is a *generation-path* gap, not governance
  (`openspec/changes/research-grounding-in-fill-gaps` has a proposal only). Full evidence:
  [`architecture/content-lifecycle-audit.md`](architecture/content-lifecycle-audit.md).
- **Unrelated hygiene surfaced by the reveal:** 200 `draft`/`pending` duplicate lessons in
  `javascript/core` were created in 20-lesson bursts on 2026-08-13 06:51→08:35 UTC (duplicate slugs
  `-4`, `-10`) — repeated syllabus generation on one path. Needs its own cleanup; F1 only made it
  visible.
  - **✅ CLEANED UP 2026-08-14 (owner request, local dev DB only).** Investigated first: all 200
    rows were `status=draft`, confirmed **zero** `LessonProgress`/`ExerciseAttempt` referencing
    any of them (safe — no learner data at risk). Root cause confirmed: **10** repeated
    generation bursts (06:51→08:35 UTC) against one 20-lesson curriculum (`order_index` 0-19),
    each burst re-creating fresh rows instead of updating the existing ones; positions 5-19 even
    got two different lesson-naming variants across bursts. Kept exactly one row per position
    (the `generated` one where a burst had produced real content — 3 positions: `introduction-
    to-javascript`, `event-handling-in-javascript`, `working-with-apis-and-ajax` — else the
    earliest/original burst's row), **soft-deleted** (`deleted_at`, reversible — no hard delete)
    the other 180. Confirmed every FK to `content_items` uses the UUID `id`, never `slug`, so
    renaming the 3 kept rows back to clean (non-suffixed) slugs was safe and done. Verified live
    via the running API (`/admin/sync/status`): `unmanaged` count for this scope dropped from
    200 → **20**, no other scope affected, sections/exercises on the 3 generated lessons intact
    (4 sections + 10 exercises each, unchanged). **Not yet pushed to the canonical pool** — that
    scope was `unmanaged` before cleanup and remains `unmanaged` (now correctly sized at 20) until
    an admin explicitly reviews and pushes it via Sync Status, per CCSS's own "first
    canonicalisation is a deliberate act" design (F1/D3).
  - **Side finding, not fixed (out of scope, low risk):** `uq_content_framework_slug` is a plain
    `(framework_id, slug)` unique constraint, **not** filtered by `deleted_at IS NULL` — a
    soft-deleted row permanently blocks reuse of its slug within the same framework. Worked
    around here (renamed the 3 blocking soft-deleted rows first); worth a small dedicated fix
    (a partial unique index) if this pattern recurs, but not urgent enough to action unprompted.

#### ✅ CLOSED 2026-08-14 — F3: legacy `/pool/*` routes silently no-op against the canonical pool
- **Investigation:** `docs/plans/f3-legacy-pool-routes-investigation.md` — design-only pass first,
  approved before implementation.
- **Reason:** the four `/admin/pool/*` routes (`export`/`import`/`import-dir`/`scan`) speak the OLD
  Markdown+quiz-YAML pool format (`services/pool_service.py`); the real `content_pool/` has been
  canonical JSON (schema v2) since ADR 0015. `scan` reported `total_new: 0` against a pool holding
  152 lessons and `import`/`import-dir` imported nothing — both looking exactly like success.
- **Solution:** all four routes now unconditionally raise `LegacyPoolRouteError` (410,
  `LEGACY_POOL_ROUTE_DEPRECATED`), pointing at `/admin/sync/status` + `/admin/sync/pull`. The admin
  Technologies page's Export/Import buttons and the pending-content banner were removed; CCSS's
  `SyncPanel` is the single remaining visible path. **Not touched, on purpose:** `pool_service.py`
  itself (still backs `export_pool.py`/`import_pool.py`/`validate_pool.py` CLIs), `SEED_POOL_DIR`
  startup seeding (explicitly documented as preserved, not migrated — same legacy importer, see
  `main.py` and `core/config.py`), and the canonical JSON pool / CCSS sync code path.
- **Runtime evidence:** 6 new tests (`test_legacy_pool_routes_deprecated.py`) covering all four
  routes' refusal, CCSS `/sync/status` unaffected, and a structural per-handler assertion (same
  per-door pattern as G8); full targeted slice (admin/sync/pool/research-refusal/review) **66
  passed**; frontend `tsc --noEmit` clean.
- **Not done in this pass:** no production action, no commit. The 200 `javascript/core` duplicate
  lessons (surfaced by F1) remain a separate, untouched cleanup item.
- **Next in the agreed sequence:** **F2** — decide whether research provenance is content or
  runtime metadata, since it does not survive the pool today.

#### ✅ INVESTIGATION CLOSED 2026-08-14 — F2: research provenance does not survive the pool round-trip; implementation DEFERRED
- **Investigation:** `docs/plans/f2-research-provenance-pool-investigation.md` — investigation/design
  only, no code changed, per the same design-before-implementation pass as F3.
- **Finding:** `serialize_db_lesson` (the only function that produces pool content) has a fixed
  output shape with zero provenance fields — `use_research`, `lesson_citations`
  (source/snippet/score/composite_rank/method), and the pack's `license`/`pinned_version`/
  `trust_tier` all live DB-only and are lost on DB → pool JSON → fresh DB. Confirmed: 0 provenance
  keys anywhere in `content_pool/`.
- **Safety of a future fix:** `canonical_lesson_hash` hashes three fixed field whitelists only —
  adding provenance as a **separate, non-whitelisted artifact** (e.g. a sibling `provenance.json`)
  is safe and does not disturb any of the 152 existing lesson hashes or CCSS's `in_sync`/`diverged`
  classification. Adding provenance fields **into** the existing whitelists would re-key every
  lesson at once and make CCSS spuriously flag `diverged` on regenerations with byte-identical
  prose (citations are replaced wholesale per run and can legitimately differ run-to-run) — ruled
  out. A pack also cannot be reconnected as a *live* source on another environment (packs are
  built per-instance, spending that instance's own Tavily/Jina quota) — any serialized form is
  necessarily a historical snapshot, labelled `source: imported`, never presented as this
  environment's own live grounding.
- **Decision (owner, 2026-08-14): implementation DEFERRED, not scheduled.** Only ~15 lessons are
  research-grounded today, and research's core value (better evidence/citations *at generation
  time*) already works without this — losing provenance on a pool round-trip affects only whether
  that history is still visible after the content leaves its original environment, not whether
  generation itself benefits from research. Revisit when research-grounded content is regularly
  flowing through Content Pool → Git → Production. Smallest safe OpenSpec scope is pre-designed
  and ready to open at that point:
  `openspec/changes/pool-research-provenance-snapshot/` (see the investigation doc §6) — a sibling
  `provenance.json` per scope, never hash-covered, with an explicit `source: live | imported` flag
  on the provenance API/UI.
- **Next in the agreed sequence:** **F4** — production authoring governance.

#### ⏸️ INVESTIGATION CLOSED 2026-08-14 — F4: production authoring is ungated; option decision PENDING (owner)
- **Investigation:** `docs/plans/f4-production-authoring-investigation.md` — investigation/design
  only, no code changed, no production action, nothing committed.
- **Finding:** `CONTENT_AUTHORING_ENV` gates exactly one route (`POST /sync/push`) plus one
  read-only capabilities report; **none** of the 12 generation/revision routes
  (`generate-metadata`, `plan-lessons`, `apply-lesson-plan`, `generate-all`, `optimize`,
  `generate`, `fill-gaps`, `challenges/regenerate`, section/lesson/exercise `revise*`,
  `generate-batch`) check it. Production can author content it is then structurally forbidden to
  canonicalise (Contract §9) — the direct root cause of F1's 120+200 unmanaged/duplicate lessons.
- **Is this intentional?** Evidence says production authoring is **currently real and
  relied-upon**, not merely possible: `docs/ops/sre-troubleshooting-playbook.md` Play 8 is a
  runbook for stuck production generation workflows; this session's own G8 production
  verification (2026-08-14) used a real prod admin account to run `POST
  /admin/content/{id}/generate?use_research=true` against `praxis924.com`; and the original Gate 2
  curriculum plan explicitly frames "Production is an empty baseline. Generate..." So this is a
  **workflow currently in active use**, not dead/accidental exposure — the decision has real
  operational weight either way.
- **Two options, both fully mapped in the investigation doc:**
  - **Option A** — gate generation on `CONTENT_AUTHORING_ENV` too (production becomes a pure
    consumer, matching Contract §9 / CCSS's one-directional trust model everywhere else in the
    system). Breaks: in-place prod fixes, `generate-all`/`generate-batch` bulk population, and the
    "log into prod, fix it now" admin habit — needs a rollout bridge, not an instant flip.
  - **Option B** — accept prod authoring, build a new promotion/reconciliation path (there is
    currently **no** supported way to get DB-only prod content back into the authoring
    environment — the legacy `/pool/export` route F3 just deprecated was never a real candidate,
    wrong format). Interacts directly with deferred-F2: research content promoted this way would
    lose provenance at a second entry point, which would make F2's `provenance.json` design
    urgent again, just in the reverse direction.
- **Recommendation:** Option A, directionally — it's the only one consistent with everything else
  already built (Contract §9, the CI content gate, F5's careful draft-only default, `/sync/push`'s
  403). But NOT as an immediate flip, given the finding above that it's a live workflow — needs a
  bridge/heads-up to whoever operates production today before gating.
- **Decision (owner, 2026-08-14): directionally Option A, sequenced behind a rollout bridge —
  not implemented now.** Turning off a workflow §"Is this intentional?" shows is in live use,
  with no replacement path ready, would just break production authoring without giving anyone
  anywhere to do that work instead. Explicitly NOT doing Option B either — it would require
  building the promotion/reconciliation tooling from scratch and would re-surface deferred-F2's
  provenance-loss problem at a second entry point. Before gating anything: (1) confirm the
  authoring environment can reliably do what production currently does, (2) define how
  production-generated/fixed content gets back to authoring/pool, (3) communicate the transition
  to whoever operates production today. **Next: a short rollout/transition plan doc (not
  implementation) covering those three points.**
- **Rollout plan drafted 2026-08-14:** `docs/plans/f4-production-authoring-rollout.md` — plan
  only, no code changed, no production action, nothing committed. Findings: the documented
  `docs/curriculum/authoring-lifecycle.md` pipeline is proven for bulk new-curriculum builds
  (produced the 2026-07-25 baseline) but has **no fast single-lesson-fix equivalent** to what
  production currently does in seconds, and no formally designated authoring machine exists
  today (single-point-of-failure risk). The promotion path (production content → pool) is
  scoped, not designed: reuses the existing `serialize_db_lesson` shape, must pass the same
  `ci_content_gate.py`, and explicitly **inherits F2's provenance-loss gap at a second entry
  point** — flagged, not solved, pointing back at F2's pre-scoped, still-deferred
  `pool-research-provenance-snapshot` change. Full prerequisites, rollout sequence, rollback
  plan, and GO/NOT-READY criteria are in the doc. **Two new OpenSpec changes identified as
  needed before Option A can ship** (not yet opened): the promotion path itself
  (`production-content-promotion-path`) and the gating change
  (`gate-production-generation`) — kept separate so gating can be reverted independently of
  promotion tooling. **Current GO/NOT READY status: NOT READY** — every prerequisite is
  unchecked; production authoring continues unchanged until they are met.
- **⏸️ PAUSED HERE 2026-08-14 (owner call) — checkpoint, not a blocker.** F3 done, F2 and F4
  investigated with decisions recorded, rollout plan drafted and correctly NOT READY (by design,
  not failure — production authoring keeps working exactly as-is until a replacement exists).
  The promotion path (§F4 rollout §2) is deliberately **not** being started next either — the
  owner's call is that exercising the already-built content-generation/research/AI-Sources/
  bulk-Research-&-Generate surface for edge cases is higher-value right now than starting new
  architectural work. **Next phase: testing**, scope TBD.
- **Test plan drafted 2026-08-14:** `docs/plans/content-generation-system-test-plan.md` — plan
  only, no tests run, no code changed, nothing committed. Structured pass across all 10 areas
  (standard generation, research generation, AI Sources, single-lesson generate/research/
  regenerate, bulk generation, draft-first safety, kill switches, Content Pool/CCSS, exercises,
  import/export), each broken into happy path + edge cases with expected result, provider-cost
  classification, and required test level (unit / integration / real browser+Postgres+provider).
  Explicitly notes §10.2 tests F2's **already-documented** provenance-loss limitation as current
  expected behavior — does not implement or re-open F2. 🚫 No test may trigger a real Tavily/Jina
  pack-build call without separate approval. Consolidated **P0/P1/P2** priority list in the doc;
  execution against it is the next, separate step (not started).
- **P0 execution — zero-cost subset, 2026-08-14:** ran the existing test suite against the P0
  list (corrected count: **35**, not the originally-miscounted 31 — see amendment in the test
  plan doc). Round 1: 30/35 executed via existing tests, 25 passed, 0 failed, 5 genuine coverage
  gaps found (2.4 MCQ anchoring, 5.1/5.2/5.3 bulk-generation isolation/provider-isolation/
  partial-refusal, 7.1 kill-switch resolution — all real production behavior with **no**
  automated proof either way), 3 environment-blocked (1.1, 1.3, 10.3 — need a live Docker/DBOS
  stack, unrelated to coverage). **No bugs found.** Round 2: filled all 5 coverage gaps with 11
  new behavioral tests (`test_exercise_validators.py` +3, new
  `test_generate_batch_isolation.py` +5, new `test_research_control_kill_switch.py` +3) — no
  production code changed, no Tavily/Jina calls, 59/59 pass in the affected files, 0
  regressions.
- **Round 3 — Docker/live-stack subset, 2026-08-14.** Started Docker Desktop, rebuilt the full
  stack, confirmed (and got explicit approval for) a real paid OpenAI key being active before
  spending on it. **1.1** standard generation: 3 passed in 321.97s against the live stack.
  **10.3** full CI content gate: `CONTENT GATE PASSED — 0 findings` on 152 lessons / 1493
  exercises (self-contained on scratch SQLite — turned out not to need Docker at all,
  correcting the plan's original classification). **1.3** provider-outage → re-runnable:
  running it surfaced that **no test existed at any level** — reclassified from
  "environment-blocked" to "coverage gap" and filled with 5 new tests
  (`test_generation_provider_outage_rerunnable.py`, driving the real workflow body via
  `.__wrapped__` against an isolated SQLite engine) proving the outage raises
  `LLMUnavailableError`, the run/lesson record `failed` (never stuck `generating`), a retry
  after the outage clears completes normally, and a mid-loop failure leaves zero partial
  sections. 47/47 pass (5 new + 42 related regression tests), 0 regressions, no production
  code changed, no Tavily/Jina calls.
- **✅ FINAL P0 ACCOUNTING: 35/35 executed, 35 passed, 0 failed, 0 blocked. P0 = fully proven.**
  No real product bugs found anywhere in the P0 pass — every non-pass result along the way was
  either an environment limitation (resolved by starting Docker) or a genuine test-coverage gap
  (all 6 total across the three rounds — 2.4, 5.1, 5.2, 5.3, 7.1, 1.3 — now filled). Full
  detail: `docs/plans/content-generation-system-test-plan.md`.
- **⏸️ CHECKPOINT 2026-08-14 (owner call) — Docker stack torn down, P1 deliberately not started
  yet.** `docker compose -p praxis924 down` (no `-v` — `praxis924_pgdata`/`redisdata`/`uploads`
  untouched, confirmed present after teardown). This is a clean stopping point, not a
  conclusion: **content generation + research + AI Sources + single/bulk generation + draft
  safety + kill switches + Content Pool boundaries are now P0-proven** (35/35, 0 bugs), but P1
  is explicitly NOT being run wholesale — the plan's own P1/P2 list mixes real value with
  diminishing-returns edge cases, and which ones matter is a decision to make deliberately, not
  by default momentum. **Next, when resumed:** review the P1 list in
  `docs/plans/content-generation-system-test-plan.md` and select by actual business value
  before executing.

#### ✅ MODULE COMPLETE 2026-08-14 — content-generation P1/P2 pass: 1 real bug found and fixed
- **Scope:** all 24 P1 + 3 P2 cases from `docs/plans/content-generation-system-test-plan.md`,
  triaged by product risk (none skipped), executed wherever feasible with zero Tavily/Jina
  spend and no production action. 39 new tests added across 9 new test files; full amendment
  with the case-by-case table is in the test-plan doc.
- **🐛 Real bug found and fixed (case 3.4):** with platform research ON and a `ready` pack
  present, **standard** (`use_research=False`) generation's base retrieval had no per-lesson
  research context and silently cited the research pack anyway (`lesson_citations.method=
  "research"`) — the same "claims a grounding it never had" failure G7/G8 fixed at the
  API/refusal layer, recurring one layer deeper at retrieval. Fix: `datasource_service.py`'s
  `_excluded_source_ids`/`retrieve_chunks` gained `allow_research: bool = True`; the two
  no-per-lesson-context base call sites (`_ground_source_step` in `generation_workflow.py`,
  `_build_source`/`retrieve()` in `content_generation.py`/`datasource_service.py`) now pass
  `allow_research=False`; the legitimate per-consumer research path
  (`_retrieve_evidence_step`) is untouched. 7 new regression tests; **full backend suite
  re-run after the fix: 1175 passed, 2 skipped, 4 deselected, 0 failures** (up from 1154
  before this pass) — zero regressions anywhere in the codebase, not just content-generation.
- **Explicitly NOT fixed, by design (out of scope for this pass):** F2 (research provenance
  pool round-trip, case 10.2 — pinned as a documented-limitation regression test, not a fix),
  F4/F5 (production generation gating, promotion path, importer CLI default) — all
  pre-existing, already-documented findings, untouched. Case 3.5 (chunks keyword-searchable
  before embedding finishes) is a flagged, commented, intentional design characteristic —
  documented for a product decision, not unilaterally patched.
- **Case coverage:** 23/24 P1 with genuine automated proof (new or confirmed pre-existing); 1
  (4.6, a frontend onClick-wiring regression class) verified by direct code reading with
  automation explicitly deferred — no frontend unit-test harness exists in this repo yet, and
  building one for a single edge case was judged disproportionate. All 3 P2 cases PASS.
- **Module verdict: READY.** Standard generation, research generation, AI Sources (all
  combinations/states), single-lesson generate/research/regenerate, bulk generation, draft-first
  safety, kill switches, Content Pool/CCSS boundaries, exercise identity, and the import/export
  boundary are now systematically tested (P0 35/35 + P1 24/24 + P2 3/3), with the one real
  defect found in the process fixed and regression-tested. Full detail, including the 3
  test-authoring mistakes caught and self-corrected along the way (not product bugs), is in
  `docs/plans/content-generation-system-test-plan.md`.
- **⚠️ Unrelated observation, not part of this work:** `backend/app/api/v1/users.py` and
  `backend/app/schemas/user.py` picked up an unrelated self-service "change password" feature
  (+ `test_change_password.py`) during this session, authored by neither this task nor anyone
  it coordinated with. Flagged to the owner as a possible shared-checkout / concurrent-session
  situation (CLAUDE.md's own documented risk) — not reviewed, not touched, not part of this
  module's scope.
- **No code committed. Docker stack not used for this pass (all P1/P2 tests are SQLite-based
  unit/integration tests, no live stack needed).**

#### 🟡 IN PROGRESS 2026-08-14 — Lesson content density / anti-repetition (owner P0 feedback on real generated lesson)
- **Trigger:** owner reviewed a real generated lesson (Getting Started with Python) and flagged
  content density as P0: the same "install → verify → run" narrative was taught, then
  re-demonstrated, then re-listed, then re-summarized — four passes over one fact instead of
  each of the 4 sections (Main Explanation / Practical Example / Key Points / Summary) pulling
  distinct weight — plus a per-section opening TL;DR repeating 3-4x per lesson, and future-lesson
  syntax (f-strings, `input()`, error handling) leaking into an early lesson.
- **🐛 Real bug found and fixed:** `llm_service._rich_formatting_guide()` added an opening
  `> **TL;DR:**` line to EVERY section except Summary — the repeated-TL;DR symptom was a real
  prompt bug, not just a style complaint.
- **Fixed (this session), generation prompts only:** TL;DR now on Main Explanation only;
  new `_density_block()` gives each section role (teach / show / compress / recap-don't-reteach)
  an explicit size cap + anti-repetition rule, applied to both `generate_section` and
  `improve_section` (which now also receives `previously_written`, so the AI review/improve loop
  can't reintroduce the repetition it was asked to fix); `score_section` penalizes
  self-repetition/bloat; `SECTION_PLAN` instructions rewritten to TEACH/SHOW/COMPRESS/RECAP; SCOPE
  instruction extended to ban borrowing individual language *features* (not just whole apps) from
  later lessons. Verified: `py_compile` + full generation test slice (28 targeted, 87 broader
  `-k generat*`) all green, no regressions.
- **Owner decision (2026-08-14, same session): optional sections explicitly DEFERRED** ("the
  fixed 4-part structure is acceptable now that each section's role is distinct — don't scope-creep
  into an architecture change"). **No bulk regenerate** — existing content gets fixed via a phased,
  reviewed pilot instead (below), never a silent mass rewrite.
- **Phase 2 — 3-lesson draft-first pilot on Python Basics, run 2026-08-14 (owner-scoped, NOT
  published, NOT rolled out further pending owner review):** rebuilt the backend image (confirmed
  the new code was actually running — grepped the container for the new prompt text) and, via the
  real admin API + DBOS workflow (not a script), regenerated **Getting Started with Python**,
  **Variables and Basic Syntax**, and **Strings and Text Manipulation** — all 3 already-published.
  Confirmed **draft-first held**: live/published sections came back byte-identical before vs after
  (verified programmatically), and each regeneration produced a `LessonRevision` with
  `is_draft=true` instead. Nothing was published; FastAPI/JavaScript/rest of the pool untouched.
  - **Quantitative result — total lesson word count (4 sections combined):** Getting Started
    984→714 words (-27%, TL;DR count 3→1); Variables 883→824 words (-7%, TL;DR 3→1); Strings
    1516→764 words (**-50%**, TL;DR 3→1). The `_rich_formatting_guide` TL;DR fix measured exactly
    as intended (1 per lesson, always Main Explanation) across all 3.
  - **🐛 One residual anti-pattern found, NOT prevented by the new prompt rules:** Variables and
    Basic Syntax's regenerated **Summary section reprinted the entire Key Points list verbatim
    under its own `### Key Points` sub-heading** — the exact reteaching pattern `_density_block()`
    was written to stop. The review/improve loop scored it 8/10 anyway (rounds=1) — `score_section`
    penalizes obvious bloat but didn't catch a full duplicated bulleted list. `_density_block()`
    discourages this in prose but does not structurally forbid a `###`-headed sub-list inside
    Summary; worth hardening (e.g. an explicit "Summary must not contain its own bulleted list"
    rule, or a light deterministic post-check) before wider rollout.
  - **🐛 Pre-existing, NOT part of this session's change — exercise quality:** MCQ generation for
    all 3 lessons produced garbled/low-signal items unrelated to section density: several
    "correct answers" were bare fragments that read like mis-parsed hostnames (`docs.python`,
    `www.python`, `index.html`, `lexical_analysis.html`) rather than real facts from the lesson,
    and Strings' pilot draft had 5 near-duplicate "`text.replace('www.python', ...)`" questions
    testing the same method call with only the string literal changed. Flagged for the owner —
    out of scope for the density fix (a separate `generate_exercises` anchor/dedup issue), not
    touched this session.
  - **Owner's exact scope, not exceeded:** did not publish any of the 3 drafts; did not touch
    FastAPI, JavaScript, or any other framework; did not regenerate the remaining 6 Python Basics
    lessons (Numbers, Booleans, Lists/Tuples, Dicts/Sets, I/O, Type Conversion) — that step is
    explicitly gated on the owner reviewing these 3 drafts first.
- **Owner decision (2026-08-14, same session): fix both pilot findings BEFORE any further
  regeneration** — P0 (Summary structural duplication) and P0.5 (exercise quality), kept as
  separate concerns on purpose so a regression in one is never confused for the other. Explicitly
  reaffirmed: no optional-sections rework, no regenerating the remaining 6 / FastAPI / JS yet.
- **P0 fix — Summary structural duplication:** new `llm_service._summary_structural_violation()`
  is a DETERMINISTIC (regex, non-LLM) check — a heading or a bulleted/numbered list anywhere in
  Summary is itself the defect, independent of wording. Wired into `score_section` (caps the score
  at 3, below SCORE_THRESHOLD=7, even when the LLM reviewer itself scores it 8 — reproducing the
  exact measured failure) and into `improve_section` (names the defect explicitly in the retry
  prompt: "STRUCTURAL DEFECT — ... Rewrite the ENTIRE section as 2-3 plain prose sentences"), so a
  retry is told WHY it failed, not just given a low score. 6 new regression tests
  (`test_summary_structural_duplication.py`), using the VERBATIM Variables and Basic Syntax
  fixture that shipped the defect.
- **P0.5 fix — exercise quality (`exercise_validators.py`, wired into `_gen_one_valid_slot` in
  `generation_workflow.py`, the real per-slot generation-time gate):**
  - `is_repetitive_answer_shape()` / `answer_shape()`: collapses a code-shaped answer to its
    structural pattern by blanking string/number literals AND the receiver identifier (`text`,
    `url`, `website`, or none, were 4 different receivers on the SAME 5 `.replace()` repeats — a
    shape check that kept the receiver would have missed all of them). Caps a lesson at 2 repeats
    of one shape before rejecting a 3rd.
  - `find_reference_defect()` / `_reference_tokens()`: rejects a URL, `www.` domain, or filename
    with a known document extension in a question/answer that never appears in the lesson content
    the slot was generated from — deliberately narrow (only unambiguous URL/domain/file shapes;
    ordinary dotted identifiers like `os.path`/`self.name` are never matched) so a false positive
    can't starve a slot. **First implementation had a real bug**, caught by round-2 re-validation:
    it checked SUBSTRING containment, so `www.python` was accepted as "grounded" merely for being
    a text-prefix of the lesson's real `www.python.org` link — fixed to exact-token-set membership
    (`_reference_tokens()` extracts whole tokens from the lesson content; a candidate must match
    one exactly, not merely appear inside a longer real one). 11 new regression tests.
  - **⚠️ Known, accepted residual gap (round 3 re-validation still shows it):** a bare domain-like
    fragment with NO `www.` prefix and a non-real "TLD" (`docs.python`) is still not caught — 2 of
    Getting Started's 8 round-3 exercises still answer a documentation-URL question with
    `docs.python`, a fact the lesson never taught. Deliberately out of scope: distinguishing
    `docs.python` from a legitimate bare-dotted code reference (`os.path`, `sys.exit`) by pattern
    alone risks false-positiving real answers, which this module treats as a worse failure than
    letting a narrow class of hallucination through. Flagged for the owner, not silently accepted.
- **Round 2 and round 3 re-validation (same 3 lessons, draft-first again, still unpublished):**
  full backend suite green both times (1234 passed / 6 skipped after round 2's fix, before round
  3's rebuild) with zero regressions. **Draft-first reconfirmed on every round** — live/published
  sections verified byte-identical before vs after, each time. Round-3 measured result: **TL;DR
  count 1/1/1 across all 3 lessons (holds); Summary structural violation 0/0/0 across all 3
  (fixed — round 1 had it in 1 of 3)**; word counts continued a modest further decline (e.g.
  Getting Started 714→639 words) as the cleaned-up Summary dropped its duplicated list. Exercise
  count per lesson dropped slightly (9→8→8/7/6) — the stricter validators now correctly leave a
  slot empty rather than accept a garbled item, which is the intended trade-off (a missing
  exercise is a smaller defect than a wrong one) but is itself worth the owner knowing about.
- **No code committed. Docker rebuilt + live for every regeneration round (3 total); full test
  suite (1232 → 1234 passed, 6 skipped, 0 failures throughout) re-run after each fix.**

#### ✅ CLOSED 2026-08-14 — `harden-forward-content-promotion` (was: Local Content → Content Pool → Production Promotion)
- **Owner directive, 2026-08-14, immediately after the content-generation module closed.**
  Deliberately kept SEPARATE from F2 (research provenance snapshot) and F4 (the *reverse*
  direction — production-authored content back to authoring). This is the **forward**
  direction: local/authoring generates or regenerates a lesson → the canonical JSON Content
  Pool → Git → production, using the CCSS machinery that already exists (`export_content_pool.py`,
  `POST /admin/sync/push`/`pull`, `ci_content_gate.py`, ADR 0015/0016) but has never been
  verified end-to-end specifically for research-generated content, nor against all points below
  at once.
- **Explicit owner instruction: do NOT bulk-regenerate old lessons with research yet** — not
  until this pipeline is verified, or the result is 50-100 locally-regenerated lessons with no
  verified safe path to production (the exact F4-adjacent trap this is meant to prevent).
- **To verify/document before any implementation:**
  1. New lesson → new JSON in the pool
  2. Existing lesson → the SAME JSON updated (not a duplicate/new file)
  3. Multiple regenerated lessons → multiple JSON files updated correctly in one push
  4. `slug` / `slot_key` / IDs preserved correctly through the round-trip
  5. Research-generated content can actually move from local DB into the pool
  6. Pool → production import/sync works
  7. An existing production lesson updates safely (no data loss)
  8. A new production lesson is created correctly
  9. The Git/deployment workflow is clear (who commits, when, what CI gates)
  10. No accidental overwrite/delete
  11. `git diff` clearly shows an admin what changed
  12. What happens to research provenance through this path is explicitly decided/documented
      (this is where it touches F2, but F2 itself stays out of scope — only the "what's the
      documented behavior today" question is in scope here)
- **Status: OpenSpec complete, implementation not started.** Full investigation done and all 12
  points resolved from the actual repository — `openspec/changes/harden-forward-content-promotion/`
  (proposal, design with 12 lettered/numbered decisions D1-D12, ADDED spec with 8 requirements/22
  scenarios, granular tasks). **`openspec validate harden-forward-content-promotion --strict` →
  valid.** No code implemented, no production action, nothing committed.
- **Key finding during investigation: a sibling, unarchived OpenSpec change already exists** —
  `openspec/changes/ccss-v3-research-provenance` (created 2026-08-13) — bundling F2 (provenance
  serialization, §0-7), the F4-equivalent production-promote-path (§8, D6: "promotion as a
  downloadable artefact" — the same conclusion `f4-production-authoring-rollout.md` reached
  independently), and a Markdown-pool-quarantine proposal (§9). This new change is scoped to
  explicitly NOT duplicate any of those three — §9 in particular is **superseded** by this
  session's F3 work (410 deprecation, shipped 2026-08-14, predates nothing in that document) and
  a note has been tasked (8.4) to flag this in that change's own directory so nobody re-implements
  §9 differently later.
- **What the investigation found:** most of the 12 points are already true by construction and
  already tested (`content_sync.py`'s `_merge_into_pool` is an idempotent upsert-by-slug;
  `import_content_pool.py` snapshots before overwriting; publication status survives pull;
  `diverged` already requires a human). The real, previously-unproven gaps: multi-lesson push/pull
  (every existing test selects exactly one lesson), research-generated content through the actual
  `apply_push`/`apply_pull` mechanism specifically (only tested via raw export/import functions
  before), repeated-push/pull idempotency (assumed, never asserted), and malformed pool content's
  failure mode (crashes with a raw traceback rather than a coded error — CI still correctly fails,
  just illegibly). One genuine end-to-end acceptance run (generate → push → inspect the file
  change → CI gate → fresh-DB pull → assert) had never been performed even once.
- **Next step when picked up:** `/opsx:apply harden-forward-content-promotion` (or manual
  execution of `tasks.md`). **Recommendation: do this before any bulk research-regeneration of
  existing lessons**, per the owner's own standing instruction — otherwise locally-regenerated
  content accumulates with an unverified path to production.
- **✅ IMPLEMENTED 2026-08-14 — all 43 tasks complete, 0 blockers, 0 real product bugs found.**
  `openspec validate harden-forward-content-promotion --strict` → valid (both before and after
  implementation — no artifact drift). 5 new test files (25 new tests: multi-lesson push/pull,
  research-content through the real `apply_push`/`apply_pull` path, repeated-push/pull
  idempotency, malformed-pool-content handling, one true end-to-end acceptance run) plus two
  small, additive production-code changes (`PoolFormatError` coded exception in
  `import_content_pool.py`; `ci_content_gate.py` catches it and prints a clear message before
  its existing non-zero exit — well-formed-pool behavior verified byte-for-byte unchanged, 29
  pre-existing tests re-run unmodified and still green).
  - **Every one of the 12 owner-required properties is now proven, not assumed:** new lesson →
    new JSON entry; existing lesson → same JSON entry replaced in place, never duplicated;
    multiple lessons (any mix of new/regenerated/standard/research) push and pull correctly
    together with zero cross-lesson interference; research-generated content moves through the
    real admin-facing sync mechanism with its prose surviving byte-identical and its provenance
    correctly NOT surviving (F2, untouched); repeated push/pull is a true no-op; a malformed pool
    file fails with a coded, readable error instead of a raw traceback; a failed import commits
    nothing (design D12's atomicity claim held — proven, not just asserted); the real
    `git diff`-equivalent inspection + CI content gate + fresh-database pull were all exercised
    together in one real test, not simulated separately.
  - **Investigation-time design decisions (D2, D8, D11) all held exactly as predicted** once
    tested: a renamed lesson reads as delete+create (by design, slug is identity); sync never
    deletes in either direction (confirmed, no code touches this); the atomicity of a failed
    import needed no explicit `db.rollback()` — session-close semantics already guarantee it in
    every real caller (verified by fixing a test that initially queried the same still-open
    session and mistook a same-transaction read for a durability problem).
  - **Two apparent test failures during implementation, both traced to the test itself, not
    production code** (documented in `tasks.md` §5.2 and §6): one queried an uncommitted
    session before rollback; one used `DISABLE_LLM`'s dev-fallback exercise generation (which
    produces identical placeholder text, correctly rejected by the duplicate-question validator)
    without accounting for it — fixed by seeding distinct exercises directly, since exercise
    generation quality is separately covered by 32+ existing tests.
  - **Regression: 1193 passed** (full backend suite, `-m "not integration"`), **1 pre-existing,
    unrelated flake** (`test_lesson_state_machine.py`, confirmed passes standalone, confirmed
    unrelated to anything this change touches), **0 failures caused by this change.**
  - **F2, F4, and F3-§9 (superseded) all confirmed untouched**, exactly as scoped — a
    `SUPERSEDED-NOTE.md` was added to `ccss-v3-research-provenance`'s own directory (not editing
    its `tasks.md`) flagging that its §9 (Markdown pool quarantine) is superseded by F3's actual
    2026-08-14 implementation, so it isn't redone differently later.
  - **DB/schema/API/UI changes: none, as scoped. Provider cost: $0, as scoped.**
- **✅ Safe to proceed with bulk research-regeneration of existing lessons** — the forward
  promotion path is now verified end-to-end, not merely assumed.

#### ✅ CLOSED 2026-08-15 — Admin lesson page: make the generate → review → publish/discard workflow explicit
- **Reason:** live investigation of the "Conditional Logic" lesson (research run completed, 9
  citations, 4 sections persisted) found no product/generation bug — G7's draft-first rule
  (published lesson → AI proposes into an unpublished `LessonRevision`, never overwrites live
  content) worked exactly as designed. The *page* just never told anyone: the admin lesson
  detail page showed a live "STANDARD GENERATION" badge with the research-grounded draft buried
  two collapsed sections below, so a completed research run read as "did nothing." Backend
  (`LessonProvenanceOut.draft_pending` / `draft_citation_count` / `draft_research_citation_count`,
  shipped with G7 2026-08-13) already carried everything needed — this was a frontend-only fix.
- **Solution — 5 changes, draft-first safety behavior itself completely unchanged:**
  1. New `DraftReadyBanner` — a persistent "Research draft is ready for review" /
     "AI draft is ready for review" banner (shown whenever `provenance.draft_pending`, not just
     right after generating) with **View as learner** (deep-links the actual draft revision,
     `useLesson` now fetches it via `listLessonRevisions`) and **Review draft** (scrolls to +
     auto-opens Workspace) actions.
  2. `Workspace` gained `autoOpenOnDraft` — expands itself once when a draft appears, instead of
     leaving an author to notice the "1 draft waiting" pill.
  3. `page.tsx` reordered: **Lesson Health verdict + Workspace** now sit directly after the
     Grounding/status banners and before the section prose (previously below Sections, Issue
     Reports, and Exercises) — the review→publish decision no longer requires scrolling past the
     full lesson text first.
  4. `LessonHealth` gained a 🟢/🟡/🔴/⚪ verdict line ("Looks good to publish" /
     "Worth a look before publishing" / "Needs work before publishing" / "Not reviewed yet") ahead
     of the existing score badge, and its findings button is now explicitly labelled
     **"Review findings"**. Still advisory-only — never gates Publish.
  5. `GroundingPanel` now renders LIVE and DRAFT provenance as two visually distinct blocks
     (`LessonProvenance` TS interface extended with the three draft fields) — a draft carrying
     research citations can say so without ever being confused with the LIVE badge above it,
     which is the exact confusion the Conditional Logic investigation surfaced.
- **Verified:** `npx tsc --noEmit` clean across the frontend; no backend changes, no schema
  changes, no new endpoints — all data already existed in `GET /admin/content/{id}/provenance`.
- **Unblocks:** bulk research-regeneration of existing lessons now has both a verified forward
  promotion path (`harden-forward-content-promotion`, above) and a reviewer-legible per-lesson
  decision path — the owner's own stated precondition for starting it.
- **⚠️ Superseded by a follow-up, same day:** the owner's screenshot walkthrough of this very
  page found **6 further, concrete gaps** this pass didn't cover (list-level indicators, no
  Cancel, no explicit success state, a confirmed preview-exit bug, stale Health findings after a
  fix). See the OPEN item immediately below — bulk regeneration stays on hold until THAT ships
  too, not just this one.

#### ✅ CLOSED 2026-08-16 — `harden-generation-review-publish-ux`
- **Owner's screenshot-driven follow-up** to the 2026-08-15 pass above: *"ab backend/generation
  problem se zyada UX/workflow problem hai... bulk regeneration shuru karne se pehle ye fix karna
  sahi rahega."* 6 concrete issues, investigated against the real running code, then implemented
  via `/opsx:apply` in one pass, 0 design pauses:
  1. **Lesson list research/draft indicators.** `ContentSummaryOut` gained
     `research_grounded`/`has_draft`, computed by a NEW `content_repository.annotate_research_and_draft`
     — exactly 2 bulk queries regardless of list size (verified by a SQLAlchemy
     `before_cursor_execute` listener in the test, not just asserted). Wired into both
     `/admin/frameworks/{id}/content` and the global `/admin/content` search. `LessonRow.tsx`
     renders violet "Research grounded" / amber "Draft pending" badges.
  2. **Sections collapsed by default** on the lesson detail page once generated — Health +
     Workspace stay above the fold; empty-state message and section-anchor auto-expand
     (`#section-<id>`) both preserved.
  3. **Cooperative Cancel generation** — investigated the real vendored `dbos==2.23.0` source:
     `DBOS.cancel_workflow()` only preempts **async, `preemptible=True`** steps; every step in
     `generation_workflow.py` is synchronous (confirmed `grep -c "async def"` → 0), so it would do
     nothing to an in-flight run. Built cooperative cancellation instead: two new plain boolean
     columns (`cancel_requested`, `was_cancelled` — deliberately not a new value on the native
     Postgres `GenerationRunStatus` enum, following the `review_status` precedent already in the
     same model) checked between existing step boundaries in all three workflows
     (generate/fill-gaps/revise, per-section granularity in revise). New endpoint
     `POST /admin/content/{id}/generation/cancel`, coded 409 (`NO_ACTIVE_GENERATION`) when nothing
     is running. UI shows "Cancelling…" (not instant) and distinguishes "Generation cancelled"
     from "Generation failed" in the banner.
  4. **Explicit success toast** — zero additional backend calls: counts come from
     `lesson`/`draftRevision`/`provenance`, all already loaded. Fires exactly once on the
     *observed* `generating → generated` transition (tracked via a ref), separate component from
     the persistent `DraftReadyBanner`.
  5. **Preview-exit bug — root cause confirmed and fixed.** `previewing` was set `true` entering
     preview but never reset in the plain (non-preview) load branch; "Exit preview" correctly
     reloaded live content but left the amber banner stuck on screen over it. One-line fix.
  6. **Findings now survive their own fix** — `dismissed: Set<string>` (previously suggestions-
     only) now also holds fixed findings' keys; accepting a fix removes it from the drawer AND the
     banner count immediately, no new review run required. `overall_score`/badge stay untouched
     until an explicit re-review — only visibility is optimistic, never the stored score.
  - **Bonus, same investigation:** a 3-phase "Preparing → Writing exercises → Finishing up"
    generation-progress label, zero backend change — but the naive `sections.length === 0` version
    would have silently broken on regeneration (an already-generated lesson has non-empty sections
    the instant "generating" starts). Fixed with a content-signature baseline captured at
    generation start, compared against on every poll tick.
- **DB/schema:** exactly one change — two additive boolean columns
  (`generation_runs.cancel_requested`, `.was_cancelled`), migration `b2c4e6a8d1f3`. **The
  `alembic revision --autogenerate` invocation was discarded and hand-written instead**: the live
  shared dev DB carried another concurrent session's uncommitted schema (subscriptions,
  analytics_events, admin_audit_logs, ~12 more tables not in this session's loaded models), so
  autogenerate proposed DROPPING all of them — exactly the shared-checkout hazard CLAUDE.md warns
  about. Verified via `psql \d generation_runs` that only the intended two columns were added.
- **Regression:** full backend suite, one clean run — **1282 passed, 2 skipped, 0 failed**
  (`test.db`, the SQLite file the suite uses, had gone stale from a prior interrupted run
  mid-session and caused a confusing run of intermittent failures until cleared — recorded and
  corrected in the change's own `tasks.md` rather than left as a wrong diagnosis). New test files:
  `test_lesson_list_research_draft_indicators.py` (3), `test_generation_cancel_cooperative.py` (5).
  `npx tsc --noEmit` clean throughout, after every section.
- **F2, F4, and bulk regeneration confirmed untouched** — nothing in this change reads or writes
  `pool_service.py`, `content_sync.py`, `research_workflow.py`, or any production-authoring gate.
- **✅ Both standing preconditions for bulk research-regeneration are now met**: a verified
  forward promotion path (`harden-forward-content-promotion`) and a reviewer-legible, honest
  per-lesson decision workflow (this change). The owner's own stated sequencing is satisfied —
  next real decision is whether/when to start bulk regeneration itself, a separate call.

#### ✅ CLOSED 2026-08-16 — Lesson detail page: simplify for scanability (UI-only, no logic change)
- **Owner feedback the same day**: the workflow above is now functionally correct, but the page
  itself is "too complicated and text-heavy" — an admin should read a lesson's state (published?
  research-grounded draft? generation succeeded/failed? healthy? what next?) in 3-5 seconds, not
  piece it together from repeated banners and paragraphs. Explicit constraint: **UI/UX
  simplification only** — no change to generation/research/draft-first/publish/health/API logic.
- **What was actually repeated, confirmed by re-reading every component before touching any of
  them:** "research grounded"/"draft not published" appeared in the header badge, a standalone
  `GroundingPanel` paragraph, a persistent `DraftReadyBanner`, AND `Workspace`'s own draft copy —
  four places for one fact. Generation status had its own big colored alert banner duplicating
  the header's badge. Lesson Health's banner led with explanatory prose before the verdict.
- **Consolidation, reusing existing components rather than a parallel UI:**
  1. New `StatusSummary` — one row, 4 compact glance cards (Research / Draft / Generation /
     Health), one line each, no paragraphs. Generation's card grows an inline Cancel/Retry button
     instead of a separate full-width banner elsewhere on the page.
  2. `Workspace` redesigned: the closed/default view is now a compact "AI Draft" (or "Current
     Version") card with the primary actions directly visible — **Review Draft** primary,
     **Compare** / **Discard** secondary — absorbing `DraftReadyBanner` entirely (now deleted).
     Compare renders inline under the card without needing the full accordion open. All
     underlying fetch/compare/publish/discard/history logic is untouched — only the closed-state
     shell and copy changed.
  3. `LessonHealth`'s banner shrunk to `Good · 84%` / `N findings` / `[Review findings]` — the
     findings drawer (SidePanel) and all fix/dismiss/accept logic is byte-for-byte unchanged.
  4. `GroundingPanel` trimmed to ONLY the deep pack metadata (license, trust tier, source,
     degraded warnings, run ids) an admin wants after already knowing the headline — relocated
     into the existing "Advanced / Details" disclosure. Nothing it showed is gone, just moved
     out of the main flow.
  5. Sections and Exercises both collapsed by default now (`Sections · 4`, `Exercises · 10`),
     matching the pattern "Additional Learning"/"Advanced / Details" already used — empty states
     stay visible, and existing deep-link anchors (`#section-<id>`, `#exercises`) auto-expand
     **and** scroll into view (a small robustness fix added while touching this).
  6. Decision row: `Workspace` + `LessonHealth` side by side (stack on mobile) — the only two
     states needing a human REVIEW decision get the fuller card; Research/Generation don't
     duplicate into a second row since their one action already fits inline in `StatusSummary`.
  7. `ResearchAction` and its exact copy/testids **left completely untouched** — real Playwright
     coverage (`admin-research-control.spec.ts`, `admin-research-setup-ia.spec.ts`) hard-asserts
     its testids and phrases (`already generated with research`, `regenerate with research`,
     etc.); confirmed by reading both specs before writing a single line, not after.
- **Verified:** `npx tsc --noEmit` clean throughout; confirmed via the built Docker bundle both
  that every new compact-card string shipped (`AI Draft`, `Current Version`, `research citation`,
  `Review Draft`, the `grounding-inactive-reason` testid) AND that the old verbose paragraphs are
  genuinely gone (`AI wrote a new version…`, `nothing here is permanent`, `A newer, unpublished
  version exists…` — zero matches in the built bundle, not just additively kept). Reasoned through
  every requested state (draft pending, generation failed/cancelled, research-grounded live,
  published/no-draft, health verdict tiers, sections/exercises expansion, mobile stacking) against
  the actual data each component receives — no live-browser pass this session, flagged as the
  one thing still worth a human visual check.
- **Explicitly unchanged, as scoped:** every hook action in `useLesson.ts` (generate, cancel,
  publish, fill-gaps, review, accept-fix, etc.), all backend endpoints/schemas, draft-first
  safety, health scoring, and F2/F4/bulk-regeneration boundaries. This was a presentational pass
  only — no production code (backend) touched at all.
- **⚠️ Superseded by a follow-up, same day:** the owner reviewed this in the real app and found
  the *structure* was better but the *duplication* wasn't actually reduced — Research/Draft/
  Health each still appeared 2-3 times across the 4 glance cards, the decision row, and (for
  Draft specifically) a further nested "Drafts (1)" tab inside `Workspace`. See the entry
  immediately below — `StatusSummary` (this pass's 4-card row) and the 2-column decision grid
  are both GONE in the follow-up, replaced by single-owner facts and a flat, un-nested Draft card.

#### ✅ CLOSED 2026-08-16 — Lesson detail page: second UX pass — remove duplication, not reorganize it
- **Owner feedback**: the previous pass's structure was an improvement, but it was "organizing
  too much information instead of removing/reducing duplication" — Research/Draft/Health each
  still appeared 2-3 times (top glance card + a fuller card + sometimes a further nested one),
  which still read as an internal debugging screen. Explicit instruction: rethink the
  information hierarchy, not spacing/colors; same hard constraint as the first pass — no
  generation/research/draft-first/publish/health/cancellation/API-contract changes.
- **The concrete fix, per duplicated fact — each now has exactly ONE home:**
  1. **"What is live?"** → the header's 3 badges only (Status, Grounding, version). `StatusSummary`
     (the previous pass's 4-card row) is DELETED — it was restating exactly what the header
     badges already said, just in bigger boxes. `LevelBadge`/`GenBadge` also dropped from the
     header (generation status now lives in exactly one place, item 3 below).
  2. **"Is there a new draft?"** → `Workspace` rewritten from a drafts/history TAB SWITCHER
     (itself nested inside an accordion) into ONE flat card — "AI Draft · Not published",
     "Generated N ago", "Changes: …", four buttons (**Review Draft** / Compare / Publish /
     Discard) all visible at once, no nesting. **Publish** is now directly on this card (the
     first pass had buried it inside a `Row` sub-component two clicks in — a real functional
     gap the first pass introduced, fixed here). Version history is a fully separate,
     independently-collapsed section underneath — it no longer shares a tab or a toggle with
     the draft. A never-published lesson shows nothing here at all (drafts aren't a concept
     there yet); a published lesson with nothing pending shows one quiet line, never a card.
  3. **"Is generation running/failed?"** → ONE line, rendered ONLY when there's something to
     report (generating or failed) — a "Generated, all fine" lesson shows nothing here.
     Deliberately carries NO Cancel/Retry button of its own (the header's single primary button
     already is that action) — purely informational, specifically so a failed regenerate
     attempt is never visually merged with an existing draft from an earlier successful run
     (design point 7: **generation attempt ≠ draft state**, verified against the real
     python-basics data found during the earlier read-only investigation — 3 lessons there
     have `generation_status=failed` on their LATEST attempt while still carrying a real,
     valid pending draft from an EARLIER successful one).
  4. **Header collapsed to ONE contextual primary button** (Cancel while generating / Retry
     Generation on failure / Publish for a never-published-but-generated lesson / Generate·
     Regenerate otherwise) **+ a "More" menu** (Improve missing parts, Publish when not
     already primary, Delete) — never two competing calls-to-action. When a draft is waiting,
     the header shows NO primary action at all (Regenerate moves into More) because the real
     next step lives entirely in the Draft card, not the header.
  5. **New "Next step" callout** — deliberately NOT always-on: it only appears for the one
     state that is genuinely ambiguous without it (a draft is waiting), reusing the same
     "Review Draft" language and scrolling to the Draft card. Every other state's action is
     already obvious from its own line (item 3's Retry, the header's Cancel/Publish), so adding
     a permanent "Next step" box there would have reintroduced the exact repetition problem.
  6. **`LessonHealth`** shrunk further — from the first pass's bordered card down to a single
     text row (`Health · Not reviewed` + `[Run review]`, or `Health · Good · 84% · N findings`
     + `[Review findings]`), no card background/border/fixed height at all. Never a large
     empty rectangle (design point 9) — findings drawer/fix/dismiss logic untouched.
  7. **`ResearchAction`** compacted from a padded, 2-paragraph panel to one line + button per
     state — **kept every hard-asserted testid and exact button/phrase string** real Playwright
     specs check (`already generated with research`, `research grounded`, exact button text
     `Research & Generate` / `Regenerate with Research`, the `lesson-research-reason` /
     `-setup-link` testids) — confirmed the required substrings survive by reading
     `unavailableReason()` (untouched, in `research-state.ts`) rather than re-deriving the text.
  8. **`LessonProgress` sidebar deleted outright** (component + its usage) — every one of its
     four rows (content complete, exercises ready, suggestions, publish-readiness) restated a
     fact already shown elsewhere on the redesigned page; the 2-column grid layout collapsed
     back to a single centered column now that there's nothing to put beside it.
- **Verified:** `npx tsc --noEmit` clean throughout; `next lint` clean (only one pre-existing,
  unrelated warning in `IssueReportsPanel.tsx`). Rebuilt the Docker image and confirmed, against
  the one specific compiled chunk for this page: all 5 new compact strings present exactly once
  (`Retry Generation`, `No draft`, `Review the draft before publishing`, `research citation`,
  `Version history`) AND zero occurrences of the deleted `LessonProgress` label and the old
  nested `Drafts (N)` tab text and `ResearchAction`'s old paragraph
  (`This Learning Path has a research pack…`) — genuinely removed, not just superseded in source.
  Reasoned through all 5 states the owner asked for independently (clean published, published +
  research draft, generating, failed, draft ready) against the real data each component receives.
  No live-browser pass this session — same caveat as the first pass, worth a human visual check.
- **One acknowledged, disclosed deviation from the owner's exact wording:** the "usable, not yet
  grounded" research button reads **"Research & Generate"**, not the owner's illustrative
  "[Generate with Research]" — the former is what real e2e specs assert byte-for-byte
  (`toHaveText(/research & generate/i)`); changing it would have broken passing test coverage
  for a copy preference. Flagged rather than silently overridden.
- **Explicitly unchanged, as scoped (same guarantee as the first pass):** every hook action in
  `useLesson.ts`, all backend endpoints/schemas, draft-first safety, health scoring, cancellation
  semantics, and F2/F4/bulk-regeneration boundaries. Presentational only — no backend touched.

#### ✅ CLOSED 2026-08-16 — Lesson detail page: third pass — visual polish, no architecture change
- **Owner confirmed the information architecture from the second pass is right** ("the duplication
  problem is genuinely solved") and asked for a deliberately SMALL follow-up: spacing, hierarchy,
  action clarity only — explicitly not another redesign.
- **A real root cause found, not just a style tweak:** the owner reported all 4 sections showing
  expanded despite "Sections" reading as collapsed. Traced to `SectionCard.tsx` — each card had
  its OWN internal `collapsed` state defaulting to **expanded**, independent of the parent
  "Sections" disclosure. The parent toggle was already correctly collapsed-by-default; opening it
  once still rendered every child card's full markdown body immediately, which is what actually
  produced the screenshot. Fixed by defaulting `SectionCard`'s own `collapsed` to `true` and
  gating its Revise/Edit icon buttons behind `!collapsed` too (a collapsed row is now just a
  label + a status dot, not a row of icon buttons for content you can't see yet) — this is the
  fix for both the reported bug AND the separate "reduce icon density" ask in one change.
- **Everything else, genuinely small:**
  1. Page wrapper's top margin tightened (`mt-6`→`mt-3`) and inter-block spacing tightened
     (`space-y-5`→`space-y-4`) — less dead space under the header without touching its own layout.
  2. `LessonHealth`: "Review findings" and "Review again" no longer equal-weight buttons on one
     row — findings/suggestion counts moved to their own line, "Review again" demoted to a small
     text link under the primary button (only shown once there's a real review to re-run).
  3. `ResearchAction`: both branches (usable/unavailable) now render as ONE bordered row instead
     of loose inline text + a far-right `ml-auto` button — reads as a single control, not two
     disconnected things. The violet fill button (competing with the page's green primary
     actions) became a subtle bordered button with only a small violet icon as the "this is
     research" identity marker — still distinguishable, no longer competing. Every hard-asserted
     e2e testid/phrase kept byte-for-byte (re-verified against `admin-research-control.spec.ts` /
     `admin-research-setup-ia.spec.ts` after editing, not just before).
  4. Header's Generate/Regenerate button gained a small "Standard generation" caption underneath
     it, so it can never be confused with "Research & Generate" lower on the page — same
     underlying actions, just labelled so the two are never ambiguous.
- **Verified:** `npx tsc --noEmit` and `next lint` clean (same one pre-existing, unrelated
  `IssueReportsPanel.tsx` warning as both prior passes). Rebuilt the Docker image and confirmed
  the new strings (`Standard generation`, `Uses this Learning Path…`, `Review again`,
  `Regenerate with Research`) present in the exact compiled chunk for this page.
- **Explicitly unchanged:** the information architecture from the second pass (owner confirmed
  it's right — this pass did not touch which facts live where), all backend logic, and every
  guarantee the first two passes made (draft-first safety, health scoring, cancellation, API
  contracts, F2/F4/bulk-regeneration boundaries untouched).

#### ✅ CLOSED 2026-08-16 — Lesson detail page: fourth pass — 2-column layout, sidebar for ambient status
- **Owner confirmed the architecture is settled** ("the architecture is good") and asked for
  exactly one layout change: a proper 2-column structure to use the horizontal space that sat
  empty next to the single centered column, plus a verification pass over every existing action
  — explicitly not another redesign.
- **Layout:** MAIN column (unchanged content) — Draft/Version history (`Workspace`), the
  draft-only "Next step" callout, Sections, IssueReportsPanel, Exercises, Additional Learning,
  Advanced/Details. SIDEBAR (`lg:sticky lg:top-32`, stacks below main on mobile) — Generation
  status, Health, Research, in that order, each its own bordered card.
- **The one deliberate, disclosed exception to "don't add new information":** Generation status
  moved from a conditionally-rendered line (main flow, only shown while generating/failed) to an
  **always-present** sidebar card, quiet ("No generation in progress" / "Up to date · Last
  attempt: 2 hours ago") when idle. The owner's own instructions distinguish "don't show
  unnecessary generation details in the MAIN CONTENT" from the sidebar being allowed a quiet
  ambient presence — reconciled by making it always-there but minimal, using only already-tracked
  run timestamps (the same data `RunHistory` already shows in full elsewhere), not new backend
  data. Generation/Health/Research each still have exactly one home — only Generation's moved.
  **⚠️ Reverted in the very next entry below** — the owner reviewed it live and judged the idle
  state genuinely unnecessary ("didn't tell the admin what to do"), overriding this pass's own
  reconciliation. Left here as the record of what was tried and why it didn't hold up.
- **Avoided double-nesting:** `LessonHealth` (borderless) got wrapped in a new sidebar card
  container; `ResearchAction` (already self-bordered since the third pass) did NOT — wrapping it
  again would have put one card inside another.
- **Verified:** `npx tsc --noEmit` and `next lint` clean (same one pre-existing, unrelated
  `IssueReportsPanel.tsx` warning as every prior pass). Rebuilt the Docker image and confirmed
  the new sidebar strings (`Generation status`, `No generation in progress`) present in the exact
  compiled chunk for this page.
- **E2E attempted, blocked by a pre-existing environment gap, not this change:** ran the specific
  read-only Playwright specs that assert byte-for-byte on `ResearchAction`'s testids/copy
  (`admin-research-control.spec.ts` 11.2/11.3/11.6, `admin-research-setup-ia.spec.ts` IA3/IA5 —
  deliberately excluding the costly generation-triggering tests in the same files). Both failed
  at the login step: `ADMIN_EMAIL`/`ADMIN_PASSWORD` missing from the repo-root `.env` in the
  format the e2e harness's `adminCredentials()` expects, and `CLAUDE.local.md` (the other
  documented source, per this file's own "Login creds" note) does not exist in this checkout.
  Neither is readable/fixable from here (`.env` is sandboxed from direct reads). Not a regression
  from this change — flagged as a real, separate environment gap worth fixing before the next
  e2e-dependent task, not silently worked around.
- **Explicitly unchanged:** the information architecture, all backend logic, and every guarantee
  the first three passes made.

#### ✅ CLOSED 2026-08-16 — Lesson detail page: fifth pass — Generation status conditional again, then FROZEN
- **Owner approved the 2-column layout** ("layout ka direction sahi lag raha hai") with exactly
  one correction: the always-present idle Generation card ("Up to date · Last attempt: 5 hours
  ago") didn't tell the admin what to do, reverting to the ORIGINAL principle from the second
  pass — **Generation status only when something is happening or needs attention.**
- **Change:** the sidebar's Generation card is wrapped back in `{(generating || failed) && (...)}`
  — an idle/up-to-date lesson now shows NOTHING in the sidebar for Generation, same as the second
  and third passes. Running/Failed states are byte-for-byte unchanged (Cancel/Retry still there).
  Removed the now-dead idle branch and its now-unused `relTime()` helper / `CheckCircle2` /
  `CircleDashed` imports.
- **Verified:** `npx tsc --noEmit` and `next lint` clean (same one pre-existing, unrelated
  `IssueReportsPanel.tsx` warning as every pass). Rebuilt the Docker image and confirmed, in the
  exact compiled chunk: `"No generation in progress"` — **0 occurrences** (genuinely removed);
  `"Generation status"` and the `"Preparing…"` phase text — still present (the running/failed
  states are intact).
- **E2E status unchanged from the fourth pass** — still blocked on the same pre-existing
  `ADMIN_EMAIL`/`ADMIN_PASSWORD` / `CLAUDE.local.md` environment gap, not a regression from any
  UI pass. Owner explicitly did not hold this against the UI work: "E2E login failure ko is UI
  change ki failure mat maanna."
- **✅ UI WORK ON THIS PAGE IS NOW FROZEN, per explicit owner instruction** ("UI ko freeze kar do,
  ab aur pixel-level tweaking mein time waste nahi karna"). Five passes total (2026-08-15 through
  2026-08-16): duplication removed, information architecture settled and owner-confirmed,
  2-column layout adopted, one correction applied. Any FURTHER lesson-detail-page UI work needs a
  fresh, explicit owner request — this is not an invitation to keep polishing opportunistically.
  The one still-open, non-UI item from the fourth pass stands: the e2e credential gap
  (`ADMIN_EMAIL`/`ADMIN_PASSWORD` missing from root `.env`, `CLAUDE.local.md` absent) should be
  fixed before the next e2e-dependent task, independent of this page.

#### 🟡 IN PROGRESS — Content regeneration: 4/7 batch generated, 3 left re-runnable; visuals still deferred
- **2026-08-17, owner override: batch executed** ("stop treating this as a multi-day project,
  do focused fast passes"). The visual-pedagogy hold below was explicitly lifted for this
  batch — research generation and visual integration are independent tracks, not sequenced.
  Ran the real `POST /admin/content/{id}/generate?use_research=true` route (real JWT via a
  throwaway admin, deactivated after use) for all 7 lessons, draft-first (G7 intact, all 7
  already `published`). **Result: 4/7 generated** (Function Arguments, Function Annotations
  and Type Hints, Loop Control, Variable Scope — 4 sections / 10 exercises / 9-10 citations
  each, pending as unpublished drafts). **3/7 failed after two retry passes** (Defining
  Functions, Functions as Values, Organizing Code with Functions) — same known MCQ
  duplicate/anchoring validation gate exhausting its retry budget on one exercise slot;
  sections persisted (4/4) but exercises/citations never wrote, `generation_status=failed`,
  lesson left re-runnable per existing design. Not a new bug — a third retry is a valid next
  step whenever this framework's queue is revisited. Visual integration: still blocked, no new
  investigation (see below). Sources cleanup (noisy nav/footer citations, e.g. "genindex",
  "Report a bug") fixed at the learner-presentation layer only — `frontend/src/lib/
  citation-display.ts` + collapsed chip UI in the lesson viewer and practice page; research
  pipeline/citation storage untouched.
- **✅ MCQ question-stem diversity fixed** (2026-08-17, owner-directed real defect found during
  draft review before publish): all 4 successful drafts showed 8-10/10 exercises sharing one
  templated opening stem (e.g. Loop Control: 10/10 "In the provided code example, what will
  happen if the loop…") — different code/values underneath, but read as one question repeated.
  Root cause: `exercise_planner.plan_exercises()` gave every slot the identical `kind_label`
  with no format signal beyond `objective`, and a short `learning_objectives` list makes several
  slots target the same concept too. Fix, exercise-generation only — no section/research/
  retrieval code touched: a deterministic `COGNITIVE_ANGLES` rotation (8 angles: predict-output,
  spot-the-bug, choose-correct-usage, complete-the-code, compare-behavior, trace-execution,
  reasoning-why, edge-case) assigned per slot INDEX (orthogonal to the objective round-robin, not
  part of `slot_key` — identity contract untouched), each rendered as an explicit "QUESTION
  FORMAT" instruction in the exercise prompt; plus an opening-phrase denylist added to the
  existing anti-repeat block (`_gen_one_valid_slot`'s `avoid` list already stopped literal
  content dupes, said nothing about phrasing). `backend/app/services/exercise_planner.py`,
  `llm_service.py`, `generation_workflow.py`, `content_generation.py`. 111 backend tests green
  (`test_exercise_planner`, `test_exercise_identity_contract`, `test_exercise_cardinality`,
  `test_exercise_reference_prompt`, `test_exercises_p1`, `test_generation_research_grounding`,
  `test_exercise_validators`). **Verified on real output**: rebuilt backend, regenerated the
  same 4 lessons — now 8 distinct question formats across each lesson's 10 exercises (only
  2 slots repeat an angle, unavoidable at 10 slots ÷ 8 angles, and even those differ in
  wording). G7 confirmed intact throughout (`published`/live `exercises` table untouched,
  new content only in drafts). **The 3 failed lessons were deliberately left untouched** this
  round — same fix will be applied to them once the 4 fixed drafts are reviewed/published.
- **✅ 4/4 lessons now generated and verified — batch complete pending admin review/publish**
  (2026-08-18). Reviewing the diversity-fixed drafts in the actual app surfaced two more real
  defects, both root-caused and fixed with the same discipline (diagnose read-only → smallest
  targeted fix → test → verify on real output, never loosen a correct gate):
  - **Exercise answerability/correctness** (`exercise_validators.py`): two new deterministic
    gates — `references_uncontained_code` (a question says "the following code" and shows
    none) and `has_answer_solution_contradiction` (the stored answer disagrees with the
    item's own solution text) — wired into the existing `is_clean_exercise_item` retry gate.
  - **Research-pack query mismatch** (`research_service.py`, `research_workflow.py`):
    `control-structures-and-functions`'s pack contained `github.com/python-control/
    python-control` (a control-*theory* library) because `build_queries()`'s "github official
    repository" query has no real target for a `core_language` path and matched purely on the
    word "control". Fixed at the source using the already-modeled `Framework.path_type` field
    to skip that query for `core_language` paths; pack rebuilt and verified (25 chunks, 100%
    from `docs.python.org/3/tutorial/`, zero unrelated content).
  - **Evidence-anchoring relevance gap, Phase A** (`exercise_validators.py`,
    `exercise_planner.py`, `generation_workflow.py`): even a topically-correct pack couldn't
    anchor a `predict_output`/`trace_execution` question tracing the lesson's OWN worked
    example — different concrete code than the pack's abstract prose, same idea. Added
    `lesson_code_evidence` — a second, ADDITIVE anchor pool sourced from the lesson's own
    fenced code blocks (never full prose — bare keywords still can't anchor anything),
    accepted only for `CODE_GROUNDED_ANGLES` (`predict_output`/`trace_execution`/
    `spot_the_bug`). D4's anti-recall-shape rule is completely unaffected for every other angle.
  - **Zero-option MCQ defect, Phase B** (`llm_service.py`): root-caused via a read-only
    diagnostic (monkeypatched `_run_llm` to capture raw text) — the model itself sometimes
    emits syntactically valid JSON with `"options": []`, intermittent and not slot-specific
    (same slot succeeded on a different sampling). `_safe_json_list`/`_coerce_exercise_items`
    confirmed to pass `options` through untouched — a generation-prompt problem, not a parsing
    one. Fix: an unconditional "OPTIONS CONTRACT" prompt block (2-4 non-empty options, answer
    must be one of them, work out options before finalizing the question) plus tightening the
    literal return-format instruction, which used to say "non-empty ONLY for multiple-choice,
    else []" even for `kind="mcq"` — a live loophole in the schema instruction itself.
  - **Result after both fixes**: Loop Control and Variable Scope regenerated exercises-only
    (sections/citations carried forward unchanged via `save_draft`'s carry-forward semantics)
    — **10/10 on both, zero "0 options" rejections in the entire run**, full verification
    checklist clean (answerability, code-presence, answer-consistency, cardinality, format
    diversity). 293/293 backend tests green throughout every step. G7 intact — all 7 lessons
    still `published`, live tables never touched, new content only in drafts.
  - **Not done, deliberately backlogged**: anchor-hint specificity (currently mixes doc
    filenames/bare keywords with real identifiers — quality polish, not a blocker); the 3
    originally-failed lessons (Defining Functions, Functions as Values, Organizing Code with
    Functions) have NOT been retried with these fixes yet — same proven pattern applies once
    the 4 ready lessons are reviewed and published.
  - **Next action is a human one, not an engineering one**: admin review of all 4 drafts in
    the actual app, then publish.
- **✅ Batch CLOSED — all 7 lessons generated, published, and citation-clean** (2026-08-18).
  - **4 drafts reviewed and published** (Function Arguments, Function Annotations and Type
    Hints, Loop Control, Variable Scope) via the real `publish_draft()` path.
  - **Post-publish audit caught a real live defect the pack fix didn't retroactively cover**:
    all 4 lessons' LIVE citations were still 80-90% `github.com/python-control/python-control`
    (33 of 37 citations across the 4) — set during their FIRST generation, before the research-
    pack fix existed, and never refreshed because the exercises-only regeneration correctly
    carried citations forward unchanged (as instructed at the time). **Fixed with a citation-
    refresh-only operation**: `_serialize(lesson)` captured live sections/exercises verbatim →
    fresh citations retrieved against the now-clean pack (retrieval only, zero LLM calls,
    disabled sources auto-excluded) → new draft with those three pieces → `publish_draft()`
    (the same G7-safe path, never a direct `lesson_citations` write — confirmed no such path
    exists for an already-published lesson by design, since that bypass was the original G7
    bug). Verified via independent MD5 hashes over live sections/exercises, taken before and
    after: byte-for-byte identical on all 4. Citations now 100% `docs.python.org`, zero
    `python-control`, `/provenance` confirms `mode="research"` against the clean, non-disabled
    pack. Confirmed transactional (one session, one commit in `restore_revision` — a failure
    rolls back completely, no half-old/half-new citations possible).
  - **Remaining 3 lessons retried with all of today's fixes already in place** (research
    generation + diversity + missing-code/answer-consistency validators + Phase A anchoring +
    Phase B options contract): Defining Functions and Functions as Values succeeded on the
    FIRST attempt (10/10, 12-13 citations each, 100% `docs.python.org`); Organizing Code with
    Functions needed one retry (same known single-slot cardinality shortfall pattern) and then
    also reached 10/10. All 3 verified clean (no unanswerable/missing-code/answer-mismatch
    findings) and left as unpublished drafts pending the same admin review as the first 4.
  - **All 7 `control-structures-and-functions` lessons are now `generated`**, either published
    with clean citations (4) or sitting as reviewed-clean unpublished drafts (3, pending human
    review/publish — same as the first 4's process). 293/293 backend tests green throughout.
  - **Backlogged, not fixed**: `ContentOut.research_grounded` always returns `False` platform-
    wide — no backing attribute exists on `ContentItem` at all, so Pydantic silently falls back
    to the schema default for every lesson. Pre-existing, unrelated to this batch.
    `/provenance`'s `mode` field is the real, correct signal and was used throughout. Anchor-
    hint specificity (mixes doc filenames/bare keywords with real identifiers) also backlogged,
    non-blocking.

#### ✅ CLOSED 2026-08-18 — control-structures-and-functions: pilot batch, all 7 lessons live
- **Human review found one more real defect the automated gates couldn't catch: topical
  scope-leak.** `mcq.std.06` on Organizing Code with Functions tested classes/`self`/methods —
  a concept this lesson never teaches (it's function-level decomposition/SRP/DRY only), pulled
  in from the research pack's tutorial content on an unrelated topic. None of today's
  deterministic gates check "is this concept actually taught by THIS lesson" — that's a
  judgment call, which is exactly why human review is still the last gate before publish, not
  a redundant step once automated checks pass.
- **Fixed with the smallest possible operation**: the existing single-exercise "revise"
  endpoint (`POST /content/exercises/{id}/revise`) turned out to operate on LIVE `Exercise`
  rows and LIVE `lesson.sections` only — incompatible with a slot that exists solely inside an
  unpublished draft's JSON. Reused its *underlying* function (`llm_service.revise_exercise`)
  directly against the draft's own sections/exercises instead, with an explicit instruction
  naming the exact concepts to avoid (classes/self/methods) and the exact concepts to use
  instead (decomposition/SRP/DRY). Verified independently: sections and the other 9 exercises
  byte-for-byte identical before/after (direct dict comparison), only `mcq.std.06` differs,
  citation_count unchanged (12), 5/5 deterministic checks passed on the replacement
  (answerable, clean-vs-other-9, no missing-code-ref, no answer/solution contradiction, no
  scope-leak regex match) before it was ever written back.
- **All 7 lessons published**: Function Arguments, Function Annotations and Type Hints, Loop
  Control, Variable Scope (published earlier this batch, citations already refreshed) +
  Defining Functions, Functions as Values, Organizing Code with Functions (published this
  step). **Whole-framework check**: all 10 lessons in `control-structures-and-functions`
  (including the 3 pre-existing ones outside this batch) are `published`/`generated`/
  `has_draft=false`/10-10 exercises. `/provenance` confirms `mode="research"` against the
  clean, non-disabled pack for every lesson touched this batch. 293/293 backend tests green
  throughout the entire arc — research discovery fix, Phase A anchoring, Phase B options
  contract, citation refresh, and this final single-exercise revise.
- **This closes the first real research-generation pilot end to end**: generate → diversity
  fix → answerability/answer-consistency validators → research-pack discovery fix → evidence-
  anchoring relevance fix → generation-prompt options-contract fix → citation-refresh recovery
  → human content review → targeted single-exercise correction → publish. Every fix was
  root-caused via a read-only diagnostic before any code changed, verified against real
  output (not just unit tests), and scoped to the smallest safe change — no validator was ever
  loosened to make a number look better. **This is the reference process for scaling research
  generation to the remaining frameworks** (FastAPI, python-basics, react) — not a one-off.
- **Backlog carried forward, unchanged**: `ContentOut.research_grounded` dead field;
  anchor-hint specificity; the mis-tagged-source risk for any OTHER framework's pack (only
  `control-structures-and-functions`'s pack was rebuilt — a fresh pack build for any other
  framework should be spot-checked for the same class of query-collision mismatch before
  trusting it blindly).

#### ✅ CLOSED 2026-08-18/19 — object-oriented-programming: batch 1, all 12 lessons live
- **Pack fixed before any generation, per explicit instruction** ("do NOT start generation
  until verified"): the existing pack had 25 chunks of GitHub-repo-browser-page chrome from
  `IrvKalb`/`PacktPublishing`/`leriomaggio` — legitimately Python-OOP-topic repos, but the
  fetched text was navigation/file-listing HTML, not source or docs. Distinct defect class
  from `control-structures-and-functions`'s wrong-*topic* source: this was right-topic,
  bad-*extraction*. Fixed by surgical chunk deletion (not a rediscovery, which would likely
  re-find the same badly-extracted repos) — 25 rows removed, `chunk_count` corrected to 19,
  re-verified clean before touching generation.
- **All 12 lessons regenerated research-grounded** via the same proven pipeline
  (diversity rotation, missing-code/answerability, answer-consistency, evidence-anchoring,
  options contract, strict validation). 11/12 clean on the first pass; **Special Methods**
  human-reviewed and caught testing `__iter__`/`__next__` (iterator protocol) on
  `mcq.std.04` — a concept this lesson never teaches (it only covers `__init__`, `__str__`,
  `__repr__`, `__len__`, `__add__`). **The single-exercise revise gate then caught a SECOND,
  identical-class defect while fixing the first**: `mcq.std.08` tested the same untaught
  iterator protocol, missed by the initial manual scope-leak scan (which only grepped the
  literal word "generator", present in 04's solution but not 08's). Both fixed together in
  one coordinated operation — replaced with `__len__` (04) and a `__repr__` spot-the-mistake
  question (08), each checked against the other 8 exercises AND against each other for
  duplicates before either was accepted, via `llm_service.revise_exercise()` against the
  draft's own data (same mechanism proven on `control-structures-and-functions`'s Organizing
  Code with Functions fix). Required 3 attempts on 08 alone — 2 blocked by the Redis LLM
  response cache replaying an identical duplicate-options defect on retry (fixed by varying
  the instruction text to bust the cache, scoped to the one-off script, not `llm_service.py`
  itself), 1 clean.
- **All 12 lessons published**, `has_draft=false`, 10/10 exercises, `/provenance` confirms
  `mode="research"` against the clean pack for every one. DB→Pool sync run and verified
  `in_sync` via the real CCSS diff/push API (`content_pool/python/fundamentals/*.json`
  updated, uncommitted). `python-basics` and `control-structures-and-functions` untouched
  throughout, per standing instruction.

#### ✅ CLOSED 2026-08-20 — error-handling-and-debugging: batch 2, all 8 lessons live
- **New research pack found contaminated before generation started** (per instruction:
  "verify the pack before generation, reject irrelevant/malformed sources") — of 2 admitted
  sources / 17 chunks, 14 (82%) came from `docs.python.org/3/c-api/exceptions.html`: the
  CPython C-extension API reference (`PyErr_SetString`, `PyObject*`, "Part of the Stable
  ABI"), written for people embedding/extending the interpreter in C — not for any Python-
  learner lesson. A third distinct defect class from the two found in earlier batches:
  real host, real licence (PSF-2.0), right site, wrong *audience* — so neither the licence
  gate nor the trust-tier gate would ever have caught it, and it out-ranked
  `docs.python.org/3/tutorial/errors.html` (the actual intended teaching page) in search.
- **Fixed at the registry level, not just this one pack**: `source_registry.py` gained a
  path-scoped pre-gate exclusion (`_BLOCKED_PATH_PREFIXES`, `REASON_WRONG_AUDIENCE`) —
  `docs.python.org`'s `/c-api/` tree is rejected by URL alone, before the licence gate would
  otherwise admit it, while the rest of the host (tutorial/library/reference) is untouched.
  Durable fix: protects every current and future Python path's pack, not a one-off deletion.
  2 new tests in `test_source_registry.py`; 98/98 passed (`test_source_registry.py` +
  `test_research_service.py` + `test_research_grounding_p1.py`).
  `docker compose build backend` + `up -d --no-deps backend`, confirmed shipped via
  `grep -c REASON_WRONG_AUDIENCE` on the running container before rebuilding the pack.
- **Pack rebuilt** (old pack disabled via the real `/research/packs/{id}/disable` endpoint,
  then a fresh `POST /admin/frameworks/{id}/research` run — persist-once only reuses an
  existing pack while it's `ready` and non-disabled, so disabling first was required for an
  actual rebuild rather than a no-op reuse). **Result is clean and better-targeted than
  before**: with the C-API page now pre-gate-rejected, the SAME two queries surfaced
  `docs.python.org/3/tutorial/errors.html` instead (11 chunks — try/except/finally, raise,
  custom exception classes, exception chaining, syntax vs. runtime errors, exactly on
  topic) + `docs.python.org/3/library/pdb.html` (3 chunks, debugger commands) — 2 sources,
  14 chunks, both official docs.python.org, sampled and confirmed clean prose (no chrome,
  no boilerplate).
- **All 8 lessons generated research-grounded** (`use_research=true`, serial per
  `GENERATION_CONCURRENCY=1`; 1 lesson needed a retry — the known single-slot retry-budget
  pattern, not a new bug). Deterministic checklist passed 8/8 (4/4 sections, 10/10 exercises,
  no duplicate slot_keys, no unanswerable/missing-code/answer-contradiction/duplicate
  findings, every citation across all 8 traced to the clean pack).
- **Human scope-alignment review found real defects in 2 of 8** — the class no deterministic
  gate catches ("is this concept actually taught by THIS lesson"):
  - **Debugging with Print Statements and the logging Module**: 2 of 10 exercises
    (`mcq.std.03`, `.07`) tested `pdb` commands/breakpoints — this lesson teaches only
    print()/logging, `pdb` is the separate "Interactive Debugging with pdb" lesson. Fixed via
    the proven single-exercise-revise mechanism (both slots coordinated, checked against the
    other 8 and each other), replaced with `logging.basicConfig` level semantics and a
    print()-formatting question.
  - **Handling Multiple Exception Types and Using else/finally**: **7 of 10** exercises
    (`.00,.02,.03,.05,.06,.08,.09`) tested `ExceptionGroup`/`except*` (Python 3.11+, the
    separate "Raising Exceptions and Exception Chaining" lesson's subject) — this lesson's
    sections teach only classic per-type `except`/`else`/`finally`. Too large a fraction to
    patch slot-by-slot, so **regenerated exercises-only**: reused the real pipeline functions
    (`_plan_exercises_step`, `_gen_one_valid_slot`, `_fill_missing_exercise_slots_or_fail`,
    `_review_exercises_step`) with NO fresh research retrieval — each slot grounded in the
    lesson's own already-generated sections instead, sections/citations carried forward
    byte-for-byte (verified via direct comparison).
  - **Post-regeneration review found 2 MORE defects independent of scope-leak** — real
    Python-execution errors the deterministic gates can't see (they only check internal
    self-consistency, not actual behavior): `mcq.std.01`'s code put `else` *after* `finally`,
    which is an actual `SyntaxError` (confirmed via `compile()`), not the "silently skipped at
    runtime" behavior its answer claimed; `mcq.std.09` called a *correct*, idiomatic
    except-ordering pattern "wrong" (the flagged handler WOULD run for any non-`ValueError`
    exception). Both fixed via single-exercise revise, each replacement checked by directly
    **running** the resulting code, not just the deterministic gates.
  - **Then 2 borderline "multiple defensible options" questions tightened on request**
    (`.02`, `.04`) — each had a second option that was also technically true, just less
    complete, so neither was genuinely single-answer. Took 3 rounds: two attempts reshuffled
    the same ambiguity (a distractor that happened to *also* satisfy the stated criterion for
    the specific literal input shown) before a fully execution-verified redesign (every wrong
    option asserts something now confirmed FALSE, not merely incomplete) closed it.
- **Root fix, not a one-off**: the pack contamination (14/17 chunks from
  `docs.python.org/3/c-api/exceptions.html`, the CPython C-extension reference — real host,
  real licence, right site, wrong *audience*) was fixed at the registry level
  (`source_registry.py`'s path-scoped `_BLOCKED_PATH_PREFIXES`/`REASON_WRONG_AUDIENCE`),
  protecting every current and future Python pack, not just this one. 98/98 tests green
  throughout.
- **All 8 lessons published** via the real `publish-draft` path, `has_draft=false`, 10/10
  exercises confirmed on the LIVE `exercises` table, `/provenance` confirms `mode="research"`
  against the clean pack (100% citations research-method) for every one. DB→Pool sync run and
  independently re-diffed `in_sync` (62/62 in `python/fundamentals`, 0 diverged/db_ahead/
  pool_ahead/unmanaged) via the real CCSS diff/push API — only `content_pool/python/
  fundamentals/{manifest,sections,exercises}.json` touched, uncommitted. `python-basics`,
  `control-structures-and-functions`, and `object-oriented-programming` untouched throughout.
  Temp admin account deactivated at batch close.

#### ⏸️ PAUSED (deliberate) 2026-08-20 — owner milestone: Python curriculum quality arc closed, further batches on hold
- **Owner-declared milestone, not an engineering stopping point**: "Python ka main curriculum
  genuinely done hai." Four Python Fundamentals paths have now been through the full arc this
  session — research-grounded regeneration → human scope/correctness review → targeted fixes
  → publish → DB→Pool sync → independent re-verification: **Python Basics** (9 lessons),
  **Control Structures and Functions** (10), **Object-Oriented Programming** (12), **Error
  Handling and Debugging** (8) — 39 lessons total, all `published`/`has_draft=false`/10-10
  exercises/`mode="research"`/`in_sync`.
- **Explicit owner decision: STOP starting new batches without a fresh readiness check.** The
  proven pipeline (read-only check → research pack quality → existing generation/drafts →
  smallest safe batch → generate → review → publish → sync) stays the reference process for
  whenever work resumes — this is a pause, not an abandonment of the discipline.
- **What's deliberately NOT touched by this arc, for accuracy**: 3 more real paths exist under
  Python Fundamentals — **Best Practices and Code Review** (8 lessons), **File Input/Output
  and Persistence** (8), **Modules and Packages** (7) — all already `published` from the
  earlier July bulk-generation pass, but NOT re-verified against the research-grounded
  pipeline or this session's scope-leak/correctness review discipline. They are not assumed
  clean; they are simply out of scope until picked up. (Six `zz-*` framework rows under this
  domain are pre-existing parity-test scaffolding with 0 lessons — not real content, ignore.)
  FastAPI and React are untouched, per standing instruction, for the same reason.
- **Next action is explicitly a PRODUCT one, not an engineering one**: use the platform as a
  real learner (the UI polish — compact Key Points, collapsed-by-default long code blocks —
  already shipped for exactly this). Resume framework/domain batches only when either (a) real
  learner usage surfaces a concrete problem, or (b) the owner explicitly restarts the batch
  process for a specific target.

#### ✅ CLOSED 2026-08-20/21 — CCSS: publish now auto-syncs DB → Pool for that one lesson
- **Root cause found via the owner-surfaced Sync Status screenshot**: `publish_content()`
  (first-ever publish) and `publish_lesson_draft()` (draft → live, G7 path) both commit new
  live content but never touch the canonical pool — pool sync only ever ran through the
  separate, manual `/admin/sync/push` route. Every publish became a `db_ahead`/`diverged` row
  until someone opened Sync Status and pushed by hand; the screenshot's "27 pending" was this
  compounding across every publish since the pool was last touched by hand.
- **Read-only diagnosis first, approved before any code changed** (owner-required gate): traced
  both publish call sites, confirmed `content_sync.apply_push`/`verify_scope` already do exactly
  "push only these lesson keys, then verify", confirmed the ONLY gap was resolving
  `(tech/domain, path/lesson)` from a `lesson_id`, and confirmed **no new "pending" state/DB
  column was needed at all** — `GET /admin/sync/diff` already computes `db_ahead`/`diverged` on
  demand from live hashes, so a failed auto-sync just needs to fall through to that existing
  signal to stay retryable. Also confirmed via grep that `pool_service.import_content_pool`
  (the PULL/import direction) is the only other writer of `status=published`, and must NOT
  trigger a push-back — excluded by construction (only the two publish routes call the hook).
- **Implementation**: `content_sync.scope_and_key_for_lesson()` (new, resolves the chain,
  returns `None` — never raises — for anything unresolvable) + `admin.py`'s
  `_auto_sync_published_lesson()` (no-ops outside `CONTENT_AUTHORING_ENV`; calls the EXISTING
  `apply_push`/`verify_scope`/`record_sync_run` for exactly one lesson; never raises into the
  publish response). Wired into both publish routes, called after their own commit.
- **Real finding from testing, fixed before merge**: the first draft called `db.rollback()` in
  the failure branch (copying `_record_sync_history`'s pattern), but `apply_push`'s internals
  never call `db.add()`/`db.commit()` — they only read the DB and write pool files. Calling
  `rollback()` on a session with nothing to roll back triggered `ObjectDeletedError` on the
  caller's next query in one test. Removed; documented why.
- **Tests** (`test_publish_pool_autosync.py`, 11/11): all six required scenarios — draft never
  touches the pool, publish auto-updates it, DB↔pool converge to `in_sync`, an unrelated lesson
  stays byte-identical, a forced sync failure leaves the publish committed and the lesson
  retryable (not rolled back), the manual Review & Sync still recovers afterward — plus
  `scope_and_key_for_lesson` resolution/`None`-safety, a production-safety no-op test, and two
  full HTTP round-trips through the real `/publish` and `/publish-draft` routes with real auth.
  Full suite showed 338 unrelated failures from a concurrent session's shared-SQLite-file
  contamination (documented hazard) — confirmed non-regressions by re-running every affected
  file in isolation (100% pass) and confirming none reference the changed code at all.
- **The pre-existing 27-pending backlog cleaned deliberately, not blindly**: read-only diff +
  direct DB-vs-pool content comparison (not just hashes) on every diverged item before touching
  anything. **26 of 27 were genuinely safe** — 20 `javascript/core` lessons with no pool
  manifest at all (first-time canonicalization, nothing to lose), 5 `javascript-basics` lessons
  where sections/exercises were byte-identical and only `order_index` differed (a `status=draft`
  leftover acceptance-test lesson occupying position 1 had shifted them), and 1 `react` lesson
  with a cosmetic question-wording difference. **1 was NOT pushed**: `working-with-data/arrays`
  had two exercises (`mcq.std.06`, `.07`) where the DB side was independently confirmed, against
  the real `references_uncontained_code` validator, to be a REGRESSED, broken version ("what
  will the code output" with no code shown) while the pool held the clean one — pushing would
  have silently destroyed working content and shipped two known-defective exercises. Pushed the
  26 in 3 scoped calls, held `arrays` back, verified `171 in_sync / 0 pending` with the 1
  divergence being exactly and only the excluded lesson.
- **`arrays` repaired as its own tiny task, then used as the auto-sync's first live proof**:
  restored `mcq.std.06`/`.07` to the pool's already-known-good content (not a fresh LLM
  generation — the correct content already existed) via draft → the real `publish-draft`
  route. The auto-sync fired for real and converged the lesson to `in_sync` with **zero manual
  push** — the first live, non-test confirmation the feature works. **Final state: 172
  in_sync, 0 pool_ahead, 0 db_ahead, 0 unmanaged, 0 diverged**, platform-wide.
- Generation, research, UI, and all other existing content untouched throughout. No commits.

#### ⏸️ SUPERSEDED CONTEXT — original batch triage (2026-08-17, pre-override)
- **2026-08-17, read-only checkpoint across the 4 research-pack-ready frameworks** (FastAPI,
  python-basics, control-structures-and-functions, react — the only ones with a `ready`,
  non-disabled research pack): found the landscape was NOT the clean slate assumed —
  **FastAPI**: all 6 lessons already had a pending draft. **python-basics**: all 9 had pending
  drafts, 3 with `generation_status=failed` and a retry attempt finished that same day —
  live/recent activity, left alone entirely. **control-structures-and-functions**: 3 lessons
  already research-grounded + published + no draft (from an earlier read-only investigation
  this session), 7 genuinely untouched. **react**: pack ready but zero lessons exist under it.
- **✅ FastAPI drafts triaged and discarded** (owner-approved): all 6 drafts were dated
  2026-08-12/13, **5 of 6 predate G7** (citations column `NULL` — "not recorded", not "zero"),
  and every lesson showed 2-9 repeated generation attempts clustered in a few hours the same
  day — read as leftover iteration artifacts from the density/prompt-tuning work closed out
  2026-08-14, not deliberate pending work. Discarded via the real `discard_draft()` service
  function (same code path `DELETE .../revisions/{id}/draft` uses), not a raw SQL delete.
  Verified after: all 6 lessons still `published`/`generated`/`research_grounded`, `has_draft`
  now `false` on every one — live content confirmed untouched.
- **python-basics: deliberately left alone**, per its own recent-activity signal above.
- **control-structures-and-functions's 7 clean lessons remain the confirmed, uncontested
  candidate** for the first real research-regeneration batch (Loop Control, Defining Functions,
  Function Arguments, Function Annotations and Type Hints, Variable Scope, Functions as Values,
  Organizing Code with Functions) — re-verified unchanged as of this checkpoint.
- **⏸️ Batch execution blocked, not by drafts anymore, but by a pedagogy decision**: read-only
  investigation (2026-08-17, no code/generation) found the AI generator has zero awareness of
  the Lesson Visual System (7 working `visual:<kind>` renderer kinds, 6 already used in real
  hand-authored content) — see **[`backlog.md` item 8](backlog.md)** for the full finding and
  why it's a product/pedagogy decision, not an engineering task. **Do not start the 7-lesson
  batch until that decision is made** — if it's meant to establish the final generation-quality
  baseline and visual awareness is added afterward, all 7 would need regenerating again.
- **Nothing generated, nothing published, no backend changed** in this checkpoint or the LVS
  investigation — both are read-only/data-cleanup only.

#### ✅ CLOSED 2026-08-04 — P0 Learner Initialization: Track-specific roadmap cache validation
- **Implementation commit:** `28862e5` (`fix(roadmap): validate cached roadmaps by track`), hardened
  by `a1e3fa3` (`fix(roadmap): harden track-slug matching + verify P0 acceptance test`) — brought
  `_first_published_in_technology`'s slug match (the resume-position path) in line with the
  case/whitespace-insensitive match `_published_paths_for_track` already had.
- **Reason:** LLM-generated roadmap payloads without `lesson_id` could bypass technology
  validation, letting a stale JavaScript roadmap survive after the learner switched to Python.
- **Solution:** Roadmap payloads now store `_track_slug` metadata and validate it before serving
  cached roadmap data; changing `learning_track` clears stale `roadmap_data`.
- **Runtime evidence:** backend pytest `test_learner_initialization_pipeline.py` +
  `test_roadmap_paths.py`, 5/5 passed against the rebuilt local stack.
- **Browser evidence:** `frontend/e2e/p0-track-acceptance.spec.ts` (itself repaired this pass — see
  commit `a1e3fa3` for why the original version couldn't pass), Python → JavaScript → Python,
  Profile/Dashboard/Roadmap/Lesson surfaces, both `desktop` and `mobile` Playwright projects, 3/3
  phases each, against a locally rebuilt Docker stack (backend `git_commit=1614f40` health-gated).
- **Production evidence:** CI run `30902457262` green → CD run `30903321204` succeeded → live
  browser pass against `https://praxis924.com` with a throwaway verification account: Python
  selected → `/roadmap` shows Python/FastAPI content, zero JavaScript mentions → switched to
  JavaScript → `/roadmap` immediately shows JavaScript/React content, zero stale Python bleed-
  through → switched back to Python → `/roadmap` correctly reverts, matching the original Python
  roadmap exactly (110 remaining tasks). No cross-track staleness observed anywhere in the chain.

#### ✅ CLOSED 2026-08-04 — BUG (P0): Lesson Mobile Layout Regression
- **Root cause:** `frontend/src/domains/mentor/components/lucy-shell.tsx` set the `--lucy-lane` CSS variable (an
  80px right-hand padding reserved for the floating "Ask Lucy" button's DESKTOP lane) unconditionally
  on every learner surface, with no viewport-width gate. On mobile this squeezed the entire lesson
  reading column (headings, prose, code blocks, tables, Discussion) into ~74% of a 375px screen,
  leaving a permanent blank 80px strip down the right edge — on every learner surface, not just the
  lesson viewer. Root-caused via a live production browser inspection at 375px, then confirmed
  directly in code against the design intent already documented in `globals.css`'s `.lucy-anchor`
  (which correctly branches at `min-width: 768px` for the button's OWN position — the two
  `paddingRight`/`paddingBottom` CONSUMERS of the variable, in `(dashboard)/layout.tsx` and
  `practice/[lessonId]/page.tsx`, never got the same gate).
- **Fix (commit `29cef7e`):** `LucyShell`'s effect now checks
  `window.matchMedia("(min-width: 768px)")` and only emits a nonzero `--lucy-lane` at 768px+,
  while `--lucy-lane-bottom` (the phone-appropriate bottom clearance) is only nonzero below 768px.
  Fixing it at the source (rather than gating each consumer) fixes both `(dashboard)/layout.tsx`
  and `practice/[lessonId]/page.tsx` simultaneously, since both are pure CSS-var consumers.
- **Acceptance Criteria:**
  - [x] Lesson fully usable on 375px+ viewports
  - [x] No layout overflow or clipped containers
  - [x] No broken spacing or misaligned action bars
  - [x] Code / editor / lesson content clean and readable
  - [x] Lucy presence non-interfering and correctly anchored
  - [x] Same experience quality as desktop (desktop's 80px lane reservation confirmed unaffected)
- **Runtime evidence:** `npx tsc --noEmit` clean; Docker rebuild (`docker compose up -d --build
  backend frontend`) healthy.
- **Browser evidence (local):** 375px + 1280px passes against the rebuilt local stack —
  `document.documentElement.scrollWidth === window.innerWidth` (no overflow), `main`
  `padding-right` = 16px on mobile (was 80px) / 80px on desktop (unchanged), content fills the
  screen edge-to-edge, Ask Lucy button renders correctly via `--lucy-lane-bottom`.
- **Production evidence:** deployed bundle grepped directly (`app/layout-*.js` on
  `https://praxis924.com` contains `matchMedia`, `min-width: 768px`, `lucy-lane-bottom` — not a
  stale-container false pass), then a live 375px browser pass on a real published lesson: no
  horizontal overflow, `main` padding-right = 16px, content edge-to-edge, Ask Lucy button correctly
  positioned; 1280px pass on the same URL confirms the desktop 80px lane is untouched.
- **Non-blocking follow-up noted, not fixed this pass:** the Ask Lucy button can visually overlap a
  line of lesson text at certain mobile scroll positions (minor, pre-existing FAB behavior, not part
  of this regression).

#### ✅ CLOSED 2026-08-04 — Onboarding could never reach `ready` after a real roadmap was built
- **How this was found:** first surfaced as an "ancillary, non-blocking" note in this same session's
  initial P0-closure pass, on a freshly registered verification account — under-scoped at the time as
  "UI desync." The owner reproduced it independently on the local stack (`127.0.0.1:3000/onboarding`,
  screenshot evidence: "Your answers are saved. I couldn't finish building your plan yet.") and
  correctly rejected the "Learner Initialization P0 — verified end-to-end" framing on that basis: a
  learner who cannot complete onboarding is a core-journey defect regardless of which tracked ticket
  it files under. That push-back is why this got root-caused and fixed same-session instead of
  drifting into a backlog item.
- **Root cause:** `onboarding_state.has_roadmap()` (`backend/app/services/onboarding_state.py`)
  checked `isinstance(weeks, list)` on the raw parsed `roadmap_data` JSON. `roadmap.py` has persisted
  `roadmap_data` as an envelope (`{"_track_slug": ..., "weeks": [...]}`) since the Learner
  Initialization P0's own fix (`28862e5`) — a dict, not a list — so `has_roadmap()` silently returned
  `False` for every roadmap generated after that fix shipped, no matter how many times a learner
  retried. The onboarding wizard's `POST /roadmap/generate` genuinely succeeded and saved a real
  roadmap every time; the re-fetch that decides whether to show the completion screen was checking
  the wrong shape.
- **Why the existing tests didn't catch it:** `test_ready_requires_a_real_roadmap` hand-set the OLD
  bare-list format directly rather than going through `roadmap.py`'s real write path, so it kept
  passing after that path moved to the envelope. `test_learner_initialization_pipeline.py` exercised
  the real `_build_and_save_roadmap()` write path but never re-checked `onboarding_state.derive()`
  afterward — exactly the check that would have caught this. Both gaps are closed (commit `992f3c9`):
  `has_roadmap()` now unwraps the envelope, a new test pins the envelope shape explicitly, and the
  pipeline test now asserts `state == "ready"` right after roadmap generation.
- **Runtime evidence:** 21/21 backend tests green (`test_onboarding_state.py`,
  `test_learner_initialization_pipeline.py`, `test_roadmap_paths.py`).
- **Browser evidence (local):** full onboarding wizard driven end-to-end through the real UI —
  register → answer every question → finish → lands on the genuine completion screen (not the
  failure screen) with a real roadmap on `/roadmap`; "Redo onboarding" from `/profile` reopens
  cleanly.
- **Production evidence:** CI run `30906576959` green → CD run `30907459190` succeeded → live pass
  on `https://praxis924.com` with a throwaway account, full network trace captured: `POST
  /roadmap/generate` → 200 with a real 30+ week payload, the immediate `GET /users/me` re-fetch
  returns `onboarding_state: {"state":"ready",...}`, the completion screen renders (not the failure
  screen), `/roadmap` shows real content, "Redo onboarding" reopens cleanly.

---

---

## 2. The phase model (one glance)

```
DONE ──────────────►  NOW ──────────────────────────────────►  BETA GATE ──►  POST-BETA ──►  FUTURE
Foundation           Phase 1 completion                        open to           Mentor        Phase 2/3
(identity, auth,     ┌─ Gate 0  Content Hierarchy V2           real beta         Engine        (billing,
 admin authoring,    ├─ Gate 1  AI quality gate + taxonomy     learners          (frozen,      multi-tenant,
 AI generation,      ├─ Gate 2  v2 curriculum generation                         unfreeze      adaptive,
 RAG, Lucy, PWA,     ├─ Gate 3  Security & prod hardening                        after beta)   career mentor)
 messaging)          └─ Gate 4  Beta launch checklist
```

- **Phase 0 / Foundation — ✅ done.** See [`product/roadmap-and-sprints.md` §1](product/roadmap-and-sprints.md).
- **Phase 1 completion — 🔶 in progress.** Gates 0–4 below. This is the current focus.
- **Post-beta — 🧊 frozen.** The Learner Intelligence & Mentor Engine is designed and **architecture-frozen**; it unfreezes only after the beta gate (§6).
- **Future — 🔮 not scheduled.** Phase 2/3 additions (§7).

---

## 3. Road to Beta (ordered — this is the critical path)

The gates are **sequenced**: the order is the priority order from [`backlog.md` item 0](backlog.md).
Do them roughly top-to-bottom; Gate 3 (security) can run partly in parallel but **must** be closed
before Gate 4.

### Gate 0 — Content Hierarchy V2  · Risk: High · Beta-blocking: **Yes**
Re-parent the content model onto a **Domain** layer above Framework (`Technology → Domain →
Framework → Lesson`). **Reconciled 2026-07-24 — the old "in progress on `feat/content-domain-hierarchy`"
was STALE (branch merged).** Backend V2 is **DONE, merged to `main`, frozen (tag
`v2-content-architecture`), and LIVE in prod** (Python Fundamentals runs on it).
- [x] **Phase 1 (design) + Phase 2 (backend) — COMPLETE + code-verified 2026-07-24.** Includes the
  CONTRACT migration (dropped `technology_id`, `domain_id` NOT NULL, CI guard), and the previously-
  unchecked tail (2.8 analytics/roadmap joins, 2.9 domain test suites incl. R5 move-subtree, 2.10
  `reset_content`) all confirmed present in code.
- [~] **Phase 3 — Frontend: admin DONE, learner browse OPEN** (code-verified 2026-07-24). Admin domain
  tree + drag-drop, breadcrumb, picker, `admin-service` all done; **learner domain browse (3.4) not done**
  (`content-service.ts` + `/learn` have zero domain refs, no `/domains/` routes) — ~~deferrable while
  Python is single-domain under `Core`~~ **deferral EXPIRED 2026-07-25** (Fundamentals + FastAPI +
  React all live). Item 3.4 is now **subsumed by Gate LX** below — track it there.
- [~] **Phase 4 — RESHAPED & largely built.** The auto-`generate_domains` design was replaced by a
  **propose-not-write curriculum planner** (`curriculum_planner.py` + `vocabulary.py` → `admin.py` API +
  `curriculum_validators.py` → `CurriculumPlannerModal`); caller-switch done. `tasks.md` 4.1–4.4 is
  obsolete. **The real open item = curriculum-generation _stability across technologies_** (Python done,
  FastAPI next) — which is also Gate 2 *and* the last Mentor OS freeze condition.
- [ ] **Phase 5 — Content pool V2** — import worked for Python Fundamentals; V2 `domain.json` format +
  round-trip + docs **unverified this pass**.
- **Mentor OS impact:** the schema this blocked is now frozen → Spec 1's `framework_id` skill scope is
  **VERIFIED**; Mentor OS's remaining gate is curriculum stability + beta, not the hierarchy schema.
- **Why first:** the Mentor Engine's event schema references this hierarchy; building anything on top of an unstable hierarchy guarantees rework. See [`product/mentor-engine-vision.md`](product/mentor-engine-vision.md).
- **Detail:** the `feat/content-domain-hierarchy` branch history + any OpenSpec change for it.

### Gate 1 — AI content quality gate + taxonomy validation  · Risk: High · Beta-blocking: **Yes**
Today a generated lesson can be **published with no independent quality check**, and admins can
mis-file a framework as a top-level technology. This is the single most important product build.
- [ ] Deterministic lesson validators (structure/coverage checks, no LLM)
- [ ] `LessonReviewRun` model + migration; `GenerationRun.review_status`
- [ ] `llm_service.review_lesson` with `prompt_version` / `review_model` / `review_provider` metadata
- [ ] Admin review-run endpoints + `LessonQualityPanel` (review history + quality badge)
- [ ] `taxonomy_entries` table + lookup-first classifier + `classify_technology` endpoint
- [ ] Wire taxonomy check into the create-Technology UI (warn / nest-as-framework)
- [ ] `generate-all` skips review by default; single-lesson generation can run it
- **Detail / approved plan:** [`plans/ai-content-qa-and-taxonomy-check.md`](plans/ai-content-qa-and-taxonomy-check.md). Tracked as [`project-status.md` §12 Sprint 1](project-status.md).
- [x] **Deterministic exercise validators + exercise answer review (2026-07-24).** The MCQ planner
  is still basic and MCQ-only, but exercises are no longer the one ungated stage: `services/
  exercise_validators.py` rejects duplicate/equivalent options, unparseable-Python options and
  near-duplicate questions at zero token cost, and `llm_service.review_exercises` audits answer
  correctness once per lesson, regenerating flagged slots. Both run inside generation *and* in the
  review layer. Found by the FastAPI Path 1 batch review, which caught **13 deterministic defects**
  plus factually wrong answer keys in shipped content — sections had a scored review loop from day
  one, exercises had none. Repair tool: `app.scripts.regenerate_flagged_slots` (update-only, never
  deletes, preserves `slot_key` identity). Tracked in
  [`curriculum/generator-improvements-backlog.md`](curriculum/generator-improvements-backlog.md) (B6, B7).
- **Grounding quality is tracked separately in [§6.6](#66-research-augmented-generation-phase-1--arc-open--last-reconciled-2026-08-11).**
  This gate is about *reviewing* what was generated; §6.6 is about what the generator was given to
  work from — a dataset-less path grounds four sections and ten MCQs in a ~200-character seed.
  Related, but NOT beta-blocking (`RESEARCH_ENABLED` defaults to false), so it is deliberately not
  a checkbox here.
- **Exercise-quality note:** measurement validity (memorized vs understood) is a hard, deferred
  problem — see [`backlog.md` item 0](backlog.md). Seven generator-quality observations (section
  overlap, `pip` vs `uv`, recall-heavy MCQs, …) are batched, not yet acted on, in the same backlog.

### Gate 2 — Generate the v2 curriculum  · Risk: Medium · Beta-blocking: **Yes**
Production is an empty baseline. Generate a **high-quality Python curriculum** on the v2 hierarchy,
reviewed for quality (depends on Gate 1's review being available to trust it).
- [~] Generate the initial Python curriculum on the v2 hierarchy
  - [x] **Python Fundamentals — ALL FOUR LAYERS FROZEN (2026-07-22/23), captured to the canonical
    content pool.** The single source of truth is now
    [`content_pool/python/fundamentals/`](../content_pool/python/fundamentals/) — faithful,
    lossless, slug-keyed JSON (manifest / learning-paths / lessons / sections / exercises), the DB
    a projection of it ([ADR 0015](decisions/0015-content-pool-is-the-canonical-faithful-curriculum-store.md)).
    The interim per-layer files under `docs/curriculum/` were removed (no duplication).
  - [x] **Lessons layer (2026-07-22).** 62 lesson plans across the 7 capability-named paths,
    human-reviewed, applied as drafts ([ADR 0012](decisions/0012-approved-curriculum-is-source-of-truth-regeneration-is-exploratory.md)).
    22 stale lessons from the old syllabus run were soft-deleted first (they carried the exact
    boundary violations the planner work removed, e.g. "Introduction to Database Basics" under
    File I/O). Taxonomy is frozen: the earlier "path names are too broad" hypothesis was tested
    and **rejected** — the overlap was model capability, not curriculum design.
  - [x] **Sections + Exercises layers for Python Fundamentals — FROZEN (2026-07-23).** Per
    [ADR 0013](decisions/0013-coverage-principle-four-section-rubric-is-a-pinned-contract.md)
    this was **coverage mapping, not section planning** — the 4-section rubric is pinned. The one
    remaining `[ ]` below is a deliberately deferred quality idea, **not** unfinished work on this
    layer — it does not hold the freeze open.
    - [x] **Machinery built and validated on the golden sample** (Function Annotations):
      exclusions are first-class (`PlannedLesson.exclusions` → `raw_content` → parsed into a hard
      directive on the DBOS generate/improve paths), a **sections-only** generation mode
      (`generate-all?sections_only=true`) defers exercises to their own milestone, and
      `services/exclusion_check.py` classifies each excluded-term hit TEACHING/INCIDENTAL/
      DEFINITIONAL/BOUNDARY_ACK (semantic, not grep — ADR 0013 clause 4). Golden sample passes
      coverage + zero teaching-violations.
    - [x] **All 62 lessons' sections generated (2026-07-23).** 248 sections (62×4), 0 failures, on a
      paid **OpenAI `gpt-4o-mini`** provider added as first-priority in the failover chain — the
      free tiers could not sustain the burst (cooldown cascade). Full automated review clean:
      structure 62×4 correct, 0 semantic exclusion violations, avg score 8.89 (min 8, none <7).
      Generated incrementally per Phase 3 (1 → 5 → 51) with review at each gate. ~$0.30 of spend.
    - [x] **Sections layer FROZEN (2026-07-23).** Spot-checked content across basic→professional
      (Getting Started, Classes and Objects, Architectural Principles) — accurate, correctly-scoped,
      consistent voice. 248 sections in the content pool (`sections.json`).
    - [x] **Exercises layer FROZEN (2026-07-23).** 619 MCQs (61 lessons ×10, one ×9). Guaranteed
      bars: 0 exact duplicates, 0 invalid, valid MCQs with distractors + solutions, spot-checked
      basic→advanced. In the content pool (`exercises.json`, with slot_key + solution). The incremental gate
      caught a 7-part defect chain — anti-repeat, no-cache-for-exercises,
      **object-wrapper JSON coercion** (was silently dropping ~half the items), question-required
      validation, slot-retry, exact-duplicate rejection, empty-parse resilience. Tests:
      `test_exercise_coercion.py`.
    - [ ] **Future: semantic question diversity on narrow lessons.** Exact-dup + validity are
      guaranteed, but a few narrow tooling/config lessons (mypy-type) ask the same concept 2-3 ways
      with different wording. NOT reliably auto-detectable (both token-overlap and an LLM-judge
      flagged the excellent Numbers lesson as redundant). Real fix = a diversity-first generation
      prompt + a trustworthy eval, not post-hoc detect-and-regenerate. Deferred deliberately.
    - [x] **Content pool activated + PROVEN rebuildable (2026-07-23, [ADR 0015](decisions/0015-content-pool-is-the-canonical-faithful-curriculum-store.md)).**
      `export_content_pool` captured the DB → `content_pool/python/fundamentals/` (faithful
      slug-keyed JSON). `import_content_pool` rebuilds a DB from it, upserting by slug/slot_key.
      **Validated by a from-scratch rebuild into a fresh empty database**: 1 tech / 1 domain /
      7 paths / 62 lessons / 248 sections / 619 exercises, every slot_key / solution / section
      score / exclusion preserved, all 619 answers still in-options. **Idempotent** (2nd import = 0
      new rows). content_pool is now a proven-disposable-DB canonical asset.
    - [x] **Python Fundamentals MIGRATED TO PRODUCTION — LIVE (2026-07-23, ADR 0014 + 0015).**
      Ran the [migration runbook](ops/python-fundamentals-production-migration-runbook.md) end to
      end on the box: `pg_dump` backup (167K, restore-verified, retained) → inventory (prod was
      empty, 0 orphans) → `DELETE 0` no-op → `import_content_pool` → verified **1/1/7/62/248/619**,
      all published, all 619 answers in-options, 7 paths in correct order. Frontend restarted;
      public API + a Mermaid lesson confirmed serving end-to-end through the domain. 23 existing
      users untouched. Remaining: a human visual-render spot-check (Mermaid draws / tables display)
      in a logged-in browser, and a 24–48h stabilization soak before the next technology.
    - [x] Fixed: `generate-all` was enqueuing soft-deleted lessons (claimed 23 orphans once); now
      filters `deleted_at IS NULL`, with a workflow-level guard as defense.
    - [ ] Coverage + exclusion checks are still a **manual review step**; strain log still needs a home.
  - [x] Exercises layer for Python Fundamentals — 619 MCQs, frozen + live (see the Exercises entry above).
  - [ ] The other 5 Python domains (Web, Testing, Data, AI/ML, Automation) — same pipeline, reused unchanged.
- [ ] Quality-review a representative sample before publishing (see [`content-verification/`](content-verification/))
- [ ] **Disarm the destructive reset** so a re-run can't wipe the new curriculum — [`backlog.md` item 5c](backlog.md) (`reset_content.py` kill-switch)
- **Detail:** [`postmortems/2026-07-21-v2-baseline-migration.md`](postmortems/2026-07-21-v2-baseline-migration.md); [`content-verification/2026-07-21-python-curriculum-sample.md`](content-verification/2026-07-21-python-curriculum-sample.md).

### Gate LX — Learner Experience  · **CLOSED 2026-07-26** (was: owner-declared top priority 2026-07-25)
**Owner decision 2026-07-25: curriculum authoring is PAUSED** (React Path 3 held mid-stream; Gate 2's
"other 5 Python domains" also on hold) **until the learner experience is stabilized.** The pipeline is
proven (140 published lessons live) but every learner surface flattens the canonical hierarchy —
Domain never reaches the learner (backend: no learner domain endpoint; frontend: zero domain refs),
and the roadmap concatenates lessons across frameworks/domains into one stream. Admin hierarchy ≠
learner hierarchy: the learner needs a **journey**, not the entity model. Scope: presentation layer
ONLY — curriculum, canonical model, admin hierarchy untouched.
- [x] **UX gap report (2026-07-25)** — full screen-by-screen + API audit with root causes, reuse
  inventory, and prod data-shape caveats: [`product/lx-gap-report.md`](product/lx-gap-report.md)
- [x] **Design freeze — owner-approved 2026-07-25** (CCSS-style: freeze before code). Three artifacts:
  the **Learner Projection** ([`architecture/learner-projection.md`](architecture/learner-projection.md),
  server projects the canonical hierarchy; client-side grouping BANNED), **ADR 0021 — the Learning
  State Model** ([`decisions/0021-learning-state-model.md`](decisions/0021-learning-state-model.md),
  one server-owned state; no feature computes its own progression/XP/resume/unlock), and the required
  **Learner State Inventory** ([`architecture/learner-state-inventory.md`](architecture/learner-state-inventory.md),
  all 28 state sources classified Canonical/Derived/Remove). *(ADR renumbered 0018→0021 on 2026-07-25 —
  collided with the Mentor OS skill-graph ADR 0018.)*
- [x] **Learner State Service + Projection APIs** — `services/learner_state.py` (sole state computer),
  `services/content_projection.py`, `GET /learner/state`, `/learner/resume`, and the projection routes
  (`/content/technologies/{tech}/domains`, `/content/domains/…`, `/content/paths/…`,
  `/content/lessons/{id}/context`). Contract-frozen with schema-freeze tests.
- [x] **Surfaces migrated** (each: consume LSM/Projection only, delete legacy in same PR, verify 4
  learner scenarios) — **Dashboard**, **Continue Learning**, **Roadmap** (path-aligned weeks),
  **Browse** (canonical slug-path route + legacy routes → redirects), **Search** (ancestry breadcrumbs),
  **Notifications** (verified clean, no migration needed). Verification reports in `product/*-migration-verification.md`.
- [x] **Learner Architecture V1 — acceptance** (Execution Mode): consolidated report at
  [`product/learner-architecture-v1-acceptance.md`](product/learner-architecture-v1-acceptance.md).
- [x] **End-to-end learner walkthrough** (real browser, desktop + mobile 375px; 5 seeded learner
  scenarios × full journey) — **14/14 green**. Found + fixed 3 more learner-visible defects
  (caught-up dashboard card was unreachable; caught-up progress collapsed to platform %; empty
  paths shown as unlocked). Report: [`product/lx-walkthrough-verification.md`](product/lx-walkthrough-verification.md).
- [x] **Learner Architecture — production completion — DONE 2026-07-26 ⇒ Gate LX CLOSED.**
  Code half (PR #25): flat learner endpoint removed, full search ancestry chain, learner library
  hides zero-published technologies, both path-pickers migrated off the flat endpoint. Data half:
  all three canonical re-parents (FastAPI, React, ASP.NET Core) applied on **production** via
  `app.scripts.reparent_canonical_hierarchy` after a restore-verified backup
  (`practiceai-20260725T203843Z.dump`); learner-data invariance proven — before/after snapshot
  diff EMPTY (users, progress, attempts, bookmarks, notes, notifications, chat). Validators green
  on prod (curriculum gates, pool, quality audit: 140 lessons / 1377 exercises / 0 issues). Prod
  acceptance walkthrough **12/12** desktop+mobile (`frontend/e2e/prod-acceptance.spec.ts`):
  Python ▸ Web Development ▸ FastAPI, JavaScript ▸ Frontend Development ▸ React, .NET ▸ Web
  Development ▸ ASP.NET Core, search full-chain, legacy redirects, register → onboarding →
  dashboard → lesson → roadmap → progress. Dev DB migrated + cleaned (python-2, e2e-* purged).
- [x] **React P3 release — SHIPPED 2026-07-27.** CCSS selected pull 6/6 verified (revision
  `1b3f6c5a52f2`), published, validators PASS, platform audit **146 lessons / 1,433 exercises /
  0 issues**, learner-data invariance proven (diff = content deltas only), live on prod
  (browse + search + sitemap), tag `react-p3`. Backup `practiceai-20260727T040722Z.dump`
  restore-verified first. Report:
  [`ops/production-acceptance-2026-07-27.md`](ops/production-acceptance-2026-07-27.md).
  React P4 / Next.js and all future curricula inherit the canonical hierarchy for free.
- **Subsumes:** Gate 0 Phase 3.4 (learner domain browse). **Does not touch:** hierarchy placement
  fixes ([`plans/hierarchy-canonical-migration-plan.md`](plans/hierarchy-canonical-migration-plan.md)),
  Mentor OS recommendations (frozen).

### Gate 3 — Security & production hardening  · Risk: High · Beta-blocking: **Yes (critical items)**
**This is the "bade cheez still nahi complete huye" gate.** Full breakdown in **§4** below — it is
its own tracker because it is cross-cutting and the most incomplete area. Beta cannot open until the
**Critical** rows in §4 are done.

### Gate 4 — Beta launch checklist / Beta Release Candidate (RC1)  · Risk: Medium · Beta-blocking: **Yes (this *is* the gate)**
The final "are we safe to let real learners in?" pass. Do **not** open beta until every box is checked.
This is **RC1** — the milestone name for "everything below is done":
```
Milestone: Beta Release Candidate (RC1)
Dependencies:
  ✅ Curriculum Engine
  ✅ Content Pool
  ✅ Mentor OS v1 (engine + reference implementation — closed 2026-07-25, §6; dormant-safe,
     does NOT block beta launch on its own)
  ✅ Lucy ↔ Mentor OS Integration
  ✅ Learner Experience — Gate LX **CLOSED 2026-07-26** (canonical hierarchy live in production,
     acceptance walkthrough 12/12; see the production-completion item in Gate LX)
  ⏳ Security validation — Gate 3 / §4 Critical rows
  ⏳ Production deployment verification — the checklist items below
```
- [ ] Gates 0–3 complete (hierarchy stable, content trustworthy, security §4 Critical closed)
- [ ] CI green on the release branch; deploy verified via **Actions → Deploy → Run workflow**
- [ ] A published, quality-reviewed curriculum exists in prod
- [ ] Backup taken **and a restore drill performed** (§4)
- [ ] Monitoring/alerting live so a beta-time failure is *seen* (§4)
- [~] Rate limiting on auth + AI generation (cost + abuse guard) (§4) — **auth done**, AI generation still open
- [ ] Secrets audited/rotated; local key files removed (§4)
- [ ] Legal `/terms` + `/privacy` reviewed if collecting real user data ([`backlog.md` item 5e](backlog.md))
- [ ] Manual two-browser visual pass on messaging + notifications ([`project-status.md` §4](project-status.md))
- [ ] Per-admin generation budget / queue visibility before broad beta ([`project-status.md` §7](project-status.md))

---

## 4. Security & Hardening tracker (cross-cutting — Gate 3 detail)

> Sourced from [`project-status.md` §5 Known Issues](project-status.md) and [`backlog.md`](backlog.md).
> **This is deliberately separate** because security/hardening is the most incomplete area and cuts
> across every feature. Nothing here is a "feature" — it is what makes the product safe to run.

### 🔴 Critical — **beta-blocking**

> **Documentation-only pass, 2026-08-17.** Everything below records CURRENT STATE — nothing was
> implemented, deployed, or changed on production infrastructure while writing this. No S3
> bucket, IAM policy, production `.env`, cron job, Docker deploy, container restart, CloudWatch
> alarm, or SNS topic/subscription was created or modified. All prior factual findings
> (2026-08-16 SSH recon) are preserved below, not re-derived.

**Already complete** (verified live, nothing pending):
- [x] **Secret hygiene** — RESOLVED, verified 2026-08-16. Checked both this local checkout
  (`git ls-files`, `find . -iname "*.pem"`) and the production box via SSH
  (`find ~/praxis924 -iname "*.pem"`): no `private_key.pem`/`public_key.pem` exist in either place,
  and no code references them (`grep` across `backend/app` for `private_key`/`public_key`/`RSA`
  is empty — auth signing is HS256 with `SECRET_KEY`, no RSA keypair is used anywhere). Whatever
  this row referred to (in `project-status.md` §5, undated) is already gone. Only pem file in the
  repo today is the gitignored `your-server-key.pem` SSH key, which is expected and correctly ignored.
- [x] **Nightly local DB backup** — verified live 2026-08-16. `root`'s crontab on the box
  (undocumented until that date) runs `scripts/db-backup.sh` daily at 02:00 and has been
  succeeding cleanly every night since at least 2026-08-09 (log + on-disk dumps both confirmed
  via SSH; disk at a healthy 21%). This closes the "nothing runs them" gap this row used to
  describe — **on-box** backups are solved. Off-site copy is a separate, still-deferred item
  (below).
- [x] **CloudWatch agent deployment** — running on the box (`the monitoring IAM role`),
  shipping CPU/memory/disk metrics + nginx access/error logs, re-verified live 2026-08-16.

**Deferred production reliability / observability work** (4 items, tracked individually so none
gets silently folded into "done" by a future pass that only skims the checkbox):

1. **S3 / off-site database backup** — Status: 🟡 **DEFERRED**
   - Current state: nightly local DB backup is already running (above). `scripts/db-backup-s3.sh`
     already exists and is prepared for off-site backup. No S3 bucket has been configured yet.
     `BACKUP_S3_BUCKET` is therefore not configured for production (`.env.example` documents the
     four vars it needs — `BACKUP_S3_BUCKET`/`BACKUP_S3_PREFIX`/`AWS_REGION`/
     `BACKUP_S3_STORAGE_CLASS` — but that's local-checkout documentation, not a production value).
   - Future work: create a dedicated S3 backup bucket; configure the required bucket/prefix/
     environment values; apply the minimum required IAM permissions; add/enable the S3 backup
     cron execution; verify that a real backup reaches S3.
   - **Not performed.** A lost root volume/instance still loses every local dump with it today,
     since backups and Postgres share the same disk.

2. **Database restore drill** — Status: 🔴 **DEFERRED**
   - Current state: a restore script (`scripts/db-restore.sh`, plus `db-restore-s3.sh`) exists.
     No production restore drill has been completed. Restore capability is therefore not yet
     operationally proven.
   - Future work: perform a controlled restore into an isolated scratch database/environment;
     never target the live production database (`db-restore.sh` restores into "the running
     stack" by design, which is exactly why it must not run against prod); verify restored
     schema/data and basic application compatibility; document the restore procedure and result.
   - **Not performed.**

3. **Docker / FastAPI / PostgreSQL / Redis → CloudWatch logs** — Status: 🟡 **DEFERRED — CODE
   READY, DEPLOYMENT PENDING**
   - Current state: production Docker Compose (`docker-compose.prod.yml`) already contains the
     prepared `awslogs` logging-driver configuration for all four services, one log group each
     (`/praxis924/backend`, `/praxis924/frontend`, `/praxis924/db`, `/praxis924/redis`).
     Configuration is intentionally in the production override and does not affect local
     development — verified via `docker compose config`: the merged prod config shows all four
     `awslogs-group` entries; the plain local `docker-compose.yml` alone shows zero. The change
     has **not** yet been deployed to production; no container has been restarted, no push/
     deploy has happened.
   - Future work: deploy the prepared production logging configuration during an appropriate
     maintenance/deployment window (a real CD push recreates all four containers, brief
     downtime); verify backend, frontend, PostgreSQL, and Redis logs are reaching their
     respective CloudWatch log groups (`lastEventTimestamp`, not `storedBytes` — see
     `ops/cloudwatch-monitoring.md` §8 gotcha #5); confirm log visibility and retention behavior.
   - **Not deployed.** No IAM change is needed for this specific piece — the box's role already
     grants `logs:Create*/Put*/Describe*`.

4. **CloudWatch alarms + SNS alerts** — Status: 🔴 **DEFERRED**
   - Current state: CloudWatch agent is already running (above); metrics and nginx logs are
     available. Application/container alarms have not yet been configured. SNS notification
     infrastructure has not yet been configured.
   - Future work: define the required production health alarms (memory, disk, instance
     status-check — exact ready-to-run commands already in `ops/cloudwatch-monitoring.md` §7.3);
     create/configure the SNS notification topic/subscriptions; configure alarm thresholds and
     actions; trigger/verify alerts safely (§7.4 — "an alarm you haven't tested is not an
     alarm").
   - **Not created.**

All four items above also share a structural blocker, not just a to-do: the box's own IAM role
(`the monitoring IAM role`) is deliberately scoped to metrics/logs only and **cannot**
create S3 buckets, IAM policies, CloudWatch alarms, or SNS topics — confirmed live via SSH
(`aws s3 ls`, `aws cloudwatch describe-alarms`, `aws sns list-topics` from the box's own role all
correctly return `AccessDenied`). Items 1, 2, and 4 require AWS console/CloudShell access under
an admin identity; they cannot be completed by SSHing into the box. Ready-to-copy commands for
all of them already exist in [`ops/cloudwatch-monitoring.md`](ops/cloudwatch-monitoring.md) §7
(alarms/SNS) and §9.1 (S3 bucket + IAM policy, plus a faster AWS-Backup-EBS-snapshot
alternative). *(project-status §5 Critical; CLAUDE.md "Don't nuke prod";
[`ops/ec2-server-inventory.md`](ops/ec2-server-inventory.md) §10;
[`ops/seq-structured-logging.md`](ops/seq-structured-logging.md) — Seq itself, dev-verified
2026-07-29, is also still not enabled in prod, tracked here rather than as a fifth item since
it's the same "not yet turned on" shape as the four above.)*

### ✅ Done — auth hardening pass (2026-07-23)
Shipped together in one window; unit-tested by `backend/app/tests/test_auth_hardening.py` (18 tests).
- [x] **Login brute-force guard** — Redis-backed per-IP **and** per-account throttle (`services/login_guard.py`). **Fails open** when Redis is down: the counter is a cache, not a system of record, and a Redis blip must not become a total login outage.
- [x] **Password-change token revocation** — `users.password_changed_at` (+ migration `f3a7c1d9e4b2`); a token issued before the last password change is rejected in `get_current_user` *and* `/refresh`, so changing a password logs out stolen sessions.
- [x] **Password strength policy** — one shared validator (`core/passwords.py`) wired into **every** path that sets a password (register, reset, admin-create, admin-edit). Length + common-password blocklist over composition rules, deliberately; a stricter sign-up rule than reset rule is worthless since an attacker uses the weaker door.
- [x] **Email verification enforced at login** — grandfathered so existing accounts are unaffected; the seeded admin is marked verified at seed time so enabling this cannot lock the operator out of their own console.
- [x] **Registration rate-limited** — per-IP sign-up throttle, charged *before* the duplicate check so probing is metered whether or not the address exists.
- [x] **Registration enumeration closed** *(2026-07-23, second pass)* — `/register` returned `400 "The user with this email already exists."`, which made the uniform reply in `/forgot-password` pointless. It now returns an identical `201 {"message": …}` either way and tells the address owner by email (`send_duplicate_signup_email`). Mail is best-effort in **both** branches — letting an SMTP error escape one path would re-open the oracle as a status-code difference. The notification uses the **stored** name, never the submitted one: anyone can type a stranger's address into a public form, so echoing request input would let it carry attacker-authored text (same rule as the contact form).
  - The first pass rate-limited this route, marked the item done, and left the oracle open — **no test asserted it**. Three now do, including one that greps the response for "already exists"/"taken" so a friendlier error message can't quietly reopen it.
  - ⚠️ **Residual, by design:** `/register` itself is now silent, but the sign-up screen still auto-logs-in afterwards, so *creating* an account still succeeds where a duplicate fails. That inference is inherent to any sign-up that grants an immediate session; closing it fully means moving to verify-before-login (turn on `REQUIRE_VERIFIED_EMAIL_FOR_LOGIN` and switch the screen to "check your inbox"). Tracked as its own decision, not silently claimed as done.
  - Smaller, still open: `/token` runs bcrypt only when the user row exists, so login timing remains a (much noisier) oracle.
- [x] **API docs gated to non-production** — `/docs`, `/redoc` **and** `openapi.json` all off when `ENABLE_API_DOCS` is false; leaving `openapi_url` set would keep the full admin-route schema downloadable and defeat the point.
- [x] **Enforcing CSP + security headers** in the committed nginx config (replaces the previous decorative/report-only header).
  - ⚠️ **HSTS is intentionally still commented out** and must stay that way until HTTPS is confirmed end-to-end: it belongs in the certbot-generated `:443` block (browsers ignore it over plain HTTP), and `max-age` is a **one-way door** — ship it with a broken cert and visitors are locked out until it expires. Enable at `max-age=300` first, then raise.

### 🟠 High — close before/at beta
- [~] **Rate limiting** — **auth is now covered** (login throttle + registration limit, above). **Still open: AI generation**, which is the provider-cost blast radius. Add Redis-backed per-IP / per-user limits there.
- [ ] **Verify-before-login decision** — with `REQUIRE_VERIFIED_EMAIL_FOR_LOGIN=False` (the default) the sign-up screen auto-logs-in right after registering, so account creation still succeeds where a duplicate fails. `/register` no longer leaks (above), but this last inference needs the flag on **and** the screen switched to "check your inbox". Product decision, not a code gap.
- [ ] **Auth token storage** — access + refresh tokens live in `localStorage`; XSS can steal them. Evaluate HttpOnly cookies or stronger CSP/token hardening.
- [ ] **Production schema discipline** — startup still uses `Base.metadata.create_all`, which can hide migration drift. Move production to an **Alembic-only** path ([`openspec/changes/safe-db-migration-deploy`]).
- [ ] **DBOS conductor error spam** — `DBOS_CONDUCTOR_KEY` unset/invalid → continuous ERROR-level reconnect loop that *buries real errors*. Configure or disable. *(backlog item 5b "Adjacent, not fixed")*

### 🟡 Medium — hardening backlog
- [ ] **Admin audit log** (`admin_audit_logs`) — publish/delete/review actions aren't centrally auditable.
- [ ] **Data-source indexing durability** — a restart mid-index loses raw upload bytes and marks failed. Persist uploads or move indexing to DBOS with durable input.
- [ ] **pgvector ANN index** (`hnsw`/`ivfflat` on `content_chunks.embedding`) — RAG retrieval full-scans at scale. *(backlog item 1e)*
- [ ] **Streak-reminder scheduler fix** — fixed on `fix-streak-reminder-scheduler`, **not deployed**. *(backlog item 5b)*
- [ ] **DM race / socket follow-ups** — `dm_key` uniqueness, per-socket room refcount, root-layout socket owner. *(backlog item 2)*
- [ ] **PWA / push production validation** — VAPID configured but install/offline/push unvalidated across devices.

### 🟢 Low — polish
- [ ] Retention purge runs on boot only → move to a scheduled DBOS job.
- [ ] Legacy exercise types (`fill_blank`, `calculation`) still in the enum — mark legacy or remove post-migration.
- [ ] Docs encoding artifacts; public blog strategy undecided.

---

## 5. Architecture & platform readiness (layer by layer)

> **Why this exists:** §3 tracks the *critical path* and §4 tracks *security gaps*. Neither answers
> "which layers of the platform are actually finished?" — so a whole layer (CDN, scaling, error
> tracking) can be silently absent because no gate happened to name it. This section is the
> **completeness checklist**: every architectural layer gets a row, so nothing is missed by omission.
>
> **Status key:** ✅ done · 🟡 partial (works, gaps listed) · 🔴 absent/not started · ➖ not needed yet
> (deliberate — reason given). Unchecked boxes below are the real remaining work; each maps to a gate
> or to §4.

| # | Layer | Status | One-line verdict |
| --- | --- | --- | --- |
| 5.1 | Frontend | 🟡 | Feature-complete + SEO/PWA; **no error boundaries, no unit tests, e2e not in CI** |
| 5.2 | API & backend logic | ✅🟡 | Layered behavior works; domain-structure cleanup is proposed, hardening (§4) tracked separately |
| 5.3 | Database & storage | 🟡 | Postgres+pgvector w/ Alembic; **no ANN index, uploads on a local volume** |
| 5.4 | Auth & permissions | 🟡 | JWT + admin RBAC works; **tokens in `localStorage`**, roles are coarse |
| 5.5 | Hosting & deployment | 🟡 | Single EC2 + Compose + nginx/TLS; **one box = single point of failure** |
| 5.6 | Cloud & infrastructure-as-code | 🔴 | Infra is **manual console**; `infra/terraform/` never applied |
| 5.7 | CI/CD & version control | ✅🟡 | CI + GHCR + gated CD live; **no e2e/staging, docs-only push redeploys prod** |
| 5.8 | Security & data isolation (RLS) | 🟡 | App-layer authz + headers; **no DB row-level security** (see verdict) |
| 5.9 | Rate limiting | 🟡 | **Edge limit exists** (nginx 20r/s); no per-user/app-level or LLM-cost limits |
| 5.10 | Caching & CDN | 🟡 | Redis LLM cache + Next static; **no CDN, no HTTP cache layer** |
| 5.11 | Load balancing & scaling | 🔴 | Single container, no LB, no autoscaling, generation concurrency = 1 |
| 5.12 | Error tracking & logs | 🟡 | Structured logs + request IDs + **Seq sink shipped** (dev only); **still no Sentry/APM/metrics/alerting** |
| 5.13 | Availability & recovery | 🔴 | **No scheduled backups, no restore drill, no DR plan** — highest risk row |
| 5.14 | Testing & quality gates | 🟡 | 50 backend test modules + drift check; frontend barely covered |
| 5.15 | Cost & quota control | 🟡 | Provider failover + caching; **no spend cap or per-admin budget** |
| 5.16 | Compliance & privacy | 🟡 | Lucy export/delete + legal pages exist; **no org-wide data policy** |

### 5.1 Frontend · 🟡
✅ Next.js 15 App Router + React 19 + Tailwind; `tsc` gate ON in `next build`; SEO surfaces
(metadata/JSON-LD/sitemap/robots); PWA; responsive + overlay primitives documented in `CLAUDE.md`.
- [ ] Add `app/error.tsx` + `global-error.tsx` — **there are none today**, so a render throw shows the bare Next error page
- [ ] Component/unit test layer (none exists — only 5 Playwright specs, all admin-focused)
- [ ] Run Playwright in CI (CI's frontend job is `lint` + `build` only, so e2e never gates a merge)
- [ ] Client-side error reporting (see 5.12)

### 5.2 API & backend logic · ✅🟡
✅ FastAPI, domain-owned routers → services → repositories, custom exceptions, `require_admin`,
DBOS durable generation, provider failover, `/health` + `/health/ready`.
- [x] **Modularize backend by domain** — completed in
  `openspec/changes/modularize-backend-by-domain/`. Backend modules now live in identity,
  curriculum, learning, mentor, community, administration, and integrations packages, with imports,
  router composition, model registration, and workflow registration updated. Verified 276/276
  OpenAPI route-method-tag entries, all 59 SQLAlchemy tables, DBOS workflow registration, baseline
  schema parity with no migration drift, and the full backend suite (1,532 passed, 6 skipped).
- [ ] Retire the legacy technology-scoped framework-create route (no frontend callers) — next backend window
- [ ] API versioning/deprecation policy beyond the `/api/v1` prefix
- Remaining hardening gaps are tracked in §4.

### 5.3 Database & storage · 🟡
✅ Postgres 16 + pgvector, Alembic + CI drift check + CD pre-flight, timezone-aware timestamps,
exercise-identity contract protecting learner history.
- [ ] **pgvector ANN index** (`hnsw`/`ivfflat`) — retrieval full-scans at scale *(§4 Medium)*
- [ ] Uploads live in a local Docker volume (`uploads`) — move to object storage (S3) so the box isn't stateful
- [ ] Finish enum→string / JSON→JSONB standardization (`openspec/changes/standardize-db-schema`)
- [ ] Retire `create_all` in production in favour of Alembic-only *(§4 High)*

### 5.4 Auth & permissions · 🟡
✅ JWT access+refresh, bcrypt, `require_admin`, seeded admin, mutual-follow gate on DMs.
- [ ] **Move tokens out of `localStorage`** (HttpOnly cookies / CSP) *(§4 High)*
- [ ] Roles are binary (admin/learner) — no granular permissions, needed before orgs (Phase 3)
- [x] ~~No account lockout / brute-force protection on login~~ — Redis-backed per-IP + per-account login throttle, fails open *(§4 Done, 2026-07-23)*
- [x] ~~No email verification or password-reset flow hardening review~~ — verification enforced at login (grandfathered), shared password-strength policy on every password-setting path, password change revokes older tokens *(§4 Done, 2026-07-23)*

### 5.5 Hosting & deployment · 🟡
✅ One Ubuntu EC2 running the same Compose stack, host nginx + Let's Encrypt, committed nginx
config with security headers + WS block, CD health-checks after deploy.
- [ ] **Single point of failure**: one box, one AZ, DB on the root volume — losing the instance loses everything
- [ ] Hosting/billing shape decision (stay EC2 vs Fargate vs serverless) — brief written: [`plans/aws-scaling-and-cost-model.md`](plans/aws-scaling-and-cost-model.md)
- [ ] No staging environment — `main` deploys straight to prod
- [ ] Host config (nginx/TLS) is manual and re-introducible-by-hand *(trailing-slash trap)*

### 5.6 Cloud & infrastructure-as-code · 🔴
`infra/terraform/` exists but was **never applied** — it holds no state and does not manage the live
box, so every prod infra change is an unguarded console action with no `plan` diff.
- [ ] Decide: adopt IaC for real, or delete the skeleton so it stops implying safety it doesn't provide
- [ ] Document/attach the S3 backup bucket + scoped IAM policy the existing instance role needs (blocks 5.13)

### 5.7 CI/CD & version control · ✅🟡
✅ `ci.yml` (backend pytest + migration-drift check; frontend lint + build; GHCR image push with
`NEXT_PUBLIC_SITE_URL` validation) → `deploy.yml` gated on CI green, with migration pre-flight.
- [ ] E2E tests + a staging deploy stage before prod
- [ ] **CD triggers on branch, not on changed paths** — a docs-only push to `main` recreates prod containers *(bit us 2026-07-18)*; add a paths filter or a `[skip deploy]` convention
- [ ] Rollback procedure isn't automated (no one-command revert to the previous image tag)

### 5.8 Security & data isolation (RLS) · 🟡
✅ Authorization enforced in the app layer (`require_admin`, ownership checks), nginx security
headers (`X-Frame-Options`, `nosniff`, CSP, Referrer-Policy), prompt-injection fencing for Lucy
tools, contact-form honeypot + duplicate suppression.
- **On RLS specifically:** there is **no Postgres row-level security**, and that is currently
  *acceptable* — the app is single-tenant and every query goes through repositories under one DB
  role. RLS becomes genuinely required at **Phase 3 multi-tenancy** (`organizations`/`memberships`),
  where app-layer-only isolation is a real breach risk.
- [ ] Decide + record the isolation strategy (RLS vs enforced tenant-scoped repository layer) **before** org work starts — retrofitting is far worse
- [ ] Tighten the CSP (it currently allows `unsafe-inline`/`unsafe-eval` and any http/https source)
- [ ] Admin audit log *(§4 Medium)* · [ ] Dependency/SAST scanning in CI

### 5.9 Rate limiting · 🟡
✅ **nginx edge limit** (`limit_req_zone` 20r/s per IP, burst 30 → 429) on `/api/`; contact form has
per-IP/per-email limits + duplicate suppression; `GENERATION_CONCURRENCY=1` serializes LLM work.
- [ ] **Per-user / per-endpoint app-level limits** (Redis-backed) — the edge limit is per-IP only, so it doesn't stop one authenticated user from burning quota *(§4 High)*
- [x] ~~Auth-specific limits (login/register brute force)~~ — `services/login_guard.py`, per-IP + per-account, fails open *(§4 Done, 2026-07-23)*
- [ ] Per-admin AI-generation budget *(also Gate 4)*

### 5.10 Caching & CDN · 🟡
✅ Redis LLM response cache (ADR 0007), Next.js static/ISR output, Lucy history summary reuse
(deliberately stable so cache lookups hit).
- [ ] **No CDN** — all static assets are served from the single origin *(CloudFront path: [`plans/aws-scaling-and-cost-model.md`](plans/aws-scaling-and-cost-model.md) §6 Stage 3)*
- [ ] No HTTP caching/compression policy at nginx for app responses (no `gzip`/`expires` blocks in the committed config)
- [ ] No API-response caching for hot read paths (catalogue, published lessons)

### 5.11 Load balancing & scaling · 🔴
One backend container on one host; no load balancer, no horizontal scaling, no autoscaling policy.
The Redis pub/sub WS backplane *is* multi-worker-ready — the infrastructure to use it isn't.
- [ ] Capacity baseline: how many concurrent learners does one box actually hold? (never measured) — **blocks every scaling decision**, see [`plans/aws-scaling-and-cost-model.md`](plans/aws-scaling-and-cost-model.md) §6 Stage 1
- [ ] Load-balanced multi-instance path (**ECS Fargate + ALB** — the recommended shape, not Lambda) or an explicit "single box is fine for beta" decision, recorded
- [ ] Move generation off the request path onto scalable workers if beta load warrants it

### 5.12 Error tracking & logs · 🟡  *(Last reconciled: 2026-07-29)*
**Structured logging landed 2026-07-29** ([`ops/seq-structured-logging.md`](ops/seq-structured-logging.md)):
every log line now carries a `RequestId` (and `UserId` once authenticated), each request emits one
access line with status/duration/client-IP, and setting `SEQ_URL` ships CLEF to a **Seq** server
(`core/logging_config.py` + `core/middleware.py`, 36 tests). Verified end-to-end against a live Seq.
Serilog itself is not applicable — it is .NET-only; Seq is the language-agnostic half of that pair.
Still missing: **error tracking, metrics and alerting**. Seq stores and queries logs; it pages nobody.
- [x] Backend structured logs with request IDs *(§4 Critical)* — shipped 2026-07-29
- [ ] **Enable Seq in production** — gated on a retention policy + admin password first; prod's
      Postgres shares the single 50 GiB root volume, so an unbounded log store competes with the DB
      (procedure + preconditions in [`ops/seq-structured-logging.md`](ops/seq-structured-logging.md) §5)
- [ ] Backend **error tracking** (Sentry/APM) — distinct from logs; nothing aggregates or alerts today
- [ ] Frontend error tracking (pairs with the missing error boundaries in 5.1) — browser errors do
      not reach Seq; needs a proxy route so the ingestion key never reaches the client
- [ ] Metrics + alerting so a beta-time failure is *seen*, not discovered by a user
- [ ] Silence the DBOS conductor ERROR spam that buries real errors *(§4 High)*

### 5.13 Availability & recovery · 🔴 — **highest-risk row on this page**
Backup scripts exist (`scripts/db-backup{,-s3}.sh`, `db-restore{,-s3}.sh`) but **nothing runs them**:
no cron on the box, `BACKUP_S3_BUCKET` unset, no bucket. DB is on the single root volume.
- [ ] Create the S3 bucket + IAM policy, then **schedule** the backup *(§4 Critical)*
- [ ] **Perform a restore drill** — an untested backup is not a backup *(Gate 4)*
- [ ] EBS snapshots via AWS Backup as the quick partial mitigation (needs no box-side change)
- [ ] Write down RPO/RTO targets and a one-page DR runbook (rebuild-the-box procedure)
- [ ] Uptime monitoring / external health check

### 5.14 Testing & quality gates · 🟡
✅ 50 backend test modules incl. contract tests (exercise identity, LLM-runnable AST ban), migration
drift check in CI, `tsc` gate on the frontend build. Playwright e2e exists (`frontend/e2e`, admin
specs) but runs locally only.
- [x] **✅ RESOLVED 2026-08-13 — 5 backend tests were failing; fixed in `7573df6` + `a748db8`.**
  Full suite re-run after those commits: **1093 passed, 6 skipped, 0 failed.** The classification
  below is kept because it is the *method* worth reusing (compare what a test inspects at `HEAD` vs
  the working tree, so attribution is evidence rather than assumption) — and because it records that
  four of these were red on `HEAD` itself, i.e. CI on `main` was failing for reasons unrelated to any
  in-flight change. Original finding, `uv run python -m pytest` = 1088 passed / 5 failed:
  - `test_research_admin::test_trigger_refuses_loudly_when_the_feature_flag_is_off` and
    `test_research_opt_out_contract::test_pack_resolution_is_gated_on_both_conditions` — **stale
    source-text assertions**: both look for `settings.RESEARCH_ENABLED` (or the phrase
    `if settings.RESEARCH_ENABLED and not opted_out:`) in code the research-control refactor
    deliberately moved to `research_control.py`. **0 occurrences at `HEAD` and 0 in the working
    tree** → failing before this session. These are item **R3** in
    `openspec/changes/research-grounding-admin-ui/tasks.md`, already open.
  - `test_generation_research_grounding::test_per_consumer_source_is_capped_at_the_same_ceiling` —
    same class, and its failure MODE moved: at `HEAD` its split marker `def _append_citations_step`
    does not exist (so it errors); in the working tree that function now exists, so it asserts and
    fails on `[:MAX_SOURCE_CHARS]`. Broken in both states.
  - `test_velocity_service::test_weekend_rhythm_is_detected_and_a_stray_day_does_not_join_it` —
    `velocity_service.py` **and** its test are byte-identical to `HEAD` → fails at `HEAD`.
  - *(The 5th, `test_no_framework_technology_id_references`, is NOT stale: the offending string is
    absent at `HEAD` and present in the working tree — a docstring at `admin.py:1476` that exists to
    say "don't use `Framework.technology_id`". The regex guard matches prose. It arrived with
    concurrent uncommitted work, so it is that work's to resolve.)*
  Consequence at the time: CI was red on `main` for reasons unrelated to any in-flight change. Owner
  ruling was "record now, fix in their own pass" — and a parallel session then fixed all five within
  the hour (`7573df6` reworded the `admin.py` docstring so the regex guard stops matching prose;
  `a748db8` updated the three stale assertions + the velocity reference time).
- [ ] Frontend has no unit/component tests; e2e doesn't run in CI (see 5.1)
- [🧊] **E2E automation system — design frozen, not a blocker.** Full blueprint:
  [`plans/e2e-automation-testing-system.md`](plans/e2e-automation-testing-system.md) (Playwright,
  placeholder-mode determinism, golden-path smoke, CI gate, post-deploy + scheduled monitoring).
  It would close "a deploy can go green while login is broken" and feed the synthetic-monitoring gap
  in §4 — but **nothing above waits on it**; the unchecked `[ ]` items in this row are the real work.
- [~] **Knowledge System (docs v2) — Phase 1 SHIPPED (2026-07-24); Phases 2–4 still 🧊 frozen.**
  Blueprint: [`plans/knowledge-system.md`](plans/knowledge-system.md). **This one line covers the
  whole set** — documentation architecture, knowledge portal, developer handbook, coverage matrix,
  topic search index, knowledge graph, and the Frozen Design Library are all *components inside* that
  blueprint, not separate tracked items. Navigation layer over the existing by-kind docs — **no file
  was moved or renamed** (Phase 1 guardrail).
  - [x] **Phase 1 — Entry & onboarding (2026-07-24).** [`README.md`](README.md) rewritten as the
    10-section book index; new [`getting-started/`](getting-started/README.md) +
    [Developer Handbook](getting-started/handbook.md) (clone → first PR, Day 1/2, the ten gotchas);
    new [`where-to-look.md`](where-to-look.md) (intent→destination decision tree + lookup table) and
    [`system-map.md`](system-map.md) (runtime components, each box annotated with its doc). All 5
    files link-checked, 0 broken links. **Owner decision taken:** section landings are README
    headings, not `NN-section.md` files — additive, nothing new to rot.
  - [🧊] Phase 2 — topic hubs, knowledge graph, front-matter pass. Blocked only on the owner
    decision "`docs/topics/*.md` per topic vs one `topic-index.md`" (blueprint §22).
  - [🧊] Phase 3 — coverage matrix, doc templates, CI link-checker. *(A link-checker would have to
    run in CI to be worth anything; today the check is manual.)*
  - [🧊] Phase 4 — MkDocs Material portal. Readiness only, never a commitment.
- [ ] No load/performance testing at all
- [ ] No coverage floor enforced

### 5.15 Cost & quota control · 🟡
✅ Provider failover + cooldowns, Redis response cache, capped grounded `source`, token-budgeted Lucy
history, per-learner daily Lucy turn limit.
- [ ] No cloud spend alarm / budget on AWS *(quickest win in [`plans/aws-scaling-and-cost-model.md`](plans/aws-scaling-and-cost-model.md) §6 Stage 0)*
- [ ] No per-admin generation budget or queue visibility *(Gate 4)*
- [ ] No cost dashboard tying LLM spend to content produced

### 5.16 Compliance & privacy · 🟡
✅ `export_lucy_data` / `delete_lucy_data`, `chat_audit_log`, `/terms` + `/privacy` pages, notification
retention purge, no checkpointer (deliberately, to avoid a 4th uncovered store of learner content).
- [ ] Legal pages reviewed against what is actually collected *(Gate 4)*
- [ ] Account deletion / data export **beyond Lucy** (progress, messages, attempts)
- [ ] Data-retention policy written down; move the boot-only purge to a scheduled job *(§4 Low)*
- [ ] **R10 — what learner-derived data may an ADMIN surface consume?** *(opened 2026-08-08,
  UNRULED)* — `recent_mistakes`, diagnoses, mastery and learner events are not public content.
  **Gates candidate C1** (Mentor OS admin observability); no admin Mentor OS code until ruled.
  Seven questions + why Lucy's no-checkpointer boundary is load-bearing:
  [`DOGFOOD_BACKLOG.md`](DOGFOOD_BACKLOG.md) → *Candidate workstreams*.

---

## 6. Mentor OS (Learner Intelligence & Mentor Engine) · ✅ v1 COMPLETE & CLOSED

*(Last reconciled 2026-07-26.)* **Mentor OS v1 — the engine + reference implementation — is
officially complete and closed** (product-owner-declared, after a dedicated final audit: dead
code, security, performance, rollback, documentation). Shipped: skill graph as a **two-level
canonical/framework model** (ADR 0018 + Amendment 1) → mastery engine (ADR 0019) → deterministic
engine (assertion/diagnosis/planner, Specs 3–5) → **Phase B backbone + Lucy presence** (ADR 0020:
`learner_events` Observe log, delivery layer, `GET /mentor/presence`, Restraint Gate with
`PROACTIVE_ENABLED=False`) → **activated end-to-end on `Building REST APIs with FastAPI`** (5
canonical skills, 60 exercises, browser-verified) → an idempotent mastery-backfill rollout tool.
**Further work is evolution only — no architecture redesign without a demonstrated limitation.**
This closes the *engine*, not the Praxis924 AI Mentor *experience* — see §7 below for what's next.

- [x] **Mentor OS v1 (Phase A + B backbone + reference activation)** — ✅ complete; per-component
  truth lives in the **📊 Readiness Dashboard** in [`plans/mentor-os-STATUS.md`](plans/mentor-os-STATUS.md)
  (single source of truth — what's implemented / prod-ready / dormant; do not duplicate it here).
- **Current orientation:** [`architecture/subsystems/mentor-os.md`](architecture/subsystems/mentor-os.md) ·
  **Onboarding a new curriculum:** [`ops/mentor-os-curriculum-onboarding.md`](ops/mentor-os-curriculum-onboarding.md) ·
  **Vision (historical):** [`product/mentor-engine-vision.md`](product/mentor-engine-vision.md) ·
  **ADRs:** [0018](decisions/0018-mentor-os-skill-graph-schema.md) (+Amendment 1) ·
  [0019](decisions/0019-mentor-os-learner-skill-state.md) ·
  [0020](decisions/0020-lucy-mentor-os-integration-contract.md)
- **Full status + locked principles + build order:** [`backlog.md` item 0](backlog.md)

**Not yet built (Phase B+, not started, tracked in the dashboard):** proactive push producers +
`PROACTIVE_ENABLED` flag-ON, Spec 6 Justification Object, Spec 8 Measurement, Spec 9 Lucy chat
tools. None of these block calling v1 complete — they were never in its scope.

**Known gap, candidate C1 — no ADMIN observability surface** *(recorded 2026-08-08, NOT
scheduled).* Code-verified: `api/v1/mentor.py` has **zero admin routes** — every endpoint is
learner-scoped, so the engine's decisions are invisible to an operator. The candidate's first
surface is a **decision/evidence inspector** (`evidence → engine decision → Lucy output`, making
ADR 0026 auditable), explicitly **not** a KPI dashboard, and explicitly excluding aggregation,
confidence scoring and admin nav restructure. **Gated on R10** (§5.16) and sequenced **after the
ruled WS2 → WS3**. Shape + exclusions + the false "missing feature" claims it corrected:
[`DOGFOOD_BACKLOG.md`](DOGFOOD_BACKLOG.md) → *Candidate workstreams*.

### 6.1 SHIPPED — `add-challenge-skill-evidence` (deployed + archived 2026-07-27)

**Deployed 2026-07-27** in the combined window after the React P3 release: merge `7f531a2`,
migration `fa7bd293c9c0` at head, prod backfill run (attribution **0/12 = 0.0%**, the exact
ship-inert outcome — none of prod's 12 persisted challenges belong to a skill-tagged lesson),
learner-data invariance proven, change **archived** (`openspec/changes/archive/2026-07-27-add-challenge-skill-evidence`,
delta specs merged into `openspec/specs/`). Acceptance:
[`ops/production-acceptance-2026-07-27.md`](ops/production-acceptance-2026-07-27.md).
**⚠️ Standing blocker for the next arc:** resolve the mixed-evidence rebuild gap
(`docs/backlog.md`) before any `backfill_mastery_state.py` run.

- [x] **Wire coding-challenge outcomes into the evidence pipeline** — owner-approved 2026-07-26,
  **implemented 2026-07-27** on `feat/challenge-skill-evidence` (PR #28, CI green; three commits:
  schema+migration `fa7bd293c9c0` → evidence pipeline → mentor integration+backfill+tests, 15 new
  tests, zero regressions). The tasks.md §7.4 coverage gate fired as designed (attribution
  coverage far below 60%: 0/0 challenges locally, tagging bound 6/146 lessons) and the owner
  ruled **ship inert** (2026-07-27): the code is a NULL-safe no-op wherever content is untagged
  and lights up as skill-tagging coverage grows — tagging expansion is a separate deliverable,
  deliberately NOT folded into this change. **Deploy sequenced AFTER the React P3 release.**
  Change: `openspec/changes/archive/2026-07-27-add-challenge-skill-evidence/`
  (proposal + design + 2 delta specs + tasks; `openspec validate --strict` green).

### 6.2 Practice Engine V2 — arc OPEN · slice 1 SHIPPED 2026-07-28

- [x] **Recommendation Policy — RATIFIED** (the arc's constitution;
  [`plans/recommendation-policy-draft.md`](plans/recommendation-policy-draft.md)): 5
  principles + 9 owner rulings + R6 Conservatism. Policy before presentation, by rule.
- [x] **Topic Practice — SHIPPED** (PR #31, merge `6a02bbf`, archived as
  `2026-07-28-add-topic-practice`): read-only skill-first discovery at `/practice` with
  reason codes, response snapshots, explore-not-blank empty state; owner-gated browser
  walkthrough (desktop + 375px) green pre-merge and now permanent e2e infra. No schema
  change; evidence wire untouched.
- [ ] **Guided Practice** (next slice — policy D-5/D-9 govern; own OpenSpec + review)
- [ ] **Interview Track** (later — needs its own schema conversation per V2 drafts)
- Follow-up (small, presentation): `/practice` nav entry point — deliberately left out of
  slice 1.

**This is infrastructure debt removal, not Practice Engine feature work** — the distinction is
load-bearing. It ships **no new product surface** (no Topic Practice page, no Interview Mode, no
contests/leaderboard/XP, no deterministic judge). It connects three pieces that were built for
each other and never joined:

- `mastery_service.CHALLENGE_PARAMS` (`p_g=0.05`) — defined, referenced **only by tests**.
- `mastery_repository.apply_attempt_evidence(is_challenge=…)` — accepts the flag, never `True`
  in production (the sole production caller is the quiz path, hard-coded `False`).
- `assertion_service.classify(has_non_mcq_evidence=…)` — **no production caller ever passes
  `True`**, so INV-17 caps *every* learner on *every* skill at the **Firm** rung permanently and
  every assertion is emitted `provisional=True`.

The demonstrated limitation §6 requires for further work is therefore already on the page: the
Mastery rung is unreachable by construction today. Blocker is attribution — `lesson_challenges`
has no link to `skill_nodes`, only free-text LLM `topics`.

- **Scope:** nullable `lesson_challenges.skill_id` (derived from the lesson's *modal assessed
  exercise skill* — `content_item_skills` has no primary/weight column, so the assessed edge is
  the only honest source) + `learner_skill_state.non_mcq_attempts` + evidence emission on a
  passing Submit only + mentor may recommend a published, already-generated challenge.
- **Two Alembic ALTERs** (not new tables) — CD pre-flight stamp check applies.
- **Ships behind a coverage gate:** attribution coverage is measured before completion; **< 60%
  ⇒ pause and escalate**, because the wire can be technically correct and still deliver ~zero
  learner impact while curriculum skill-tagging covers one framework's five lessons.
- **Deliberately NOT fixed here:** `challenge_attempts` still cascade-delete when an admin
  regenerates a lesson's challenge list (ADR 0010-class defect). Deriving attribution makes
  regeneration preserve the *skill link*, which must not be misread as making regeneration safe.
- **Also adds this subsystem's first direct tests** — challenges/`code_runner` have **zero**
  today.

### 6.3 Observation + Recommendation Engine (ADR 0024) — arc OPEN · Last reconciled 2026-07-30

The Mentor OS engine window ([ADR 0024](decisions/0024-observation-recommendation-engine.md),
contract in [`plans/observation-recommendation-engine-contract.md`](plans/observation-recommendation-engine-contract.md)).
One engine, mandatory chain: **Observation → Evidence → Recommendation → Because**.
Deterministic (D1 — no LLM in the path, owner-reaffirmed at Slice 2 review), consumed by
existing surfaces only (D6 — UI freeze holds).

- [x] **Slice 1 — the engine** (2026-07-30, `472a68c`): `mentor_observations` table, rules
  service (`observation_engine.py`), `/mentor/observations` + dismiss + `/mentor/recommendations`
  endpoints, D8 enforced at write, tests.
- [x] **Slice 2 — Mentor Notes speak** (2026-07-30, incl. the owner-review synthesis pass):
  the dashboard Mentor Notes card narrates the engine — deterministic narrator in
  `domains/mentor/lib/lucy-voice.ts` governed by the five stance laws (Voice Guide §7, Amendment 1). Owner
  review of the first pass ruled **synthesis, not enumeration**: the card speaks ONE thought
  (narrative → single-focus insight, multi-observation skills merged into one coherent claim →
  joint next step) with one "Practice it now" CTA; ALL evidence (seeds, volume, confidence,
  per-observation dismiss = C4) sits behind a single "based on what?" (D8, on request). The
  same review exposed an **engine rule misfire** — `QUIZ_STRONG_CODE_MISSING` fired on weak
  provisional skills, letting one card claim "keeps slipping" + "strong on quizzes" about the
  same skill → rules **v2** (fires only on firm/mastery rung, non-weak state; regression
  tests; old rows self-heal on refresh). D6 role separation started: the weekly-narrative card
  suppresses the skill the notes narration already speaks about.
- [x] **Narrator refinement pass** (2026-07-30, final owner review at 9.3/10 — **the Mentor
  Notes card is DONE, polish CLOSED, do not revisit**): no raw analytics in spoken lines
  (counts live in the "based on what?" disclosure), no unbacked concrete claims
  (`est_minutes` is a design constant → removed from Lucy's voice), "we'll come back to the
  rest". The arc's rulings are now a first-class decision:
  **[ADR 0026 — Engine decides, evidence proves, Lucy speaks](decisions/0026-engine-decides-evidence-proves-lucy-speaks.md)**.
- [x] **Slice 3 — remaining D6 consumers** (2026-07-31, branch `feat/observation-engine-slice3`,
  4 module-wise commits): **the D6 consumption map is COMPLETE — every surface consumes the one
  engine in its own register.** (A) Continue card speaks its `because` (resume register, from
  the lesson's own evidence states via lesson-context; never a fabricated readiness claim —
  dependency edges don't exist); (B) Learning-Map rows carry a one-word next action from their
  own reason code (blank when no urgent move — silence over filler); (C) chat opens knowing —
  deterministic invitation opener from active observations + the engine's observations ride in
  Lucy's system prompt (read-only, no refresh, dismissed rows excluded per D5), so replies
  start from the dashboard's picture. Verified in Docker; pre-existing provider-exhaustion
  test failures cross-checked as unrelated (identical without the change).
- [x] **Phase E — Mission Composer / "Today's Mission" — ✅ SHIPPED & FROZEN as LJX Phase A (closed 2026-08-06)**
  — merged into the LJX arc per LJX-R1 (one planner, two renderers); design brief with owner
  Step-3 rulings: [`plans/ljx-phase-a-mission-design-brief.md`](plans/ljx-phase-a-mission-design-brief.md).
  ALL FIVE SLICES BUILT 2026-08-05 (`0fac479`…`e2bdecd`): A1 composer + `GET /mentor/mission` +
  skip signal (10 pinned tests) · A2 Learning Journey Today renderer (six states) · A3 dashboard
  quiet line · A4 presence re-point (one spine) · A5 D8 promise-safe reflection. Acceptance e2e
  (30-second execution + one-planner agreement) green desktop+mobile against the rebuilt Docker
  stack; one 375px dense-row fix caught by the browser pass. Closed 2026-08-06: CI green, deployed, prod bundle-verified; hierarchy polish pass
  accepted (owner ratings: dashboard 9.5 · mission 9.2 · roadmap list 9.1); Phase A FROZEN,
  deferred micro-polish recorded in the brief. **Phase B (Journey View) B1+B2 SHIPPED
  2026-08-06 (`b0bbbd8`)**: position card (ancestry headline + Path X of Y + lesson-in-path,
  Continue CTA removed per Q1, % demoted to quiet secondary per Q3) + "Learning Journey"
  rename (Q2); one-question-per-section principle recorded. CI green, deployed, prod
  bundle-verified. Phase B ACCEPTED (owner). **Phase C (C1-C3)
  SHIPPED 2026-08-06 (`8604204`)**: hierarchy inversion (context strip, active week =
  hero), locked-week anticipation ("Unlocks after Week N" + warm next week), task-type
  icons; one-next-action golden rule recorded. CI green, deployed, prod bundle-verified.
  Phase C ACCEPTED & FROZEN (9.6; 5-second + G1
  both PASS; 3 metadata-gated observations recorded). **Phase D (Learning Calendar)
  SHIPPED 2026-08-06 (`27f7e6a`)**: `GET /progress/calendar` (3 pinned tests: UTC-day
  bucketing incl. naive datetimes, in-track review scoping, empty-day absence, month
  validation) + the collapsed "Your Rhythm" grid below the roadmap — three canonical
  markers (● ▲ ★) only, ‹ › month navigation, evidence-viewer day panel carrying facts
  and NO acts (owner rule). CI green, deployed, prod-verified (endpoint 401-not-404,
  renderer present in the served bundle). Awaiting owner look.
  ([ADR 0025](decisions/0025-mission-composer-phase-e-planner.md), contract in
  [`plans/mission-composer-contract.md`](plans/mission-composer-contract.md), D1–D10 all owner-✓).
  Deterministic day-pinned planner over the engine (`GET /mentor/mission`) + dashboard Today's
  Mission card (Continue Lesson + 1–2 recommendations with because-chains + 3–5 review MCQs;
  budget = upper bound; every item skippable; D8 closure reflection with promise-safety;
  success = evidence, not completion). v1 needs **no new onboarding** (existing
  `experience_level`/`learning_track` only); onboarding-as-prior (2 phases, star-ratings
  rejected) is the follow-on slice. OQ-3's difficulty adaptation lands here.
- **Priority ruling (owner, 2026-07-30):** completing the Mentor Loop end-to-end outranks all
  polish; the dashboard motion experiment is a parked side experiment and must never block
  this arc.
- **Motion experiment:** built, dashboard-only, **intentionally paused pending owner
  evaluation** — state-change-only motion + per-user last-seen snapshots; removable in one
  commit if rejected.
- **Agentic threshold (recorded, NOT scheduled):** LangGraph orchestration only when a surface
  must synthesize multiple deterministic systems (planner, observations, map, activity,
  lesson) into one message — a future layer above the engines, never a replacement
  (ADR 0026 §8).
- **Session checkpoint / canonical restart point:**
  [`plans/checkpoint-2026-07-30-mentor-visibility-arc.md`](plans/checkpoint-2026-07-30-mentor-visibility-arc.md)
  — read first when resuming. Slice 1–2 work lives on branch `feat/observation-engine-slice2`
  (module-wise commits, local, unpushed).

### 6.4 Learner Journey arc — Foundation SHIPPED to prod; walkthrough found a missing next-step authority · Last reconciled 2026-08-01

Owner ruling: Dashboard V1 is feature-complete, but **UX freeze only after an end-to-end
learner walkthrough satisfies** — and the next sprint is journey, not features.

- [x] **Learner Journey Audit** (2026-07-31, branch `docs/learner-journey-audit`):
  **[`plans/learner-journey-audit-2026-07-31.md`](plans/learner-journey-audit-2026-07-31.md)**
  — first-time walkthrough, every claim code-verified. **4 🔴 critical** (no read path for
  exercise attempts → quizzes visibly reset; lesson completion unreachable from the lesson;
  challenge result dead end; Mock Interview is non-functional scaffolding on a dashboard
  shortcut), **7 🟠 high** (fragmented completion state machine, dashboard IA overload,
  missing practice-entry register, unreachable Topic Practice, no finish moment, chat can't
  return to the lesson, empty-quiz dead end), 6 🟡, 3 🟢. Includes suggested fix order.
- [x] **Owner review of the audit** (2026-07-31) — order tightened product-first; rules set:
  **new features BANNED** (no animation/onboarding polish/orchestration/marketing/badges),
  dashboard **feature-frozen except IA cleanup**, and the **three-review rule** (no page is
  complete until Technical + Learner-Journey + Emotional reviews pass). Exit condition for
  polish: one full cycle *Lesson → Quiz → Review → Practice → Dashboard → Next Lesson*
  without confusion, dead ends, duplicate actions, or state loss.
- [x] **Emotional Journey Audit** (2026-07-31):
  [`plans/emotional-journey-audit-2026-07-31.md`](plans/emotional-journey-audit-2026-07-31.md)
  — 16 first-time beats rated guided/flat/abandoned. Pattern: excellent at *observation*
  moments (failure, return, decay), absent at *completion* moments (finish reading, finish
  quiz, pass challenge). Baseline table for review #3.
- **Phase 1 — Learning Journey Foundation (owner order, do not leave this phase):**
  - [~] **Step 1 — Completion State Machine**: contract **RATIFIED** (D1–D7 ✓; Amendment 1:
    OQ-1 review-before-practice = wrong-answer review, OQ-2 fullscreen checkpoint quiz,
    OQ-3 challenge never gates mastery → separate `challenge_proven` marker + hidden engine
    confidence) — [`plans/completion-state-machine-contract.md`](plans/completion-state-machine-contract.md).
    **Backend SHIPPED** (2026-07-31, branch `feat/learning-journey-foundation`, 4 commits):
    `lesson_state_service` derivation + `GET /progress/lessons/{id}/state` + act endpoints
    (open / finish-reading / quiz-review-complete) + Alembic `e8a1b4c7d2f9` (applied) + 10
    contract-pin tests (28 green with engine suite).
    **Surface migration (Amendment 2 — legacy DELETED, never fallback'd): 3 of 6 done**
    (2026-07-31): ✅ Lesson Viewer (open act + explicit finish-reading act + state-derived
    completion; sibling-completed read deleted), ✅ Checkpoint Quiz / practice workspace
    (auto-setComplete + local answered set DELETED; progress bar reads server facts →
    survives reload; wrong-answer review act added; passed ← challenge_proven),
    ✅ Lucy (lesson-context carries state + confidence + challenge_proven).
    **ALL SIX SURFACES MIGRATED (2026-07-31): Step 1 code-complete — ⏸ AWAITING OWNER
    WALKTHROUGH.** Remaining three landed same day: ✅ chapter rail (bulk
    `GET /frameworks/{id}/lesson-states`, ONE call — `completedLessonIds` deleted),
    ✅ Dashboard (Continue renders the canonical state chip; render-only), ✅ Roadmap
    verified clean (its "completed" is roadmap-task state, no lesson re-derivation) +
    Progress API true via the **aggregate bridge** (`sync_legacy_completed` materializes
    legacy `completed` from the derivation at fact-write points — deleting frontend
    setComplete had orphaned summary/resume/emails). **Live API chain: 10/10 owner
    checklist checks passed** (unread→reading→finish→quiz_done(wrong=1)→reviewed→
    practiced; summary=1; bulk consistent; Lucy context consistent; resume advanced).
    Amendment 2 also rules: Checkpoint OVERLAY (not modal), derived `interrupted` hint
    (never stored). **NO Step 2 code until the owner verifies the chain on localhost.**
    **PRODUCT WALKTHROUGH GATE run 2026-07-31** —
    [`plans/product-walkthrough-2026-07-31-step1.md`](plans/product-walkthrough-2026-07-31-step1.md):
    scenarios A–E walked as real learners (happy path, interrupted, partial quiz + refresh,
    practice-first, logout/login) + a vocabulary audit. **2 defects found and FIXED in
    Step 1, not deferred:** (W1) the aggregate bridge fed itself back into the derivation —
    `reading_finished` was inferred from `completed`, claiming an act the learner never
    took; reading is now a pure act and the legacy column satisfies the quiz gate only
    (pinned by test); (W2) five vocabularies for one state (Complete / Completed / DONE /
    "lessons mastered" / canonical) → all surfaces now render `LESSON_STATE_LABELS`, and
    the "lessons mastered" overclaim (audit H1) is retired. All scenarios re-run green
    (11 tests). Logged-not-fixed (later steps): no finish moment after the quiz (Step 3),
    `interrupted` presentation (Step 3), dashboard's three competing voices (Step 5).
  - [~] **Step 2 — Quiz Experience arc** (owner ruling 2026-07-31: NOT an API task — attempt
    persistence, checkpoint overlay, quiz review, continue and lesson resume ship as **one
    cohesive learner experience**). Step 1 is 🧊 FROZEN — see
    [`plans/phase-freeze-register.md`](plans/phase-freeze-register.md).
    - [x] **2A — Attempts read path** (contract D5, closes journey-audit C1):
      `GET /progress/lessons/{id}/attempts` → latest attempt per exercise + attempt count;
      orphan-tolerant (ADR 0010) and **revision-aware** (`stale` when the question was
      regenerated — an old answer is never painted onto content the learner never saw).
      5 tests.
    - [x] **2B — Hydration**: answered questions come back answered, with the outcome and
      "N attempts so far"; restored questions keep their stored option order; **"Answer
      again"** keeps a new attempt reachable (without it the `practiced` rung would be
      unreachable on a revisit); stale records say so instead of restoring.
    - [x] **2A+2B FROZEN** 2026-07-31 (owner-approved) — see
      [`plans/phase-freeze-register.md`](plans/phase-freeze-register.md). A **learner demo**
      now records itself every run (`frontend/e2e/learner-demo.spec.ts`: video + numbered
      stills of arrive → finish reading → quiz → reload → remembered → dashboard), which
      immediately caught a restored answer being re-graded client-side instead of trusting
      the server's verdict.
    - [x] **2C — Checkpoint Overlay · 🧊 FROZEN 2026-07-31** (owner review, 9.4/10).
      Design approved with six rulings that override the proposal where they differ
      ([`plans/checkpoint-overlay-design.md`](plans/checkpoint-overlay-design.md) §1a):
      **focus layer** (dim + blur, lesson stays visible) not an opaque takeover; **inline**
      trigger, never sticky; quiet **"Quick Check · 1 of 2"**; **skippable and skipping is a
      non-event** (needs no stored fact — "unanswered" is already derivable, D2); **scroll
      position sacred** (body portal over a never-unmounting lesson + scrollbar-width
      compensation; pinned at ≤2px by the demo); **Lucy frames, the system asks**. Adds no
      state, fact or endpoint. Verified the layer is topmost over sidebar/header/content.
      Recording archived: [`demos/phase-2c-2026-07-31/`](demos/phase-2c-2026-07-31/).
    - [x] **2D — Finish & Review · 🧊 FROZEN 2026-08-01** (owner-closed).
      Approved 9.7/10 with rulings (§1a): warmth is earned from a demonstrated change and
      **never claims mastery from a quiz**; **completion breathes** (the next step arrives
      only after the moment lands); the review **walk** is the review act; exactly ONE next
      step. The learner demo caught **two real races** during the build (re-deriving before
      the attempt persisted → the crossing was missed; opening the layer before the
      attempts read landed → a learner who just answered wrong was told "that part is
      behind us"), plus a false-passing assertion. Recording:
      [`demos/phase-2d-2026-07-31/`](demos/phase-2d-2026-07-31/). Design:
      [`plans/finish-and-review-design.md`](plans/finish-and-review-design.md) (D1–D8 +
      3 OQs). Closes the emotional audit's headline gap (the quiz finishing as a pill
      flip). Reuses 2C's focus layer; fires on the **ladder** crossing into `quiz_done`;
      the review walk **is** the review act (replacing Step 1's stopgap box); warmth is
      earned from a demonstrated change and silent when nothing moved — OQ-1 flags that
      "you understand X now" asserts more than quiz evidence licenses (C8). No new state,
      fact or endpoint.
    - [~] **2E — Resume Continuity · BUILT 2026-08-01, ⏸ awaiting the final Product Freeze walkthrough** —
      [`plans/resume-continuity-design.md`](plans/resume-continuity-design.md) (D1–D8 +
      3 OQs). Owner's objective: restore **context, not just state** — *"Lucy remembers
      where I stopped, what I was doing, and what makes sense next"*. A voice and
      composition slice, not a data slice: the Continue card is the only home (no fourth
      dashboard voice), `interrupted` is derived (never stored), and the sentence names
      where they stopped from the ladder's own facts. Owner rulings (§1a) OVERRODE two
      proposals: the **interruption threshold is gone** — continuity is driven purely by
      ladder state, never elapsed time, so the line reads the same after 15 minutes or 5
      days; and the Voice Guide stays unchanged, so there is **no absence-aware language**
      (no "Welcome back", no day counts) — the where-line is the opener and the CTA is
      neutral continuation. Each rung has its own register, and the card answers three
      questions: where did we stop · why is this next · continue. Recording:
      [`demos/phase-2e-2026-08-01/`](demos/phase-2e-2026-08-01/).
    - [x] **PRODUCT FREEZE WALKTHROUGH RUN 2026-08-01 (owner).** Foundation shipped to
      production first (PR #41 → prod, endpoints verified live). The walkthrough found
      **8 real journey issues** and the owner's ruling was **audit before any fix**:
      [`plans/journey-consistency-audit-2026-08-01.md`](plans/journey-consistency-audit-2026-08-01.md).
      **Root cause (verified in source, not inferred):** there are **two models of "where
      the learner is" at two granularities and nothing composes them** — `learner_state.resume`
      (ADR 0021) answers *which lesson* via a single bit (`id not in completed`), while the
      ladder answers *which rung inside a lesson*; the ladder was added second and **nothing
      taught Resume it exists**. So no component can answer *"what do I do now?"*, and six
      screens each invent an answer. 4 of 8 findings collapse into that one cause
      (quiz skippable · practice undiscoverable · quiz footer offers Back/Next but not
      Review/Practice · dashboard says "Continue Reading" after reading is done — the last
      one would be wrong **even with a perfectly fresh fetch**, because Resume has no word
      for "quiz pending"). Two more causes: **no invalidation after an act**
      (`coreReload` is declared and depended on but `setCoreReload` is **never called** —
      a refresh hook nothing triggers; the browser-cache contribution is ⚠️ unverified and
      must be probed, not reasoned), and **two standalone cheap bugs** (onboarding "Skip"
      and its primary CTA call the *identical* handler — a control that lies; profile never
      reads back the onboarding answers). **Blocking decision for the owner: is the journey
      GUIDED (sequence enforced) or ADVISORY (recommended)?** — it changes the shape of the
      next-step authority, and roadmap gating (finding 6) is a fork, not a defect.
      **Foundation is NOT closed**; the fix order is proposed in the audit and no code has
      been written.
  - [x] **Step 2F — Journey Consistency · 🧊 EPIC CLOSED 2026-08-02** (tags `journey-authority-slice2`, `journey-authority-slice3`; lessons in [ADR 0027](decisions/0027-journey-authority-lessons-learned.md)). Slice 1 authority + deterministic engine, Slice 2 six surfaces migrated (12/12 acceptance), Slice 3 freshness (12/12 desktop + mobile). Reopens only for a production regression or a deliberate change of learner guidance; future UX work CONSUMES it. (NEW, from the 2026-08-01 walkthrough; supersedes
    the old Step 3/4 framing because both were symptoms of the same missing authority).
    Order: ~~0) guided-vs-advisory~~ **✅ RULED 2026-08-01 — GUIDED DEFAULT + ESCAPE**: the
    next act is primary on every surface, everything else demoted but reachable, **nothing
    hard-locked**. Consequences: finding 6 (roadmap) stops being a fix — it keeps navigating
    and gains a *derived* "you're ahead of your path" hint; no surface needs unlock rules;
    and **"log the skip-ahead" is REJECTED** as it contradicts the frozen 2C ruling that
    skipping is a non-event needing no stored fact (D2 — "unanswered" is already derivable).
    **ORDER OVERRIDDEN BY THE OWNER 2026-08-02** — Claude proposed the two cheap onboarding
    fixes first; the owner rejected that sequencing: *"the biggest trust breaks are inside
    the core learning journey, not onboarding"*. Onboarding (skip, profile summary, editing
    answers) is **polish and moves AFTER** the loop is coherent. Contract proposed:
    [`plans/journey-authority-contract.md`](plans/journey-authority-contract.md) — one job
    (*"what is the ONE thing to do next, and where?"*), composes Resume + the ladder and
    **never becomes a third model**, server-side single implementation with two call shapes
    (global + lesson-scoped) pinned by an agreement test, a **closed** act vocabulary
    (every act either earns the next rung or moves lesson), and D4's single rule that makes
    the guided-default ruling mechanical: *the control matching the primary act renders
    primary, every other control renders quiet and stays clickable* — no per-screen
    hierarchy judgement. Carried on the two **existing** payloads (zero new round trips);
    act endpoints return the new next action, which removes most of Cause B by construction.
    Build order: **1)** authority + vocabulary (backend only, zero learner-visible risk) →
    **2)** consumption by **all six deciders in ONE slice** (a half-migrated journey is worse
    than today's) → **3)** invalidation sweep (browser-probe first) → **4)** Dashboard IA →
    then onboarding.
    **CONTRACT REVIEWED 2026-08-02 (owner, 8.5–9/10) — Amendment 1 accepted, ALL 4 OQs RULED.**
    Owner additions: **A1** the act carries a `reason_code` (closed enum, never a sentence —
    the Authority codes, the Observation Engine renders); **A2** it carries `certainty`
    (`certain` | `competing` | `assumed`) — *rule* certainty, not model confidence; **A4**
    (new) the Authority **recommends, never polices** — a learner who navigates elsewhere is a
    normal state, not an error state, and nothing is recorded about it. Rulings: OQ-1 the
    challenge is **never** primary (*"challenge proves mastery, it doesn't earn it"*); OQ-2
    the **in-progress lesson wins** over a due review (interruption destroys retention); OQ-3
    **"evidence decides"** overrides Claude's "practise always".
    ⚠️ **Two traps flagged rather than silently implemented:** (i) OQ-3 as written loops an
    **untagged** lesson on `continue_practice` forever — `mastered` needs skill evidence and
    untagged lessons are deliberately capped at `practiced` — so A3 adds a third branch
    terminating at `practiced` with `certainty: assumed`; A2 is exactly what makes that honest
    instead of a silent lie, and it surfaces the tagging gap in data. (ii) **Two naming
    collisions:** `reason_code` vs the existing `resume_reason` (demoted to legacy — no new
    readers, deleted after slice 2, per "delete legacy, never fallback") and `certainty` vs
    `LessonState.confidence` (which means mastery-evidence strength — the act field is
    `certainty`, no exceptions).
    **Version gate before acceptance (owner, 2026-08-02):** experiment validity — Source →
    Image → Container → Test must be the same commit. `GET /health` exposes baked
    `git_commit`; journey-authority e2e `assertRunningBuild()` refuses to start on mismatch
    or `unknown`. Port-check ≠ version-check.
    ✅ **EPIC CLOSED 2026-08-02** — Slices 1–3 frozen (`journey-authority-slice3`), lessons in
    [ADR 0027](decisions/0027-journey-authority-lessons-learned.md).
    ⚠️ **Reopened ONCE, deliberately: Journey Authority 2.0.1 — Contract Correction** (owner
    ruling, 2026-08-02). Runtime invalidated an assumption the freeze rested on — *activity
    alone fully determines the learner's position* — which is false for every newly onboarded
    learner: a learner who chose Python but had not opened a lesson got `start_track`, i.e. an
    invitation to choose the track they had just chosen. Fix is **Resume input completeness
    only** (`activity → else chosen track → else no track`); no act, reason code or certainty
    value added, so **not a contract amendment**. Reopen conditions are now three, not two —
    the third (evidence invalidating an accepted assumption) requires showing the assumption,
    the disproving evidence, and why the vocabulary cannot already express the truth.
    Sibling ruling: `users.experience_level` is **nullable** and registration supplies nothing
    — a required fact is enforced by asking, never by defaulting.
    ⚠️ **Reopened a SECOND time: Journey Authority 2.0.2 — Contract Correction** (owner
    ruling, 2026-08-04, condition 3). 2.0.1's own sibling assumption — *activity is always
    activity on the learner's current track* — was disproved by production: a learner with a
    Python profile + Python roadmap + JavaScript Continue card after a deliberate track
    switch. Fix is again **Resume input scoping only** (`in-track activity → else chosen
    track → else no track`); journey act sees only in-track reviews (full queue stays on
    /progress); Lucy's lesson inference follows the same filter; old-track history is never
    deleted and re-activates on switch-back. Commit `4c56590`; pins in
    `test_journey_authority_2_0_2.py`; the 2.0.1 pin that encoded the disproved assumption is
    amended with its supersession recorded. Full record:
    [`plans/phase-freeze-register.md`](plans/phase-freeze-register.md) §2.0.2.
    ⚠️ **Reopened a THIRD time: Journey Authority 2.0.3 — Scope-Anchor Correction** (owner
    ruling, 2026-08-27, condition 3). `current_journey.resolve()`'s own goal-vs-legacy authority
    was already correctly wired into `/journey`, the dashboard's legacy Continue card,
    `mission_composer`, `planner_service`, and `resume.current_lesson` — but
    `learner_state._scope_anchor()` (which `progress`/Mentor-Notes stats and `unlocks` hang
    their ancestry on) was the one caller never extended: for a goal-first learner it still fell
    through `current_lesson (nulled) → last_completed → last_opened → learning_track's first
    lesson`, resurrecting stale technology-track evidence (e.g. "Building REST APIs with
    FastAPI 1/7") as the ACTIVE goal's current progress after Redo Onboarding. Fix is the same
    shape as 2.0.1/2.0.2 — **scope input correction only**: `_scope_anchor` now gates on
    `current_journey.kind == KIND_GOAL` and anchors to the first completed lesson on the
    *active goal's own* `lesson_ids`, else `None` ("no evidence yet" rendered honestly) — never
    on evidence from a goal/track that isn't currently active. Not a hide-Python hack: verified
    across the full transition matrix on one learner (Python track → Redo → Interview Prep
    JD#1 → Redo → Skill Enhancement/Python → Redo → different JD#2) that old evidence
    legitimately RESURFACES as current when its own technology/skill becomes the active goal
    again (Skill Enhancement→Python), and stays excluded when the active goal doesn't cover it
    (Interview Prep JD#1, JD#2) — confirming the fix is `current_journey.lesson_ids`-driven, not
    a special case. Legacy no-goal learners unaffected (unchanged fallback chain). Frontend
    audit found no client-side cache (no `persist` middleware, no SWR/react-query) that could
    show a previous goal's stale data — `/dashboard`, `/journey`, `/goal` each fetch
    `/learner/state` / `/goal-path/current` fresh on every route mount. 56/56 affected backend
    tests pass. Verified via live API calls (register → onboard → complete lesson → redo →
    goal/JD → inspect `/learner/state`) rather than a headed browser (no Playwright/chromium-cli
    available in this session) — a literal UI screenshot pass remains a nice-to-have, not a
    blocker, given the architecture-level (API + frontend-source) evidence.
    **Last reconciled:** 2026-08-27.
  - [x] **Onboarding v1 — FROZEN 2026-08-02** (tag `onboarding-v1`;
    [ADR 0028](decisions/0028-onboarding-freeze-lessons-learned.md)). Ran as a **brand-new
    discovery** per the owner — no assumptions inherited from Journey Authority except its
    public contract. Collects the four durable facts (`goal`, `learning_track`,
    `experience_level`, `weekly_commitment`); state is **derived**, never stored; one answer
    is one write; `ready` means the roadmap EXISTS (a 200 from `generate()` is a different
    claim). Acceptance at freeze on build `5f2c243`: **13/13 desktop + 13/13 mobile** across
    `learner-story` (incl. the per-track matrix), `journey-authority`, `journey-freshness`,
    `onboarding-regression`; backend 868 passed with 9 failures all in the LLM-dependency
    class (backlog 0b). Discovery pins archived to `e2e/archive/` with their outcome recorded
    and superseded by `e2e/onboarding-regression.spec.ts`.
    **Known limitation:** roadmap generation is LLM-quota dependent, so a degraded first
    session is possible — the product says so rather than celebrating.
    **Last reconciled:** 2026-08-02.
  - [ ] **Step 3 — Lesson Finish Experience** (kills the dead ends; contract D6) —
    **absorbed into 2F step 2**: the dead ends ARE the missing authority.
  - [ ] **Step 4 — Practice Entry register** ("You understood the idea. Now prove it in code.")
    — the register is still needed, but discoverability is 2F step 2, not copy.
  - [x] **Step 5 — Dashboard IA cleanup** — 🧊 **FROZEN 2026-08-03** (tag `dashboard-ia`;
    [ADR 0029](decisions/0029-dashboard-ia-freeze-lessons-learned.md)). Contract
    [`plans/dashboard-ia-contract.md`](plans/dashboard-ia-contract.md). OQ-1=A Resume
    composer · OQ-2=`all_caught_up` → "Continue your learning" → `/roadmap` · OQ-3=R7
    deferred · D7 consumer. L2: `dashboard-ia-runtime` **20/20** desktop+mobile (incl.
    F4 no-heartbeat → `continue_practice`). Reopen only for correctness.
    **Last reconciled:** 2026-08-03.

- **Experience phase (2026-08-03):** Foundation complete. Design lens:
  [`product/experience-manifesto.md`](product/experience-manifesto.md). Sprint order: Lucy
  Presence → Dashboard polish → Roadmap UX → Mentor chat.
  - [x] **Sprint 1 — Lucy Presence** — 🧊 **FROZEN 2026-08-03** (tag `main`, commit `bb2eec6`). Pass 1–4 complete, 400ms stance crossfade + surface integration deployed. Emotion: *"I'm not learning alone."*
  - [ ] **Sprint 2 — Dashboard Polish** — ✅ **UNBLOCKED 2026-08-04** (Learner Initialization P0 +
    Mobile Lesson Layout P0 both closed, production-verified — see §Current Known Issues). Ready to
    start. Mantra: *"Remove. Don't add."*
  - [ ] **Sprint 3 — Roadmap UX** — Pending Sprint 2.
  - [ ] **Sprint 4 — Mentor Experience** — Pending Sprint 3.
  - [ ] **Step 6 — Mock Interview** (wire or remove — before beta, not sooner)

- **Phase order AFTER the Foundation closes (owner, 2026-08-01):**
  `Dashboard IA cleanup (H2) → Practice Experience → Challenge Experience → Progress →
  Roadmap → Mentor OS Intelligence → Agentic Lucy (ADR 0027)`. Practice is acknowledged
  as the weakest surface today; that is deliberate sequencing, not an oversight.
- **The last gate:** [`plans/product-freeze-walkthrough-checklist.md`](plans/product-freeze-walkthrough-checklist.md)
  — the owner walks the full route as a learner against seven questions. **No code is
  written while it is pending**, and the Foundation is not declared complete until it
  passes.

---

### 6.5 Mentor Presence Entry Point — arc OPEN · Last reconciled: 2026-08-03

**Sprint 1 design process LOCKED (owner, 2026-08-03) — docs close, browser open.** No more
manifestos / ADRs / reference docs for this sprint; the existing lens
(`experience-manifesto.md`) + screen rules (frozen) + sprint reference are the whole spec.
Workflow: **Pass 1 Static Guardian (5-second review → Keep/Reject) → Pass 2 Presence (browser,
Keep/Reject) → Pass 3 Expressions (browser, Keep/Reject) → Pass 4 Final polish → Ship.**
**No committee design** — ≤4 mockups per iteration, one question per iteration
(mentor? → calm? → competes with lesson? → trust?). **Stop rule:** if Guardian passes the
5-second test in the browser, **ship it** — Sprint 1 goal is *"a learner immediately understands
Lucy is their mentor,"* not a perfect Lucy; 90%-shipped beats a 95% never-shipped. Source of
truth for the running sprint: [`product/lucy-presence-sprint1-reference.md`](product/lucy-presence-sprint1-reference.md).

**Pass audit 2026-08-03 — code-level compliance verified; owner 5-second review still the
gate.** Pass 1 **KEEP**: the shipped Guardian IS the canonical product-wide identity (owner
ruling 2026-08-01), and per the stop rule we ship it rather than chase three asset-less
directions. Pass 2 compliant: `domains/mentor/lib/lucy-motion.ts` (frozen) contains only the allowed
vocabulary — breathe (`breatheMs`), posture, tilt, turn, gaze — with `guarding` as the
quietest state (5600ms breath, posture 0.05, "settled stillness"); no waving/bouncing/jumping
exists anywhere in the motion model. Pass 3 compliant by construction: the entry point shows
one static `LucyFace` + a 6s greeting moment, never expression churn, and expressions are
resolved by `expressionFor(mentorState)` (presence map) with `neutral` as home
(`settleExpression`) — no surface picks artwork, so no surface competes with the lesson.
Pass 4: pending the owner's 375px/desktop walkthrough (open item below).

Lucy stops being a floating chat button and becomes the product's resident mentor presence.
Tracked as its own row at owner request (2026-08-02) — it is **identity, not UI polish**: this
is the milestone that answers "when did Lucy become the primary entry point to Praxis?"

Ratified in [`product/lucy-screen-rules.md` §5](product/lucy-screen-rules.md), which withdraws
the 2026-08-01 face ruling's launcher carve-out. The amendment is **conditional**: the earned
greeting and its day latch are what keep §3.2 ("never a floating support widget") satisfied. If
they are descoped, the amendment lapses and the launcher owes a return to `MessageSquare` — a
face without a voice is the support-bot avatar the original ruling named.

- [x] **Her face on the entry point** — `LucyFace` replaces the neutral `MessageSquare`; dark
      disc rather than a solid-primary FAB plate, so the photographic art is not fought by the
      fill. *(Risk: Low)*
- [x] **Earned, contextual greeting** — sourced from `greeting_seed` on `GET /mentor/presence`,
      Journey-Authority-derived. The entry point never composes a next-action claim of its own.
      Copy length is capped by the presence map's `maxLines` for the resolved state, not by a
      number chosen at the call site. *(Risk: Low)*
- [x] **Greeting is a moment, not furniture** — per-LOCAL-day latch (`domains/mentor/lib/lucy-greeting-latch.ts`)
      with one event-driven reappearance when `lead === "celebration"` (backend raises it only on
      a milestone continuity note). Auto-dismiss at 6s. Fails OPEN when localStorage is
      unavailable. *(Risk: Medium — see the untested-logic note below)*
- [x] **Expression resolved, never chosen** — `mentorStateForLead()` added to
      `domains/mentor/lib/lucy-presence-map.ts` so the delivery vocabulary (`lead`) and the mentor-state
      vocabulary meet in the map rather than in a component. Unknown leads fall to `idle`
      (`maxLines: 0`) — present and silent, never a guessed tone. *(Risk: Low)*
- [x] **Ambient signal locked** — the amber dot stays "Lucy has something meaningful for you"
      (today's focus), never an unread count and never a pulse. Already shipped; §5 fixes it.
- [x] **Calm-presence tuning pass** (owner, 2026-08-02, after seeing it live) — face 36→32px
      (`LucyFace size="lg"`, the named avatar role rather than a magic number), disc 56/64→48/56,
      glow alpha .4→.25 (~38% down), ambient dot 14→12px, and +8px clearance over the mobile
      nav. Owner's standard for this component, worth quoting because it settles future
      arguments: **"Calm mentor, not attention-seeking chatbot."** *(Risk: Low)*
- [x] **Instrumented responsive pass at 375 × 812 and 1440 × 900** (Playwright, headless
      Chromium, real login, measured geometry + computed style — not reasoning about markup).
      Found and fixed three defects that reading the JSX would not have caught:
      1. the bubble rendered flush at `left: 0` on mobile — the width cap did not subtract
         `--lucy-lane`, which pushes the whole column ~96px inward;
      2. text was cut horizontally mid-word — `overflow: hidden` clips to the **padding** box,
         so the overflowing line painted its first ~10px into the bubble's own bottom padding;
      3. after moving the clamp to an inner element, `line-clamp` silently stopped working.
         It functions by setting `display: -webkit-box`, so **anything that wins on `display`
         disables it while `-webkit-line-clamp` stays in the computed style** — it reads as
         configured and does nothing. A `block` utility did it on the span; on the padded div
         Chromium blockified `-webkit-box` to `flow-root` because that div is a flex item.
      *(Risk: Low — all three fixed and re-verified against the running container.)*
- [ ] **Owner walkthrough at 375px and desktop** — an instrumented pass is not the owner's
      pass; taste and hierarchy still need eyes.
- [x] **RESOLVED — two Lucys on one screen.** Owner chose (a) on 2026-08-02: the corner body
      register is retired, and the entry point is the single corner presence. `lucy-shell.tsx`
      no longer renders `<LucyBody/>`; `lucy-body.tsx` is **kept, not deleted** — it is the only
      thing that can carry expression at size, so it is what comes back if full presence is ever
      wanted again. Consequence handled in the same change: `--lucy-lane` was reserved for the
      *body* with the button parked beside it (hence `right: 112px`), so the lane was resized
      96→80px to reserve the *button*, and the button moved to the true corner (`right: 1rem`).
      SP-5 is unchanged — she still gets reserved space rather than floating over the work; only
      the lane's occupant changed. Verified: exactly two Lucy images remain on `/learn` (the
      compact card and the entry point), enumerated from the live DOM.
- [x] **RESOLVED as a side effect — the warming-up greeting now fits its cap.** With the column
      at the true corner the bubble gets its full 272px instead of 239px, and the seed lands in
      two complete lines with no ellipsis at 375px. Note this is resolved **for this copy, not
      structurally**: a longer seed would still truncate, and `maxLines` remains a cap on what
      Lucy may say rather than a licence to cut her off.
- [ ] **⚠️ The day latch has no automated test.** `frontend/` has **no unit-test framework** —
      only Playwright e2e — so day rollover, the celebration re-fire, the per-user key and the
      fail-open path are all verified by reading only. This is the highest-risk item in the row:
      the latch is the amendment's load-bearing condition, and a latch that silently never
      fires turns Lucy mute (widget) while one that never latches turns her into furniture
      (nag). Decide between standing up vitest and covering it in e2e. *(Risk: Medium)*

**Not taken, deliberately:** top-right placement (the compact mock's position) — it trades a
solved collision set (mobile nav, dock composer, the `--lucy-lane` reservation) for an unsolved
one (notification bell, messages badge). **Closed, not merely blocked — per-expression faces on
the entry point are NOT WANTED** (owner, 2026-08-02: *"ab yellow dot aur glow hi kaafi hain. Face
ko aur flashy mat banana."*). The route was already obstructed, and the owner has now ruled the
destination undesirable, so this is settled rather than deferred:
`LucyExpression` falls back to the same static face at ≤32px and renders a tall portrait above
it, and per `scripts/make-lucy-face.mjs` the eleven expressions do not share a framing, so this
needs eleven measured crop boxes. The mentor state reaches the learner through the greeting
instead.

---

### 6.6 Research-Augmented Generation (Phase 1) — arc OPEN · Last reconciled 2026-08-11

**NOT beta-blocking.** `RESEARCH_ENABLED` defaults to **false**, and with it off (or with no
research pack) grounding takes the byte-for-byte path it always has — verified, not assumed.
Deliberately filed here rather than inside Gate 1's checklist so it cannot be read as blocking
the beta.

**The problem it fixes.** Generation is grounded only in an optionally admin-uploaded JSON
dataset. Most Learning Paths have none, so `_ground_source_step` falls back to the lesson's
`raw_content` seed — roughly **200 characters** (`path / lesson / topic / objective /
exclusions`). All four sections, ten MCQs, the glossary, the coding challenge and the review are
generated from that. In practice: the model's own memory with a lesson title attached.

**Spec:** [`openspec/changes/research-augmented-generation/`](../openspec/changes/research-augmented-generation/)
(proposal + design D1–D16 + 3 delta specs + 57 tasks). Phase 1 sources: official documentation,
permissively-licensed official GitHub, RFCs. YouTube and Stack Overflow are excluded
**permanently**, not deferred (ToS; CC BY-SA share-alike does not fit the project's planned
content model).

- [x] **Group 1 — schema** (additive, deploys alone). `DataSource.kind` (`upload` | `research`)
  + licence/version/trust/disabled/stale provenance; `ContentChunk` classification +
  `evidence_type`; `LessonCitation.composite_rank`; `ResearchRun` model. Migration
  `c7a3e15b9d24`. **`create_all` ↔ Alembic parity verified** by diffing a schema built each way —
  all four tables identical.
- [x] **Group 2 — source registry + licence gate.** `services/source_registry.py`: trust tiers,
  URL pre-gate (no network — a rejected candidate costs zero fetches), licence policy where
  **unknown = forbidden** and config can only *narrow* the permitted set, never widen it.
- [x] **Group 3 — trust-aware retrieval.** Deterministic composite rank (semantic + trust +
  version + objective). **Untiered corpora are returned untouched** — same list object, no keys
  added — so an admin upload cannot be reordered by this change.
- [x] **Group 4 — research workflow.** DBOS pipeline (discover → licence gate → version pin →
  normalize → chunk → embed → store), three swappable providers behind a registry (Tavily / Jina
  Reader / GitHub licenses API), persist-once behind an advisory lock. **Normalisation is
  deterministic — no LLM anywhere in research**, so it costs zero generation quota.
- [x] **Group 5 — generation integration.** Per-consumer retrieval: each section and each
  exercise slot retrieves its own evidence, each independently capped at the **unchanged**
  `MAX_SOURCE_CHARS = 3000`. Draft-first, `slot_key`, `target_count = 10`, the 4-section plan and
  the review loop are all untouched.
- [ ] **Group 6 — admin API + surfaces.** ⏸️ **BLOCKED on file ownership**, not on design: it
  needs `api/v1/admin.py`, which currently carries another workstream's uncommitted admin-dashboard
  changes. Do not start until that file is free.
- [~] **Group 7 — rollout.** 7.6/7.7 (this entry + CLAUDE.md) done. **7.3/7.4 deliberately
  deferred** until Group 6 lands: they need provider keys, one chosen dataset-less path, real
  search/fetch calls, and a disk-footprint measurement — running them mid-implementation would
  leave a half-state between build and validation.

**Verification posture.** Behavioural assertions were executed against the real modules and live
Postgres (Group 2: 61 · Group 3: 24 · Group 4: 39 · Group 5: 30 — all passing, and re-run as
regression after each later group). The **pytest files are written but have NOT been run**:
`.dockerignore` excludes `app/tests/` from the image (correct — a production image should not
carry tests), which is also why `pytest` is absent from it. Treat them as **CI-pending**; do not
record them as passing until CI runs them, `test_exercise_identity_contract.py` included.

**Four defects were found by verification rather than review**, which is the main argument for
this posture: DBOS `retries_allowed` defaults to **False** (so the network steps had no retries at
all); the workflow constructed its providers inline, making the fakes unreachable and turning an
"offline" test into a live network call; `_ingest_source_step` could double-insert chunks on a
retry *or a crash before checkpoint*; and base retrieval read chunks from a **half-built** pack
that the research gate had correctly refused.

**Not committed.** All of it is uncommitted in the working tree — commits are blocked on this
machine by an environment-level guard. Backup: `scratchpad/research-work-backup/`.

### 6.6b Research-Grounded Generation Quality (Phase 2) — arc OPEN · Last reconciled 2026-08-11

**Why a second phase.** Phase 1's real-provider rollout proved the *input* improved a great deal
and the *output* barely moved. Two root causes, both found by reading the code rather than by
re-prompting: **the pinned version was never passed to any prompt** (so version fidelity had not
failed — the model was never told), and **`evidence_type` was discarded when the prompt was
built** (`"\n\n---\n\n".join(...)` flattened typed chunks into an untyped blob).

**Spec:** [`openspec/changes/research-grounded-generation-quality/`](../openspec/changes/research-grounded-generation-quality/)
(proposal + design D1–D7 + 2 delta specs + 41 tasks, all groups complete).

- [x] **D1 version visibility** — `pinned_version` threaded into `generate_section`,
  `improve_section`, `generate_exercises`; worded "be consistent with this version", never
  "mention the version".
- [x] **D2 typed evidence units** — `_assemble_evidence` emits labelled blocks
  (`[CODE]`/`[WARNING]`/`[API]`/…), dropping **whole units** at the 3000-char cap rather than
  truncating mid-block. Untyped upload chunks render unlabelled, so the dataset path is unchanged.
- [x] **D3 conditional research block** — every research-specific instruction is gated on evidence
  actually being present, because the prompts are shared and **24 of 25 Learning Paths have no
  pack**. The no-evidence prompt is **byte-identical** to a pre-change artefact captured by
  intercepting `_run_llm`.
- [x] **D4 evidence-anchored MCQ gate** — deterministic, in `exercise_validators.py`, applied only
  to research-grounded slots.
- [x] **D5 fidelity instruction** — prompt-side only; deliberately **no** "output must contain
  every command from the evidence" check.

**Outcome, measured on the same lesson: one probe improved, five unchanged, none regressed.**
The MCQ went from pure recall (*"Which class is used to define typed request bodies…"* →
`BaseModel`) to evidence-anchored (*"Which command installs FastAPI along with its standard
dependencies…"* → `uv add 'fastapi[standard]'`, with distractors drawn from real evidence
tokens). Draft-first held: live sections byte-identical, exercise identity and the 10-slot
contract intact, Phase 1 regression 209/210.

**Three findings worth not re-deriving** (the honest part):
1. **Version fidelity is unchanged and that is CORRECT.** `0.115` appears in **0 of the pack's 51
   chunks** — it is pack metadata, absent from the evidence text. D1 forbids asserting a version
   the source does not state, so it rightly stayed silent. The probe could only pass if the model
   invented a number. **The probe was mis-specified, not the feature.**
2. **The `uv`/`pip` probe is noise-dominated.** Six runs of the one section whose evidence
   contains `uv add` (3 with the fidelity block, 3 without, same evidence) gave `uv add` = 0 in
   **all six**. The baseline's "1 vs 3" was a single-run artefact. Prompt-side prose fidelity had
   **no** measurable effect; the *deterministic* gate is what actually captured `uv add`.
3. **D4's first design was wrong and a real run caught it.** Template-matching recall shapes was
   evaded on the first attempt (the model rewrote "is used to" as "must be inherited to"), and the
   gate **starved the slot** — 3/3 rejected, no exercise. Fixed by an information-content rule
   (an anchor must be a token the lesson title/topic does *not* already supply), by making the
   gate a **preference across retries rather than a veto** (a base-valid item is kept so a slot
   can never come back empty), and by **naming the available anchors in the prompt**, computed
   with the same extraction the gate checks against.

**End-to-end verified through the UI's own path (2026-08-12).** Previously every research run had
been driven by a script that set `settings.RESEARCH_ENABLED = True` in-process, so the *product*
path had never been exercised. With research enabled on the running backend, `POST
/admin/content/{id}/generate` (exactly what the admin Regenerate button calls) → `202` →
`enqueue_lesson_generation` → `generate_lesson_workflow` produced, on **Creating Resources
(POST)**, run `dcc14106`: pack `4b8ee3be @ 0.115` resolved, **16 citations all `method=research`,
16 distinct evidence chunks**, provenance `mode=research`, UI badge `RESEARCH GROUNDED`. Draft-first
held — lesson stayed `published`, **live sections byte-identical**, open drafts 0 → 1. There is only
ONE generation path; no non-research path exists to wire wrongly.

**Grounding provenance is now visible** (`GET /admin/content/{id}/provenance` + a
`🧠 RESEARCH GROUNDED` badge and Grounding panel on the admin lesson page). It exists because
"Regenerate produced a new draft" is identical whether a pack grounded the run or not, so an admin
was inferring grounding from the prose. `mode` is read from the lesson's OWN citations, never from
the global flag — demonstrated by a lesson returning `mode=research` while `RESEARCH_ENABLED` was
`False`. 17 assertions against real rows.

### 6.6c Admin Research Control (Phase 3) — arc OPEN · Last reconciled 2026-08-12

**Closes the product gap §6.6b identified.** Spec:
[`openspec/changes/admin-research-control/`](../openspec/changes/admin-research-control/)
(proposal + design D1–D7 + 1 delta spec + 62 tasks, **58 done**).

- [x] **Three-tier control.** `RESEARCH_ENABLED` becomes an operator kill switch that can only
  force OFF; a DB-backed `platform_settings.research_enabled` is the admin product switch
  (**Admin → Settings**); per-pack `is_disabled` stays the Learning Path control.
- [x] **One resolver** (`services/research_control.py`) with reason codes, consulted once per
  run and unable to raise. **An AST guard test bans `settings.RESEARCH_ENABLED` everywhere
  else** — it had five readers, and the one behind the original broken kill switch lived in
  `datasource_service`, not in anything named "research".
- [x] **Per-lesson research action.** Two explicit generate actions; research requested without a
  usable pack is refused with a coded 409, never downgraded to a standard draft that looks
  grounded. No dead end when a path has no pack — the lesson links to that path's research setup.
- [x] **Bulk research generation** (`POST /admin/content/generate-batch`): one durable run per
  lesson, own evidence and citations each (measured 13 vs 18 chunks), **zero external provider
  calls**, skipped lessons reported.
- [x] **`RESEARCH_ENABLED` production default flipped to `true`** (owner instruction, 2026-08-12)
  in `core/config.py`, `docker-compose.yml` and `.env.example`, all three documented as
  break-glass. **Proved inert:** a container with no override reports `True` while a
  freshly-seeded setting resolves `active=False reason=platform_disabled`. Compose needed
  `${RESEARCH_ENABLED:-true}` — a `:-false` there would have overridden the app default and made
  the admin toggle permanently inert inside the container.
- [x] **`create_all` ↔ Alembic parity 28/28**, by diffing two real Postgres schemas (the model
  staged into a throwaway schema with a `users` stub so the FK's `ON DELETE` compares too).
  Types, nullability, PK, uniques, indexes, FKs and **DB-level defaults** all match — including
  `bool_value`'s `server_default`, the field a previous audit caught mismatched.
- [x] **Fresh prompt artefact for this change** (`/app/uploads/p3_baseline/`), byte-identical in
  **all four** control states: platform active, platform disabled, kill switch engaged, and the
  settings read failing (10/10). Capturing it exposed a real gap — `research_state` propagated
  anything escaping `platform_setting_value`, so "the resolver never raises" held by luck rather
  than construction; it now catches at the resolver boundary too.

**Verified — 152 behavioural assertions, zero failures:** resolver 20/20 · API flows over HTTP
29/29 · schema parity 28/28 · prompt artefact 10/10 · Phase 2 regression 65/65 · Phase 2
contracts 32/32. Phase 1 suites: g2 61 · g3 24 · g4 39 · g6 54/56. **Playwright admin UI 8/8** —
six in one run plus the two generation specs in dedicated runs, because a backgrounded full-suite
run spanned a machine suspension and both long specs failed on pure Playwright timeouts (11.5c's
on `page.goto`, i.e. it never started); both pass in normal conditions with fresh run ids.
pytest stays **CI-pending** (`.dockerignore` excludes `app/tests/`), so
`test_research_control_single_reader.py` has never run under pytest — its AST check was executed
directly and found zero offenders.

**Setup discoverability + IA fixed (2026-08-13).** A screenshot of *Python Basics* showing
`0 sources` / "Research grounding is not available yet" / a disabled bulk action was reported as a
broken feature. **It was not:** triggering the Build endpoint ran to `completed` — 24 discovered,
15 pre-gate rejected, 7 licence-rejected, **2 admitted → 6 chunks**, a `ready` PSF-2.0 pack — and
the path resolved `active`. Nobody had clicked Build. The real defect was that an un-configured
path was indistinguishable from a broken one, so:
- the slide-over is regrouped by **purpose** — *Grounding* (`1 · Official documentation research`,
  `2 · Your course materials`) vs *Authoring* (`3 · Plan the lessons with AI`, `4 · Add a lesson
  yourself`) — instead of four tools at one level under "Setup & sources";
- the overloaded names are gone: "Grounding data sources" → **Your course materials**, "Research &
  grounding" → **Official documentation research**, "Setup & sources" → **Grounding & authoring**;
- the lesson **list** now has a per-row **Research & Generate** (disabled state carries the reason
  as its tooltip), reusing the batch endpoint with one id so there is no second code path.
Verified in a real browser (`admin-research-setup-ia.spec.ts` **4/4**, earlier suite **6/6**):
clicking the row action gave `Getting Started with Python: standard → research, citations 0 → 6`.
**Note the pack is thin** — 6 chunks vs FastAPI's 51 — and that is what the run counters are for:
a thin corpus and an over-strict rejection rule are indistinguishable without them.

**Three Phase 1 assertions are now known-stale, by design:** `g6check`'s
`"settings.RESEARCH_ENABLED" in trig` and `"ValidationError" in trig` — the trigger now consults
the resolver (which the AST guard *requires*) and refuses with a coded `ResearchUnavailableError`
— plus `g5check` #4 from Phase 2. All three assert *how* something is done rather than *what* it
does; the behaviour is asserted more strongly elsewhere (409 + `RESEARCH_PLATFORM_DISABLED`,
distinguishable from `RESEARCH_KILL_SWITCH`).

**The UI suite earned its keep on the first run.** `GET /admin/frameworks/{id}/research` 500'd
(`NameError`) after a scripted edit landed on the wrong return statement; the frontend swallowed
it with `.catch(() => null)` and the research panel **silently disappeared**, indistinguishable
from "this path has no research". API-level checks missed it because they never called that
endpoint. Both the 500 and the swallow are fixed — a load failure now renders an explicit state,
because an absent panel is the same dead end this work exists to remove.

**⚠️ Known product gap, found by this exercise — `RESEARCH_ENABLED` conflates two concerns.**
*(Resolved by §6.6c above, apart from the production default flip.)*
It is simultaneously the platform emergency kill switch AND the only way to turn the feature on,
so enabling research today means editing `.env` and restarting — not an acceptable admin UX — and
with it false the admin UI also refuses to *build* a pack, which is a product action being blocked
by developer configuration. The intended layering (owner, 2026-08-12) is: **env = emergency kill
switch (can only ever force OFF)** → **DB-backed admin setting = the product on/off** → **per-pack
`is_disabled` = framework control (already built)** → generation decides automatically. Not yet
implemented; needs its own change (schema + admin surface + a single precedence resolver, since
`settings.RESEARCH_ENABLED` is read in several places today).

**Verification posture.** pytest files are **CI-pending** — `.dockerignore` excludes `app/tests/`
so pytest is absent from the runtime image; every assertion above was executed against the real
modules in a throwaway container. Not committed, same environment guard as Phase 1.

---

## 7. Future (Phase 2 / Phase 3 — not scheduled)

Not built yet; do **not** start these before beta. Full tables in [`project-status.md` §8](project-status.md).

- [x] **GenAI domain DESIGN (Python ▸ AI/ML) — complete.**
  [`curriculum/genai-domain-design.md`](curriculum/genai-domain-design.md) (GDDD **v1.0**,
  owner-declared design-complete + bug-fix-only 2026-08-05; votes in GDDD §14).
  **Execution sequenced AFTER Skill Tagging Expansion + prod backup window** (Q5). Arc order
  at kickoff: canonical-IA amendment → GDDD freeze stamp → F1 blueprint → generate → validate
  → review → publish → **F1 retrospective + 2–4 wk observation window** (hold main pushes
  during the window — CD redeploys on any commit) → F2 blueprint from F1 evidence.
- **Vision (not scheduled):** [`vision/praxis-knowledge-platform.md`](vision/praxis-knowledge-platform.md)
  (2026-08-05, per GDDD Q7) — knowledge-platform pillars, Vision Only / Not Approved for
  engineering; enters co-founder review + OpenSpec if ever pursued (2027–2028 horizon).

- [ ] **Coding Mentor: editor-aware Lucy, hint ladder, behaviour tests, voice (added 2026-12-17).**
  **On hold (owner, 2026-12-18): polish the existing product first; do not start these yet.**
  Ideas adopted from an external reference project (a LiveKit voice coding mentor); ideas only,
  no copied prompts or content. Design note: [`plans/coding-mentor-future-work.md`](plans/coding-mentor-future-work.md);
  backlog row: [`backlog.md` §13](backlog.md). Order:
  - [ ] **C3** Lucy behaviour suite (simulated learners, LLM judge, not a CI gate). Can start now.
  - [ ] **C1 + C2** Lucy sees the learner's challenge code (per-turn, fenced, caller-scoped,
    one LLM call) **with** a no-spoiler hint ladder. Highest value; one OpenSpec change.
  - [ ] **C6** per-challenge private mentor notes (server-side only; needs a schema change).
  - [ ] **C4** Lucy highlights a line or suggests one line in the editor.
  - [ ] **C5** voice mode for Mock Interview. **Blocked on an owner decision + ADR** (stack, cost, privacy).
  - Explicitly **not** adopted: a client-side test runner, and a proactive idle nudge (conflicts with the Lucy laws).

- **Phase 2:** `framework_review_runs`, `learning_objectives`, `lesson_versions` (editorial history/rollback), prompt registry, `notification_preferences`, better search ranking.
- **Phase 3 (SaaS):** `organizations`/`memberships`/`roles` (multi-tenancy), `plans`/`subscriptions`/`invoices` (billing), cohorts/assignments, recommendation + experimentation events, analytics warehouse export.
  - [~] **Subscription billing — BUILT BEHIND A FLAG, ships DISABLED. Go-live pieces completed 2026-07-25.**
    Trial-at-registration (app-side, no card) → Razorpay **Subscriptions** (monthly/yearly) →
    webhook-driven lifecycle → an entitlement gate making curriculum subscriber-only. Implemented via
    OpenSpec [`add-subscription-billing`](../../openspec/changes/add-subscription-billing/); backend +
    frontend + **24 passing subscription tests**. Built on the proven Razorpay checkout spike
    ([`plans/razorpay-standard-checkout-spike.md`](plans/razorpay-standard-checkout-spike.md)).
    **2026-07-25 — the remaining go-live work landed (still OFF):** learner **cancel** (at cycle end;
    access kept until period end), **transaction/revenue history** (`subscription_payments`, recorded from
    `subscription.charged`), an **admin Subscriptions console** (status counts, captured revenue, subscriber
    table + per-learner transactions), display-only price strings, and a **deliberate prod go-live switch**
    `SUBSCRIPTION_ALLOW_PRODUCTION` (default off) that lifts the "never charge in prod" guard separately
    from the `SUBSCRIPTION_ENFORCED` paywall. Runbook: [`ops/razorpay-subscriptions-go-live-runbook.md`](ops/razorpay-subscriptions-go-live-runbook.md).
    **`SUBSCRIPTION_ENFORCED` defaults off and the paid surface is forced off in production** (now unless
    `SUBSCRIPTION_ALLOW_PRODUCTION` is explicitly set), so this changes nothing until deliberately enabled.
    **Enablement still gated behind the beta gate + Gate 3 (observability + verified backups)** — do NOT
    turn on money-handling before failures are visible and the DB is backed up. Remaining before enable is
    now purely operational (owner + live KYC): create the two live Plans in the Razorpay dashboard, live
    keys + webhook, a test-mode subscribe→webhook→active e2e pass, and the pricing decision — all per the
    go-live runbook.

---

## 8. How this document is maintained

1. **On start/finish of a tracked item** → flip its checkbox (`[ ]`→`[~]`→`[x]`) and adjust status here, in the same session, before ending.
2. **Scope change** → edit the gate/section; don't let the plan drift from reality.
3. **Detail lives elsewhere** → this file tracks *state and sequence*; deep design/tasks go in `backlog.md`, `plans/`, or an OpenSpec change, and are linked, not duplicated.
4. **Update the "Last reconciled" date** whenever you touch this file.
5. When an item ships, keep it as `[x]` until it's clearly historical, then let it move to the "Done" summaries in `project-status.md` / `backlog.md`.
