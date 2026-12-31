# Phase Freeze Register

**Purpose (owner, 2026-07-31):** one line per completed phase, so months later nobody
has to reconstruct whether a phase is settled and what may legitimately reopen it.
A FROZEN phase is not reopened for polish, wording, animation, or UX taste — only for a
correctness or architecture bug. New ideas about a frozen phase become **next-phase
work**, not amendments.

| Phase | Status | Frozen | Reopen ONLY if | Never reopen for |
|---|---|---|---|---|
| **Mentor OS v1** (skill graph, mastery, learner state) | 🧊 FROZEN | 2026-07-25 | a demonstrated architectural limitation | new features, tuning |
| **Observation + Recommendation Engine** (ADR 0024) | 🧊 FROZEN | 2026-07-30 | correctness of a rule / evidence chain | new observation kinds (→ contract extension) |
| **Lucy voice + stance laws** (Voice Guide §7) | 🧊 FROZEN | 2026-07-30 | a law contradicts the constitution | copy preferences, tone tweaks |
| **Mentor Notes card** (Slice 2 + synthesis) | 🧊 FROZEN | 2026-07-30 (9.3/10) | it states something untrue | polish, rewording |
| **Completion State Machine** (Step 1) | 🧊 **FROZEN** | **2026-07-31** | **correctness or architecture bug** | **UX polish, wording, animation, features** |
| **Attempt Persistence + Quiz Memory** (Step 2A+2B) | 🧊 **FROZEN** | **2026-07-31** (owner-approved) | correctness bug (wrong answer restored, stale not detected, orphan crash) | overlay / visual work — that is 2C |
| **Checkpoint Overlay** (Step 2C) | 🧊 **FROZEN** | **2026-07-31** (owner, 9.4/10) | a correctness issue | **wording, visuals, animation, interaction polish** |
| **Finish & Review** (Step 2D) | 🧊 **FROZEN** | **2026-08-01** (owner, closed) | a correctness issue **or** a real emotional gap found in live review | wording, visuals, animation, "while we're here" additions |
| **Dashboard IA** (Step 5) | 🧊 **FROZEN** | **2026-08-03** | correctness / Authority-consumer regression (incl. F4 no-heartbeat resume) | visual polish, Lucy presence, R7 onboarding→Roadmap exit |

## Notes per phase

- **Completion State Machine** — canonical ladder `unread → reading → quiz_done →
  reviewed → practiced → mastered`, derived never stored, consumed by all six surfaces.
  Contract: [`completion-state-machine-contract.md`](completion-state-machine-contract.md)
  (RATIFIED + Amendments 1–2). Walkthrough:
  [`product-walkthrough-2026-07-31-step1.md`](product-walkthrough-2026-07-31-step1.md)
  (scenarios A–E; 2 defects found and fixed before freeze). Known items deliberately
  left OUT of this phase and owned by later steps: the finish moment after a quiz
  (Step 3), the `interrupted` presentation (Step 3), dashboard IA (Step 5), and the
  browse/path page still reading the legacy aggregate for its checkmark.
- **Attempt Persistence + Quiz Memory (2A+2B)** — `GET /progress/lessons/{id}/attempts`
  (latest attempt per exercise, attempt count, orphan-tolerant, revision-aware `stale`)
  + `ExerciseItem` hydration ("You got this 2 days ago", "Answer again", stored option
  order on restore). Owner-approved 2026-07-31. **Load-bearing details that must not be
  "simplified" later:** "Answer again" is what keeps a NEW attempt reachable — remove it
  and the state machine's `practiced` rung becomes unreachable on any revisit; and a
  `stale` attempt must never be restored (the question changed under it).
