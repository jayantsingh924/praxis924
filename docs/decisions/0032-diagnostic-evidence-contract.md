# ADR 0032 — Diagnostic Evidence Contract

**Status:** Accepted (contract only — the full Diagnostic Engine is NOT built)
**Date:** 2026-08-21
**Context:** [`plans/goal-to-path-engine.md`](../plans/goal-to-path-engine.md) §Diagnostic Engine,
[ADR 0019](0019-mentor-os-learner-skill-state.md) (single writer), Spec 3 (Assertion Policy)

## The problem

A brand-new learner has zero evidence. Praxis must not read that as *"they need to learn all
of this"* — it is not a fact about the learner, it is the absence of one. `needs_assessment`
(shipped 2026-08-20) says so honestly, but nothing yet **acquires** the missing evidence.

Diagnostic is that acquisition step. It is not a new learner model.

## Two event types, one learner model

```
DIAGNOSTIC   "What does Praxis currently have evidence for?"   -> establishes initial evidence
PRACTICE     "What did the learner learn and demonstrate?"      -> updates learning evidence
```

Both are answers to skill-tagged exercises. They are **semantically different events** and
must remain distinguishable — but they feed the SAME `learner_skill_state` through the SAME
single writer (`mastery_repository.apply_attempt_evidence`, ADR 0019 INV-A). A parallel
mastery store would split the learner model in two, and every surface would then have to ask
which half to trust.

## Decisions

### D1 — Diagnostic runs ONLY on skills with no evidence

A skill is diagnosable when the Assertion Policy classifies it `UNKNOWN` (`attempts == 0` or
`certainty < CERTAINTY_UNKNOWN`). Skills with real evidence are never diagnosed.

This single rule dissolves the hardest question — *"does a wrong diagnostic answer destroy
existing mastery?"* — **by construction**: there is no existing mastery to destroy. A wrong
answer on an unknown skill establishes "this is a gap", which is exactly what it means, and
the BKT update from a zero prior behaves correctly for that.

If diagnostic were ever allowed on an evidenced skill, this decision must be reopened FIRST:
"I have never studied this" and "I studied this and got it wrong" would collapse into one
signal, and the learner would be punished for admitting the former.

### D2 — Diagnostic attempts are marked, not hidden

A diagnostic answer is a real `ExerciseAttempt` (the stream stays immutable and replayable —
INV-B) carrying `source = "diagnostic"`. Marking is what keeps the two event types
distinguishable in the Observe log and in any later analysis, without duplicating the stream.

`source` defaults to `"practice"`, so every existing writer and every stored row keeps its
current meaning.

### D3 — Diagnostic never fabricates learning

A diagnostic answer must NOT produce:

- lesson completion or `LessonProgress` movement,
- time-spent / study-time records,
- streak or XP credit,
- mastery changes on any skill other than the one being diagnosed.

The learner did not study; they were asked. Recording otherwise would inflate every progress
surface with work that never happened, and would corrupt the very evidence the feature exists
to establish.

### D4 — Selection reuses the content graph

Diagnostic items are existing exercises tagged to the skill (`Exercise.skill_id`), drawn from
published lessons, capped at a few per skill. No new authoring, no item bank, no CAT/IRT.

A skill with no tagged exercises is **not diagnosable** — it stays `needs_assessment` and is
reported as such. That is honest, and it is also the same content-supply signal the demand
queue already surfaces.

### D5 — A skill's check ends when its answers settle the plan (amended 2026-12-30)

Two right answers prove a skill and its lessons leave the plan. Two wrong answers, or one
"I don't know", make it a gap. One of each is decided by a third question. So a skill takes one to
three questions (`diagnostic_service.questions_left`), and the learner is told that range.

**Why it changed.** The first rule (below) stopped when the skill left `UNKNOWN`. One answer is
enough for that (certainty 0.29 against a 0.2 floor), but the Goal Engine needs at least two right
answers to call a skill `already_strong`. So every skill was asked one question and **no check could
ever remove a lesson**, which is the only reason the check exists.

Three rules came with it:

- **D1 still holds.** A skill stays open for checking only while the check's own answers are its
  sole evidence. Any practice closes it.
- **The Goal Engine judges what was shown, without decay.** A new skill's half-life is one day, so
  a skill proven in the morning was "to learn" again the next day. Fading is a reason to review, and
  spaced review handles it. It is not a reason to teach the lessons again.
- **The learner sees the work.** Each answer shows the right answer. `GET /diagnostic/results` lists
  every answer, the verdict per skill, and the lessons that left or stayed on the plan. It takes its
  verdict from the goal path, so the two cannot disagree.

*Original rule:*

Stop when the skill leaves `UNKNOWN` — i.e. the existing `classify_state` returns anything
else — or when the item budget is exhausted. `MIN_ATTEMPTS_ANY = 3` / `MIN_DISTINCT_ANY = 2`
already encode "enough evidence to speak"; re-inventing a threshold here would give Praxis two
definitions of sufficiency that drift apart.

"Ask 10 questions" is explicitly rejected: it is a number, not a criterion.

### D6 — Diagnostic evidence is learner memory, not goal state

It survives onboarding reset and goal changes, exactly like practice evidence (a reset clears
the DESTINATION, never the learner). A new goal therefore reuses everything the learner has
already demonstrated — which is what makes the second journey shorter than the first.

## What this does not decide

- The diagnostic **session** object (ordering, resume, abandonment) — smallest possible version
  comes after this contract is green.
- Readiness scoring, adaptive item selection, difficulty calibration.

## Consequences

- `progress_repository.record_attempt` gains a `source` parameter; its default keeps every
  existing caller's behaviour unchanged.
- The planner and Goal Engine need no changes: they read `learner_skill_state`, which now
  simply becomes non-empty sooner.
- `needs_assessment` remains meaningful — it is the state diagnostic *consumes*, and a skill
  with no diagnosable items stays in it rather than being silently promoted.
