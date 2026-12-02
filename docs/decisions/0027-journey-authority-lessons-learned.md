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

## 7. Assumption invalidated after freeze

**Journey Authority 2.0.1 — Contract Correction (owner ruling, 2026-08-02).**

The freeze rested on an assumption nobody wrote down as an assumption, because it read
like a definition:

> **Activity alone fully determines the learner's position.**

It is false, and the case that disproves it is not an edge case — it is *every learner on
their first day*. Someone who had answered all four onboarding questions and chosen Python
had no activity, so Resume reported no position, and the Authority correctly derived
`start_track` from the inputs it was given. The dashboard then invited them to choose the
track they had just chosen. Every layer behaved exactly as specified. The specification was
incomplete.

**Why it survived the whole arc.** The Authority was verified hard, including six browser
scenarios — but every scenario was seeded by *performing activity*. A learner with intent
and no activity was never constructed, so the assumption was never exercised. The unit
fixtures had the same shape as the acceptance runs, which is the failure mode §4 of this ADR
already names: fixtures and code agreeing with each other rather than with reality. Finding
it needed the ONBOARDING arc to hand a real newly-onboarded learner to the Authority — the
seam neither subsystem's own suite could see.

**What was corrected, and what deliberately was not.** The Authority's vocabulary was
already sufficient: an unread lesson yields `read_lesson`, which is exactly right here. No
act was added, no reason code, no certainty value — so this is not an amendment to the
frozen contract. What was incomplete was Resume's **input**. Position is not made of
activity alone; durable stated intent is part of it.

```
activity  →  else chosen track  →  else no track
```

Activity always wins. The bootstrap is unreachable the moment the learner has opened
anything, so a stated preference can never override real evidence — a bootstrap able to
outrank activity would be a worse bug than the one it fixed, because it would silently pull
learners backwards out of lessons they were part-way through. That limit has more tests than
the correction does, on purpose.

**Three rejected fixes, and why.** Onboarding writing a synthetic "opened" event — fabricates
history the learner never made. The dashboard special-casing "has track but no position" — a
consumer deriving a journey decision, which is the one thing this arc exists to forbid. A new
`bootstrap_track` act — new vocabulary to describe a state the existing vocabulary already
described correctly.

**What it found on the way in.** Two latent defects the correction turned from harmless into
harmful, both fixed here:

- `record_open` writes a `LessonProgress` row, but the activity detector counted only
  heartbeats and *completions* — so a learner who opened a lesson and left before the first
  timer-driven heartbeat looked inactive. Blank was a survivable answer for them; being
  confidently sent to a different lesson was not.
- `_resume_core` re-queried "the most recently opened lesson" independently of the detector.
  The instant one of the two learned about a new signal, they disagreed, and the caller
  crashed on a row it assumed must exist. Two definitions of one fact, ~15 lines apart.

**Separately ruled the same day:** `users.experience_level` was `NOT NULL` with a
registration default of `fresher`, which made *the learner told us* and *we guessed* the same
value. A brand-new account therefore derived as `in_progress` with an answer nobody had given.
The column is now nullable and registration supplies nothing — the fact is required in
onboarding, but the requirement is enforced by asking, never by defaulting. Existing rows are
untouched: after the fact there is no way to tell a real `fresher` from a manufactured one,
and deleting real answers to remove fake ones is the mirror-image mistake.

**The transferable lesson.** A verified subsystem is verified against the inputs someone
thought to construct. When two subsystems meet for the first time, the interesting bug is
rarely in either one — it is in an assumption each made about the other that neither wrote
down. This one was found by an integration test the owner asked for specifically because
"both suites pass" is not evidence that the product works.

**The meta-rule this confirms:** a principle is accepted after it survives runtime evidence,
not because it sounds architecturally elegant. "Position is derived from activity" sounded
clean for an entire freeze, and was wrong for every learner's first session.

---

## What this means for future work

Journey Authority is **closed**. Future product work — Onboarding, Dashboard IA, Lucy,
Roadmap — **consumes** it and does not modify it. It reopens only for a production
regression, for a product policy that deliberately changes learner guidance, or — as in §7 —
when runtime evidence invalidates an accepted architectural assumption. That third case is
not a loophole for feature requests: it requires showing the assumption, the evidence that
disproves it, and why the existing vocabulary cannot express the truth.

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