- **Checkpoint Overlay (2C)** — **replaced by the owner 2026-12-30: the questions are now in the page.** Was: inline trigger → focus layer over the lesson → answer →
  back to the same paragraph. Design + the six owner rulings:
  [`checkpoint-overlay-design.md`](checkpoint-overlay-design.md) §1a. Recording:
  [`../demos/phase-2c-2026-07-31/`](../demos/phase-2c-2026-07-31/).
  **Known and deliberately NOT fixed at freeze (owner-ruled non-blockers):** the layer
  fades in but has no fade-out (it unmounts on close), and "Keep reading" could read
  warmer ("I'll come back to this"). Both are polish; they wait for a future pass that
  has its own reason to touch this file — reopening 2C for them is forbidden.
- **Finish & Review (2D)** — result → review walk (the walk IS the review act) → a breath
  that asks for nothing → exactly one next step. Design + rulings:
  [`finish-and-review-design.md`](finish-and-review-design.md) (§1a, §1b). Canonical
  recording: [`../demos/phase-2d-2026-08-01/`](../demos/phase-2d-2026-08-01/) — the
  reference for future regressions. It closed the emotional audit's headline gap; the
  three beats it must keep delivering are *I finished something → I learned something →
  I know what to do next*.
  **Parked, deliberately not built (owner):** the **10/10 path** — a learner who gets
  everything right sees the result and the breath but no teaching beat, because nothing
  slipped. Observe it in live review first; if it genuinely reads thin, solve it in the
  smallest possible way **without reopening 2D**.
- **`sync_legacy_completed` is a migration bridge, not debt** — it materializes the
  legacy `completed` column FROM the canonical derivation for aggregate consumers
  (summary, resume, achievements, emails). Learner-facing surfaces must never read it.
  It is removed when each aggregate is individually migrated — that removal is
  ordinary future work, not a Step-1 reopen.

## 🧊 Journey Authority — Slice 2 FROZEN 2026-08-02 (owner)

Verified at build `3c8daa0` (later commits are comments and tests only; no runtime change).

**Frozen on the acceptance criteria, NOT on a test count.** 847 green backend tests were
never the argument:

- Desktop acceptance **6/6**, mobile acceptance **6/6** — every rung of one full loop.
- The target behaviour is proved at RUNTIME, not asserted in a docstring: at each rung
  exactly one control carried `[data-journey-primary]`, and it was the act the Authority
  named. Scenario 1 also pins the negative — Next Lesson present and NOT primary while
  reading, which is the finding that started the whole arc.
- Every bug acceptance surfaced was fixed and re-run green, in-slice.
- No architectural compromise was added to get there. Each fix made the code smaller: a
  wrong lookup deleted, two models merged, a contradictory field removed. The only thing
  added is one legacy bridge, and it shipped with its removal condition already written.

**What is frozen:** the closed act vocabulary (D3), reason codes (A1), `certainty` (A2),
the pure composer (D1), one implementation with two call shapes (D2), D4's single
render rule, and the six migrated surfaces. Changing any of these is an amendment, not
a patch.

**Known and unrelated — recorded, not ignored.** 7 backend tests fail
(`test_lesson_review.py`, `test_review_admin.py`) with `ReviewUnavailableError: AI review
call failed (provider down/quota exhausted)`. Owner's wording, deliberately narrower than
Claude's first draft:

> **There is no evidence that these 7 failures were introduced by Journey Authority** —
> which is NOT the same claim as "they definitely pre-existed."

The evidence for that narrower claim: zero file overlap between the eight backend files
this arc touched and the code those tests exercise; the failure names an LLM call, which
nothing here touches; and the count fluctuates across runs (8 → 18 → 7), which a
deterministic code defect does not do. What was NOT done: a clean-baseline run at
`a496a04` in this same environment, which needs a separate venv. That gap is stated
rather than papered over.

Tracked as high-priority tech debt in [`../backlog.md`](../backlog.md): **CI acceptance
must not depend on external LLM quota.**

## 🧊 Journey Authority — Slice 3 FROZEN 2026-08-02 · EPIC CLOSED

