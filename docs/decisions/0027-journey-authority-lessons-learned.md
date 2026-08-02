# ADR 0027 — Journey Authority: Lessons Learned

**Status:** Accepted (owner, 2026-08-02) · **Supersedes nothing** · **Scope:** engineering method

This ADR does not describe a component. It records the six principles the Journey
Authority arc established, and the specific failure each one was paid for. They are
written as rules because every one of them was learned by getting it wrong first.

> **A principle is accepted only after it survives runtime evidence, not because it
> sounds architecturally elegant.** (Owner, 2026-08-02 — the essence of the arc.)

That is the meta-rule the other six answer to. Several good-sounding ideas were proposed
during this work and dropped: "practise always" after a perfect quiz, logging the
skip-ahead, narrowing API types to unions, a menu of available actions from the Authority.
Each was elegant. None survived contact with a real learner state, a frozen contract, or a
browser. What was kept passed three tests: it survived the walkthrough, it passed runtime
acceptance, and it made the code **smaller** — every fix in this arc deleted more than it
added, which is the signal that a design is converging rather than accreting.

The contract itself lives in
[`../plans/journey-authority-contract.md`](../plans/journey-authority-contract.md); the
audit that started it in
[`../plans/journey-consistency-audit-2026-08-01.md`](../plans/journey-consistency-audit-2026-08-01.md).

---

## 1. One authority. Never duplicate a decision.

**The rule:** a question the product answers once must be answered in one place. A second
implementation of the same decision is not redundancy, it is a future contradiction with
a delay fuse.

**What it cost to learn:** the walkthrough found eight learner-journey issues. Four of
them were one defect — six screens each inventing "what next", because
`learner_state.resume` answered *which lesson* and `lesson_state_service` answered *which
rung*, and nothing composed them. The dashboard telling a learner to "Continue Reading"
after they had finished reading was not a bug in the dashboard. Resume was not **wrong**;
it was **mute** — `continue_lesson` was the finest word it had.

**Corollary that carried the arc:** *migration, not integration*. Old deciders are
deleted, not left behind a flag. A fallback re-asserts itself the first moment the new
path is a tick late, and then nobody notices for six months.

## 2. Runtime acceptance beats fixture confidence.

**The rule:** a test whose fixtures you authored can only confirm your assumptions. It
cannot discover the contract. Something must exercise the real producer.

**What it cost to learn:** 20 green unit tests hid a bug that disabled the entire global
path. `ancestry()` nests the lesson id at `current_lesson.lesson.id`; the extractor
guessed a flat key and returned `None` for every real payload — so the composer never
received a ladder and always fell through to Resume. **The fixtures used the invented
shape too**, so code and test agreed with each other and both were wrong. The browser run
caught it on its first honest pass.

## 3. Probe before hypothesising.

**The rule:** when the system is running, ask it. Reasoning about React, caches or
timing is a hypothesis generator, not an answer.

**What it cost to learn:** repeatedly. A "stuck" Docker build was sequential and slow —
visible in one `docker images` call. A mobile-only failure was a login wait measuring
page *load* instead of *navigation*. A stray primary control was found by dumping the
element rather than by reasoning about which component might render it. Every one of
these was cheaper to measure than to think about.

**The instrument that generalised:** the freshness timeline. A stale-state failure that
reports only "expected X, got Y" cannot distinguish four different causes needing four
different fixes — so the checks record *did a request fire at all*, *what did the server
answer*, *what did the screen show*. `did-it-fire` is the decisive beat: it separates
"nobody asked" from "the answer was wrong".

## 4. Evidence before claims — including about your own tests.

**The rule:** a passing assertion is not evidence that the thing under test ran. Any
check that manipulates the environment — intercepting, stubbing, degrading — must also
assert that its manipulation took effect.

**What it cost to learn:** Slice 2's fail-safe scenario was a **false pass** at the
moment of its freeze. Two defects hid each other: a route glob that matched nothing (the
app calls its API same-origin, so the interception never fired and the act was never
degraded), and `toHaveCount(0)` succeeding because the count is zero *before the state
arrives* — reading "not yet" as "nothing is primary". Neither was visible in the result.
Both surfaced only when the question changed from *"is the count zero?"* to *"did the
interception fire at all?"*

**Related discipline, same family:** a regression test must be watched to FAIL against
the bug it pins. The first pin written for this arc passed with the bug reintroduced,
because its assertion accepted the fallback answer — the same mistake as the bug itself,
one level up.

## 5. Legacy bridges ship with their removal condition.

**The rule:** a compatibility path is written down as temporary *in the code*, with the
condition that ends it. Otherwise the person who removes it cannot tell whether they are
tidying a refactor or changing a policy.

**What it cost to learn:** nothing yet — this one was bought cheaply, from the owner,
before it cost anything. A learner who completed lessons under the old rules stays
`caught_up`; the practice rung did not exist when they finished, so surfacing it now
would retroactively reinterpret a non-event. The bridge falls back to `last_opened` and
never `last_completed` — continuing the lesson you were reading is help, dragging you
back to one you finished months ago is nagging — and the code names the condition under
which it is deleted.

## 6. Freeze records are corrected, never rewritten.

**The rule:** history is amended with evidence. A tag that quietly changes meaning is
worse than one carrying a known correction, because the tag still looks trustworthy.

**What it cost to learn:** `journey-authority-slice2` was created when one of its six
scenarios was not actually testing anything. The owner's ruling: leave the tag, correct
the register. The tag still points at a real moment; that moment now has an accurate
description attached.

---

## What this means for future work

Journey Authority is **closed**. Future product work — Onboarding, Dashboard IA, Lucy,
Roadmap — **consumes** it and does not modify it. It reopens only for a production
regression, or for a product policy that deliberately changes learner guidance.

The concrete inheritance:

- Ask the Authority what the next act is. Never derive it.
- A surface decides HOW to render the act. No surface decides the act.
- `isPrimary()` is the whole hierarchy rule; a control either matches the act or is quiet.
- Adding an act, a reason code or a certainty value is a contract amendment.

## The honest limit of this ADR

These are six principles from one arc, not a methodology. They were expensive because the
codebase was already good — the failures found here were subtle, and a weaker codebase
would have produced louder, easier bugs. Applying them mechanically to trivial work would
cost more than it returns.
