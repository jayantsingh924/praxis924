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
> **Maintenance contract (enforced by [`CLAUDE.md`](../CLAUDE.md)):** whenever you **start** or
> **finish** a tracked item, update its checkbox + status **here** before ending the session. If a
> gate's scope changes, edit the gate. This file is only useful if it is trusted — keep it current.

**Last reconciled:** 2026-08-13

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
- **Follow-ups (sequence agreed with the owner):** **F3** legacy `/pool/*` Markdown routes vs the
  canonical JSON pool (they report a silent `0`) → **F2** decide whether research provenance is
  content or runtime metadata (it does not survive the pool today; touching the serializer re-keys
  every lesson hash) → **F4** production authoring governance. Separately, **research-grounded
  fill-gaps** is a *generation-path* gap, not governance
  (`openspec/changes/research-grounding-in-fill-gaps` has a proposal only). Full evidence:
  [`architecture/content-lifecycle-audit.md`](architecture/content-lifecycle-audit.md).
- **Unrelated hygiene surfaced by the reveal:** 200 `draft`/`pending` duplicate lessons in
  `javascript/core` were created in 20-lesson bursts on 2026-08-13 06:51→08:35 UTC (duplicate slugs
  `-4`, `-10`) — repeated syllabus generation on one path. Needs its own cleanup; F1 only made it
  visible.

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
- **Root cause:** `frontend/src/components/lucy-shell.tsx` set the `--lucy-lane` CSS variable (an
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
- [~] **Production observability / alerting** — request IDs + structured logs + a Seq sink shipped 2026-07-29 and are dev-verified, but **Seq is not enabled in production** (needs a retention policy first — the DB shares the root volume) and there is still **no metrics or alerting**, so a failure is stored, not surfaced. Remaining: enable in prod, error tracking, metrics, alerts. *(project-status §5 Critical; [`ops/seq-structured-logging.md`](ops/seq-structured-logging.md); CloudWatch groundwork in [`ops/cloudwatch-monitoring.md`](ops/cloudwatch-monitoring.md))*
- [ ] **Verified backup + restore drill** — backup scripts exist but **nothing runs them**, and there is **no separate data volume** (DB is on the single root volume; losing the instance = losing the DB). Schedule backups and *prove* a restore. *(CLAUDE.md "Don't nuke prod"; [`ops/ec2-server-inventory.md`](ops/ec2-server-inventory.md) §10)*
- [ ] **Secret hygiene** — untracked `backend/private_key.pem` / `public_key.pem` present. Confirm purpose, remove/ignore/rotate. *(project-status §5 Critical)*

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
| 5.2 | API & backend logic | ✅🟡 | Layered + conventions solid; hardening (§4) is the gap, not structure |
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
✅ FastAPI, thin routers → `services/` → `repositories/`, custom exceptions, `require_admin`,
DBOS durable generation, provider failover, `/health` + `/health/ready`.
- [ ] Retire the legacy technology-scoped framework-create route (no frontend callers) — next backend window
- [ ] API versioning/deprecation policy beyond the `/api/v1` prefix
- Remaining gaps are hardening, tracked in §4 — not architectural.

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
- [ ] **🔴 4 backend tests fail on `HEAD` — the suite is red before any new work
  (classified 2026-08-13, deliberately NOT fixed in the F1 pass).** `uv run python -m pytest` =
  1088 passed / 5 failed. Verified by comparing what each test inspects at `HEAD` vs the working
  tree, so the attribution is evidence, not assumption:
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
  Consequence: **CI is red on `main` for reasons unrelated to any in-flight change**, so it cannot
  gate anything until these are repaired. Owner ruling 2026-08-13: record now, fix in their own pass.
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
  `lib/lucy-voice.ts` governed by the five stance laws (Voice Guide §7, Amendment 1). Owner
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
    **Last reconciled:** 2026-08-04.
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
directions. Pass 2 compliant: `lib/lucy-motion.ts` (frozen) contains only the allowed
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
- [x] **Greeting is a moment, not furniture** — per-LOCAL-day latch (`lib/lucy-greeting-latch.ts`)
      with one event-driven reappearance when `lead === "celebration"` (backend raises it only on
      a milestone continuity note). Auto-dismiss at 6s. Fails OPEN when localStorage is
      unavailable. *(Risk: Medium — see the untested-logic note below)*
- [x] **Expression resolved, never chosen** — `mentorStateForLead()` added to
      `lib/lucy-presence-map.ts` so the delivery vocabulary (`lead`) and the mentor-state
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
**permanently**, not deferred (ToS; CC BY-SA share-alike is incompatible with a proprietary
product).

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

1. **On start/finish of a tracked item** → flip its checkbox (`[ ]`→`[~]`→`[x]`) and adjust status here, in the same session, before ending. (This is a [`CLAUDE.md`](../CLAUDE.md) rule.)
2. **Scope change** → edit the gate/section; don't let the plan drift from reality.
3. **Detail lives elsewhere** → this file tracks *state and sequence*; deep design/tasks go in `backlog.md`, `plans/`, or an OpenSpec change, and are linked, not duplicated.
4. **Update the "Last reconciled" date** whenever you touch this file.
5. When an item ships, keep it as `[x]` until it's clearly historical, then let it move to the "Done" summaries in `project-status.md` / `backlog.md`.