12/12 across desktop and mobile, verified at build `e811fef`: an act on the lesson page
reaches the dashboard, a reload returns the same act, browser-back does not resurrect a
pre-act snapshot, a returned-to second tab shows the new act, quiz progress reaches the
roadmap, and the fail-safe holds.

**No product fix was required for freshness.** D6 had already removed most of the audit's
Cause B by construction — act endpoints return the fresh state, so the surface that acts
is correct immediately and the others re-fetch on mount. The audit's ⚠️ *unverified*
router-cache question is answered: nothing stale was observed on any of the five paths.

### ⚠️ Correction to the Slice 2 freeze record

**Scenario 6 was a FALSE PASS when Slice 2 was frozen.** Two defects hid each other:

1. The route glob `**/progress/lessons/*/**` matched nothing — the app calls its API
   same-origin on `:3000` (Next rewrites to the backend) — so the check ran against a
   fully intact act and degraded nothing.
2. It passed anyway, because `toHaveCount(0)` succeeds the instant the count is zero,
   which it is before the state has arrived. The assertion read *"not yet"* as
   *"nothing is primary"*.

Neither was visible in the result. Both were found by changing the question from *"is the
count zero?"* to *"did the interception fire at all?"* — the check now asserts
`seen > 0` and `stripped > 0`, so a silent no-op fails instead of reporting green.

The tag `journey-authority-slice2` therefore points at a moment when five of six scenarios
were genuinely verified and one was not. The sixth is now genuinely verified (both
projects). **The record is corrected here rather than by moving the tag**, because a tag
that quietly changes meaning is worse than one with a known correction attached.

### Epic closed (owner, 2026-08-02)

Journey Authority (Slices 1–3) is **closed**. It reopens for exactly two reasons: a
production regression, or a product policy that deliberately changes learner guidance.
Future UX work — Onboarding, Dashboard IA, Lucy, Roadmap — **consumes** it and does not
modify it. Adding an act, a reason code or a certainty value is a contract amendment, not
a patch.

Principles this arc established are in
[ADR 0027](../decisions/0027-journey-authority-lessons-learned.md), written as rules
because each was learned by getting it wrong first.

**Standing lesson:** a passing assertion is not evidence that the thing under test ran.
Any check that manipulates the environment — intercepting, stubbing, degrading — must
also assert that its manipulation took effect.

## Journey Authority 2.0.1 — Contract Correction (owner ruling, 2026-08-02)

**The epic reopened once, deliberately, and this records why.**

The freeze rested on an assumption nobody had written down as an assumption, because it read
like a definition: **activity alone fully determines the learner's position.** It is false
for every learner on their first day. A learner who had answered all four onboarding
questions and chosen Python had no activity, so Resume reported no position, the Authority
correctly derived `start_track` from the inputs it was given, and the dashboard invited them
to choose the track they had just chosen. Every layer behaved as specified; the specification
was incomplete.

**Why the freeze did not catch it.** All six browser scenarios seeded their learners by
*performing activity*. A learner with intent and no activity was never constructed, so the
assumption was never exercised — and the unit fixtures shared the shape of the acceptance
runs. It took the ONBOARDING arc handing a real newly-onboarded learner to the Authority to
surface it: the seam neither subsystem's own suite could see.

**Scope, exactly as ruled.** Resume's INPUT completeness only. Not the vocabulary, not the
acts, not the dashboard, not onboarding. No act, reason code or certainty value was added, so
this is **not a contract amendment** — an unread lesson already yields `read_lesson`.

```
activity  →  else chosen track  →  else no track
```

Activity always wins; the bootstrap is unreachable once the learner has opened anything. That
limit carries more tests than the correction does, on purpose: a bootstrap able to outrank
activity would be worse than the bug it fixed, because it would pull learners backwards out
of lessons they were part-way through.

Reasoning and the rejected alternatives:
[ADR 0027 §7](../decisions/0027-journey-authority-lessons-learned.md).

