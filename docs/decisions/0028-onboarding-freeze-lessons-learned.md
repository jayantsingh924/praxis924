# ADR 0028 — Onboarding: freeze and lessons learned

**Status:** Accepted · **Date:** 2026-08-02 · **Supersedes nothing** · **Tag:** `onboarding-v1`

Companion to [ADR 0027](0027-journey-authority-lessons-learned.md). That one closed the
subsystem that answers *what should this learner do next*; this one closes the subsystem
that produces the learner it answers about.

The rule this arc was run under, set by the owner before it began: **treat Onboarding as a
brand-new discovery — inherit no assumptions from Journey Authority except its public
contract.** Everything below was derived from runtime evidence, not from the previous arc's
shape.

---

## 1. What onboarding is, in one line

Onboarding **collects the four durable facts a plan cannot be built without, and confirms
the plan exists.** It is not a wizard, not a profile editor, and not a gate.

The four facts: `goal`, `learning_track`, `experience_level`, `weekly_commitment`.

## 2. The state is derived, never stored

`not_started → in_progress → awaiting_roadmap → ready`, computed from the facts themselves
(`services/onboarding_state.py`). There is no stored step number and no trusted "I'm done"
flag, because both are a second source of truth about the same question — the exact defect
the Journey Authority arc spent itself removing.

Two consequences worth stating plainly:

- **`onboarding_completed` cannot buy a celebration.** It is client-settable, so it is
  recorded but never consulted for `ready`.
- **`ready` means the roadmap EXISTS**, checked by parsing it. A 200 from `generate()` is a
  different claim, and the previous code celebrated on it.

## 3. One answer is one write

The write IS the act. A learner who answers the first question and closes the tab has told
the product something, and the product keeps it. Batching the answers into a terminal PATCH
meant a decision the learner had actually made was discarded — that is not a form being
abandoned, it is a decision being thrown away.

Per-answer writes have N error surfaces where the terminal PATCH had one, so a failed write
is shown on the question that failed and the answer stays selected for retry. Swallowing any
of them would recreate the original defect with extra steps.

## 4. Bugs this work found in itself

Listed because each one survived a careful reading and was caught only by running the thing.

| # | Bug | Why it survived |
|---|-----|-----------------|
| 1 | **`_has()` claimed to reject registration defaults; the code did no such thing.** The comment described the intended behaviour, the body just checked `is not None`. | A comment and its code disagreeing reads as correct to anyone who trusts either one. Fixed at the source instead: the column stopped defaulting. |
| 2 | **Resume applied on every state change, not on arrival.** Keyed on the derived state, which changes as the learner answers — so answering question one jumped past its own Continue, and pressing Back to revise an answer threw the learner forward again. | The effect's own comment said "only on the first profile load". Only the dependency array disagreed. Caught when an acceptance run stalled clicking a button the page had already moved past. |
| 3 | **The first fix latched too late.** It returned early for `not_started` *before* marking arrival, so a brand-new learner's arrival never counted and the next state change — caused by them answering — became their "arrival". | An off-by-one in *when* a fact is learned, not in what it is. Only a full first-run walkthrough exercises it. |
| 4 | **The completion assertion tested a sampled state, not the rule.** It read the server once and then checked the screen; the roadmap could finish in between, failing the product for being correct slightly later than it looked. | A flaky test that fails in the honest direction still looks like a product bug. Now it asserts the rule itself: *the celebration may appear ONLY IF the server says `ready`*. |
| 5 | **Three harness defects that all surfaced as one useless 30s navigation timeout** — filling before hydration, retrying only the click while the password had been cleared, and treating a held value as proof of interactivity when the submit handler was not yet attached. | Each produced an identical symptom pointing nowhere near its cause. Established by probing the running browser (network + hydration), not by reading the login page. |

## 5. Assumptions intentionally rejected

Each of these is a thing the product could plausibly have done, and deliberately does not.

- ❌ **`onboarding_completed` is not trusted as truth.** It records a claim; `ready` is
  derived from the artifact.
- ❌ **`target_timeline_weeks` is not treated as commitment.** It was never asked, silently
  defaulted to 4, and drove a visible target date nobody chose. Weekly commitment replaced it
  as a question; the legacy column is kept (live rows) but never consulted.
- ❌ **Roadmap success is not inferred from HTTP 200.** Generation can return cleanly and
  leave the column empty, `null`, or unparseable — each of those reaching `ready` would fire
  the celebration over nothing.
- ❌ **"Explore first" is not persisted as a refusal.** A learner who has not answered is not
  declining; they are not answering *yet*. A non-event never becomes durable.
- ❌ **The UI never derives onboarding state.** It renders what the server says. A second
  derivation of "how far along are they" is the duplicate-authority defect by another name.
- ❌ **Onboarding does not gate the product.** Leaving is a real exit, and nothing bounces a
  half-onboarded learner back.
- ❌ **A required fact is not enforced by defaulting it.** The requirement is enforced by
  asking. `experience_level` was `NOT NULL` defaulting to `fresher`, which made *the learner
  told us* and *we guessed* the same value; it is now nullable, and neither registration nor
  the onboarding screen substitutes a value on submit.

## 6. The rule that changed, and how

The 2026-07-30 pass froze **"three questions, not six."** Weekly commitment made it four.

That is a **rule refinement, not a broken freeze**, and the distinction is the lesson: three
was the *implementation* of an objective, and the objective was *no onboarding fatigue*.
Fatigue is now answered by things three-questions could not do — every answer persists the
moment it is given, and a returning learner resumes at the question they had not reached.

**Freeze the philosophy, not the number.**

## 7. Known limitations

- **Roadmap generation depends on LLM quota** (backlog 0b). When it fails the product says
  so instead of celebrating, which is correct but is still a degraded first session.
- **`target_timeline_weeks` still exists** as a column with live rows. Dropping it is a
  separate migration once nothing reads it — removing the *question* and removing the
  *column* are different acts.
- **Existing learners keep whatever `experience_level` they have**, including values that are
  really the old default. After the fact there is no way to tell a real `fresher` from a
  manufactured one, and deleting real answers to remove fake ones is the mirror-image mistake.
- **The four facts are a contract.** Adding or removing one changes when onboarding is
  finished for every learner, so `REQUIRED_FACTS` is pinned by a test.

## 8. Non-goals

- Not a profile editor — the profile owns editing; onboarding owns first collection.
- Not a personalisation engine — it collects inputs, it does not decide what to teach.
- Not a gate on the rest of the product.
- Not a place where Lucy learns about the learner: Lucy may **recommend** a profile change
  and may never **mutate** one.

## 9. What the next arc inherits

- Read `onboarding_state` from the server; never recompute it.
- Every valid Journey Authority act has exactly one primary rendering (dashboard invariant).
- A new required fact is a contract amendment: migration, `REQUIRED_FACTS`, screen, and the
  profile surface all move together.
- Onboarding's output is Journey Authority's input. That seam has an integration test
  (`e2e/learner-story.spec.ts`) precisely because both subsystems passing their own suites is
  not evidence that the product works — which is exactly how the 2.0.1 assumption survived a
  full freeze (ADR 0027 §7).