**Reopen conditions are now three, not two** — production regression, deliberate policy
change, or runtime evidence invalidating an accepted architectural assumption. The third
requires showing the assumption, the evidence that disproves it, and why the existing
vocabulary cannot express the truth. It is not a loophole for feature requests.

## Journey Authority 2.0.2 — Contract Correction (owner ruling, 2026-08-04)

**The epic reopened a second time, under condition 3, and this records why.**

2.0.1 corrected "activity alone fully determines the learner's position" and, in doing so,
wrote down its own sibling assumption without noticing it was one: **activity is always
activity on the learner's current track.** A deliberate track switch — redo onboarding, or a
profile track edit — falsifies it. The disproving evidence was one production learner
(owner-reproduced, 2026-08-04) holding a Python profile, a Python roadmap, and a JavaScript
Continue card at the same time: intent artifacts (facts, `roadmap_data`) are mutated by the
switch, but Resume derived position from activity artifacts with no track filter, and 2.0.1's
strict "activity always wins" let old-track history outrank the learner's own deliberate
choice on exactly one surface. Every layer behaved as specified; the specification was
incomplete, again, in the same place.

**Why 2.0.1's pins did not catch it.** They *did* encode it — `test_journey_authority_2_0_1`'s
"activity always outranks the chosen track" opened a lesson in a *different* technology and
asserted the cross-track activity won. The disproved assumption was not untested; it was
pinned as correct. That test is amended (supersession recorded in its docstring), and the
surviving limit — IN-track activity always beats the bootstrap — keeps its own pin.

**Scope, exactly as ruled** (commit `4c56590`; pins in `test_journey_authority_2_0_2.py`).
Resume INPUT scoping only — no act, reason code or certainty value added:

```
in-track activity  →  else chosen track  →  else no track
```

- When `learning_track` resolves to a live Technology, only in-track activity and in-track
  due reviews can produce a position. The journey act never points a Python learner at a
  JavaScript review; the full cross-track review queue stays on `/progress` untouched.
- Old-track history is **evidence, never invalidated** — no rows are deleted on a switch, and
  the old position re-activates verbatim the moment the learner switches back.
- Lucy's no-explicit-scope lesson inference follows the same filter, so "your current lesson"
  means one thing across chat and dashboard.
- An unresolvable track slug disables scoping rather than blanking the position — a broken
  track is the TrackReselectModal's problem, not Resume's.

## 🔒 Learner State / Journey Authority — FROZEN 2026-08-05

**Scope:** `journey_authority.py`, `learner_state.py`, `track_scope.py`, Resume, review
scoping, Lucy grounding inference. **Record:**
[`journey-authority-final-acceptance.md`](journey-authority-final-acceptance.md) — 22 PASS,
2 N/A, every row evidenced by production runs and/or pinned regression tests.

All owner freeze conditions met (2026-08-05): production verified · regression suites
green · next-day gate PASS · manual Lucy check closed · acceptance report committed ·
backfill applied with the full runbook (backup → dry-run → execute → 0-proof).

**Change rule (owner, four conditions — nothing else):** production evidence contradicts
the contract · security · a data migration requires it · an intentional product redesign.
Every change carries an RCA and a pinned regression test on the exact repro path.
**No code change in this area without production evidence.** New issues are normal
regressions against the centralized rules — never a design reopen, never a widget patch.

## 🧊 Dashboard IA — FROZEN 2026-08-03

**Tag:** `dashboard-ia` · **ADR:**
[0029](../decisions/0029-dashboard-ia-freeze-lessons-learned.md)

**Contract:** [`dashboard-ia-contract.md`](dashboard-ia-contract.md) (ACCEPTED → implemented →
acceptance). **Freeze commit:** `8c19307` (+ tag tip `37d203d` for e2e header). L2 matrix
20/20 desktop+mobile gated on `EXPECTED_GIT_COMMIT` matching `/health` (ran against
content-equivalent tree labeled `6ed6611` before the freeze commit landed — same product
code; re-gate after next `GIT_COMMIT=… docker compose up -d --build` when Docker apk is
healthy).

**Centre line:** Dashboard is a Journey Authority **consumer**, never a competitor. It does
not derive, store, or repair journey state.

**Acceptance at freeze** (`e2e/dashboard-ia-runtime.spec.ts`, both projects, 20/20):

| Scenario | Act / pin |
|---|---|
| Fresh | `read_lesson` / `start_track` · one primary · Lucy invents 0 |
| Mid-lesson | `finish_reading` (API open, no heartbeat required) |
| Quiz | `take_quiz` |
| Review | `review_answers` |
| Practice | global `continue_practice` (D1) |
| All caught up | CTA **"Continue your learning"** → `/roadmap` · not `/learn` |
| Explore-first | track chosen → one Authority primary · no library directive |
| **No heartbeat (F4)** | mid-ladder still `continue_practice` after reopen |
| Refresh | same primary act |
| Second tab | same primary act |

Backend pin: `test_api_ladder_without_heartbeat_keeps_continue_practice`.

**What is frozen:** Resume-composer F4 fix (prefer mid-ladder debt over legacy completion),
LucyHost voice-only (no destination CTAs), Learning Map / Learning Library off Dashboard,
`DASHBOARD_PRIMARY: Record<JourneyAct, …>` + sole `data-journey-primary`, `all_caught_up`
→ Roadmap wording.

**Deferred (not reopeners):** R7 onboarding → Roadmap-first exit · Dashboard visual polish ·
Lucy UI polish · Mentor conversation · Roadmap UX.

**Does not reopen** `journey_authority.py`.

## Onboarding v1 — FROZEN (2026-08-02)

**Tag:** `onboarding-v1` · **ADR:**
[0028](../decisions/0028-onboarding-freeze-lessons-learned.md)

Onboarding collects the four durable facts a plan cannot be built without (`goal`,
`learning_track`, `experience_level`, `weekly_commitment`) and confirms the plan exists. The
state is DERIVED (`not_started → in_progress → awaiting_roadmap → ready`) — no stored step
number, and `onboarding_completed` cannot buy a celebration.

**Acceptance at freeze** (build `5f2c243`, both projects):

| Suite | Desktop | Mobile |
|---|---|---|
| `learner-story` (incl. the track matrix) | 3/3 | 3/3 |
| `journey-authority` | 2/2 | 2/2 |
| `journey-freshness` | 4/4 | 4/4 |
| `onboarding-regression` | 4/4 | 4/4 |

Backend: 868 passed. The 9 failures are the LLM-dependency class (backlog 0b) — seven in
`lesson_review`/`review_admin`, one asserting on generated chat *content*, one that passes on
rerun. None is caused by this arc; the three `learner_state` failures present before it are
gone.

**The discovery suite was archived, not deleted.** `e2e/onboarding-discovery.spec.ts`
asserted what the product did on 2026-08-02 — several checks described defects on purpose so
Phase 2 could start from confirmed facts. F1/F2 and F5/F6 began FAILING the moment Phase 3
landed, which was written down in advance as the signal the fixes were real. It now lives in
`e2e/archive/` with its outcome recorded, superseded by `e2e/onboarding-regression.spec.ts`,
which re-states each finding as its inverse and names the finding it descends from. F7 was
NOT inverted — it was a finding, not a defect (owner rulings R1/Q2).

**Standing lesson from this arc:** a verified subsystem is verified against the inputs
someone thought to construct. When two subsystems meet for the first time, the interesting
bug is rarely in either one — it is in an assumption each made about the other that neither
wrote down.

## Process this register belongs to (owner, standing)

```
Code → Self review → Student walkthrough → Fix → FREEZE → Next phase
```

The walkthrough is a **product** review (happy path, interrupted, partial, refresh,
cross-session, vocabulary consistency), not an engineering one. Anything confusing,
inconsistent, emotionally flat, or continuity-breaking is fixed in the CURRENT phase
before the freeze.
