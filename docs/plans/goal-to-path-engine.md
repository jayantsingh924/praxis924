# Goal-to-Path Engine

**Status:** Frozen product thesis; P0 implementation candidate.
**Date:** 2026-08-18
**Position:** Mentor OS Phase B Goal Engine, building on the existing skill graph, learner skill state,
content library, diagnosis, planner, and Lucy delivery layer.

## Thesis

Praxis should not position this as "generate a course from a JD." The stronger product is:

> Praxis builds the shortest evidence-based path from a learner's current state to a concrete goal.

Product principle:

> Praxis does not generate a course. It computes a path from where you are to where you want to go.

And the sharper company framing:

> Courses are content. Paths are decisions. Praxis is the decision engine.

North-star relationship:

> Goal defines where the learner needs to go.
> Evidence defines where the learner is.
> Praxis computes what should happen next.

Product equation:

```
Goal + Learner Evidence + Content Graph -> Adaptive Path
```

Not:

```
Goal -> AI-generated Course
```

A job description, certification objective, or custom goal is a target specification. It is not the
curriculum and not the source of truth for learning material.

Goal-to-Path Engine is not a course generator:

```
Course Library
  -> provides learning content
Goal-to-Path Engine
  -> decides what is needed
Personalized Path
  -> produces evidence
Mentor OS
  -> diagnoses and adapts
Next Best Action
```

## Core Flow

```
Goal or JD
  -> requirement extraction
  -> skill normalization
  -> canonical skill graph mapping
  -> compare with learner_skill_state
  -> gap engine
  -> retrieve existing Praxis lessons, exercises, projects, and interviews
  -> compose a personalized path
  -> learner learns or validates
  -> new evidence updates mastery
  -> recalculate next best action
```

The output is not "42 generated lessons." It is a bounded path such as:

- 17 lessons to learn
- 4 practice sets to validate
- 2 projects to prove application
- 1 mock interview
- 8 lessons skipped or diagnostic-only because evidence already supports those skills

## Boundaries

- The JD is a requirement source, not a curriculum source.
- Praxis Content Library remains the learning material source of truth.
- Reuse first. Generate only when a genuine content gap exists.
- `skill_nodes` remains the shared competency graph.
- `learner_skill_state` remains the learner model; no parallel learner profile may be created.
- Mentor OS computes decisions; Lucy explains them.
- The LLM may assist extraction, mapping, and explanation. It must not decide the final path, assign
  mastery, or directly mutate the learner state.
- Final path decisions belong to deterministic Mentor OS / Goal Engine logic.
- Readiness percentages must not ship until the evidence model supports them honestly.

## V1 Success Criterion

A learner uploads or pastes a JD and Praxis does not return a generic 30/60/90-day course.

Instead, Praxis returns a concrete path:

> You need these 14 lessons, can skip these 6, should validate these 3 skills first, and after this
> project your remaining gaps for the target role will be visible.

As the learner progresses, the path changes because evidence changed. That evidence-adaptive loop is
the moat.

## P0 Demo Shape

Keep P0 brutally simple:

```
Deloitte JD
  -> requirements
  -> Skill Graph mapping
  -> Learner Evidence
  -> gap
  -> existing content
  -> deterministic path
  -> personalized /roadmap
```

The first demo moment should look like:

```
Deloitte Applied AI Engineer

12 required skills

Already strong      4
Needs validation    3
Needs learning      5

Estimated path
18 lessons + 3 validations + 1 project

Start here
1. RAG Evaluation
2. LangGraph State & Workflows
3. AWS Bedrock Fundamentals
4. Bedrock RAG
5. Bedrock Agents
6. System Design
7. Mock Interview
```

Critical line:

> We removed 21 lessons because your existing evidence shows you already know them.

The second demo moment:

```
Learner passes RAG Evaluation
  -> new evidence enters Mentor OS
  -> path recalculates
  -> RAG fundamentals collapse or skip
  -> next best action changes
```

This is the P0 acceptance test in spirit: the path must visibly change because evidence changed.

## P0 Status — PROVEN (2026-08-20)

All three proof criteria are demonstrated, in tests **and** live against the running stack.

**The live walkthrough** (real registration -> real goal API -> real attempt API -> ADR 0019's
single writer -> real goal-path API; no direct DB writes, no demo endpoint, no seed-only
behaviour):

```
BEFORE                              AFTER
actions        4                    actions        1
already_strong 0                    already_strong 1
needs_learning 2                    needs_learning 1
removed        0                    removed        3

http-api-design needs_learning      http-api-design already_strong
  mastery 0.00, attempts 0            mastery 1.00, attempts 8
```

Between the two states the learner did exactly one thing: answered 8 tagged
`http-api-design` exercises correctly through `POST /progress/exercises/{id}/attempt`.
`error-handling` stayed `needs_learning` — proving one skill does not collapse the path.

| Criterion | Where it is pinned |
| --- | --- |
| Relevance | `test_relevance_jd_maps_to_canonical_skills_with_real_content` |
| No duplicate lessons | `test_relevance_path_never_repeats_a_lesson` |
| Personalization | `test_personalization_demonstrated_skill_is_skipped_and_gaps_remain` |
| Adaptation | `test_adaptation_new_evidence_recomputes_the_path` |
| Thin evidence != skip | `test_adaptation_partial_evidence_asks_for_validation_not_relearning` |
| Review persists nothing | `test_analyze_reports_requirements_without_creating_a_target` |
| Review matches result | `test_analyze_and_build_agree_on_what_was_detected` |

**What had to happen first, and is worth knowing before anyone re-runs this:** the engine was
already written but produced empty paths, because the DB had 0 `skill_nodes`, 0
`content_item_skills` and 0 `learner_skill_state`. Running the two shipped, idempotent seeds
(`seed_rest_api_skills`, `seed_react_skills`) gave 11 canonical skills / 9 edges / 31 tagged
published lessons and the engine started returning real paths. `backfill_mastery_state`
correctly produced nothing: the platform has 4 attempts total, all on untagged exercises. The
blocker was never the engine — it was that its inputs did not exist.

**Shipped in this slice**
- `POST /goal-path/analyze` — reads a JD and reports detected requirements, **persisting
  nothing**, so a learner who backs out of the review step leaves no target behind. Split from
  `/jd` for that reason; the alternative (create-then-review) sets a goal the learner never
  confirmed.
- `/goal` — the learner surface. The **removed-lessons line leads the page**, not the lesson
  list: a lesson list alone is indistinguishable from any curriculum page and proves nothing.
  Content gaps and unmapped requirements are stated plainly ("Praxis has no skill for it yet")
  rather than filled with generic content.
- **`needs_assessment`** — no evidence is NOT weak evidence. `_gap_status` was the one place
  in the platform that collapsed `UNKNOWN` into "needs learning" (its own reason string said
  "No reliable evidence yet" while returning `needs_learning`), so a brand-new learner was
  told they needed N lessons on the strength of zero data. It now uses the same
  `attempts == 0` test as `diagnosis_service` and the shipped `assertion_service.WEAK` class
  instead of re-inventing thresholds. `needs_learning` became *more* meaningful, not less:
  previously it fired only on zero evidence, now only on evidence that is genuinely weak.
  The lessons are still scheduled for an unassessed skill — presented as a default plan, not
  a verdict. Pinned by `test_zero_attempts_never_reports_needs_learning` and its inverse.
- Deterministic lesson dedupe: ONE lesson = ONE path action. A lesson tagged to two required
  skills was emitted once per skill.
- Nav: **My Goal** above Your Journey (desktop); on mobile's 4-slot bar it takes Journey's slot.
  Named for how a learner thinks ("what am I working toward?"), not for the engine.

**Surface note:** this deliberately did NOT land on `/roadmap` — that path is a permanent
redirect to `/journey` (ADR 0031 Am.3 R1), and `/journey` is a 393-line track-first page.
Folding a goal-first decision surface into it means rewriting it. Which surface ultimately owns
the goal path is an open question below, not a blocker.

## Product Model — Goal Lifecycle (owner, 2026-08-20)

The framing this whole feature serves, stated once so later slices do not drift from it:

> **Praxis is not where you come to learn a topic. Praxis is where you come to achieve an
> outcome.** Content is the means, the journey is the route, evidence tells Praxis whether
> the route must change, and Mentor OS decides the next action.

```
LEARNER -> "why am I here?" -> GOAL (JD | role | certification | skill | course | custom)
        -> goal understanding -> required capabilities -> learner evidence
        -> gap / unknown -> ONE ACTIVE JOURNEY -> learn / practice / prove
        -> evidence changes -> journey recalculates -> GOAL ACHIEVED
```

**Rules that follow from it:**
- **A course is not a goal, and a goal is not restricted to one course.** "Master FastAPI" is
  a legitimate goal — and even then the learner gets a *personalised route through* that
  course (skip CRUD they can prove, start at Auth). A JD goal draws actions from many
  sources at once: FastAPI lesson + RAG lesson + system-design exercise + mock interview.
- **Track and timeline are not goals.** A track is context; a timeline is a *constraint*
  ("I have 4 weeks to reach this"), not a request to generate a 4-week course. Same goal +
  8 weeks = fundamentals -> practice -> project -> mock; + 2 weeks = validate what exists,
  close only critical gaps, interview simulation.
- **ONE learner -> ONE active goal -> ONE active journey.** The affordance is **Change Goal**
  ("your current journey will be paused"), never "New Goal" — concurrent journeys make
  Mentor OS incoherent. Archived goals can come later.
- **Surfaces answer different questions and must not both be roadmaps:** My Goal = *where am
  I going?* · Your Journey = *what do I do next?* · Learning = *teach me this* · Progress =
  *how am I doing?*
- Copy: "Generate" makes Praxis read as an AI course generator. The action is **Build my
  journey** / **Continue** — Praxis computes a route, it does not generate a course.

### Reconciliation with what already exists (read before building this)

1. **Onboarding ALREADY asks the outcome question.** `frontend/src/app/onboarding/page.tsx`
   step 1 is exactly "what do you want to achieve?", and `User.goal` already stores
   `interview_prep | skill_enhancement | job_switch | certification`. What is missing is that
   the answer never becomes a *target*: it tunes copy and the roadmap payload, and no JD,
   role, or certification specifics are ever captured. Onboarding becoming the Goal
   Definition layer is therefore mostly a matter of **carrying that answer into a
   `GoalTarget`**, not building a new question flow.
2. **`GoalTarget.source_type` was built for this.** It defaults to `"jd"` and is a plain
   string precisely so `role` / `certification` / `skill` / `course` can join it. The engine
   downstream of extraction does not care where the requirements came from.
3. **One-active-journey is currently true by accident, not by contract.** There is no
   `active` flag; `latest_for_user()` simply returns the most recent target. Make that rule
   explicit before a second goal can exist, or "one active journey" quietly becomes "whichever
   goal was saved last".
4. **Do NOT deepen `users.roadmap_data`.** That JSON envelope backs today's track-first
   `/roadmap` payload; this feature keeps its own service and persistence boundary (stated in
   Implementation Notes below, and still binding).

Sequencing note: none of this is scheduled here. It is the frame the next slices are measured
against — the shipped Goal-to-Path engine is this model's first working piece, and placing it
inside the journey lifecycle is a later, deliberate step.

## Shipped after P0 (2026-08-20/21)

Each of these was browser-verified on the running stack unless stated otherwise.

- **Goal creation flow** — `POST /goal-path/analyze` reads a JD and reports detected
  requirements **persisting nothing**, so backing out of the review step leaves no target
  behind. `/goal` renders paste -> analyze -> review -> build.
- **`needs_assessment`** — no evidence is not weak evidence (see P0 Status).
- **One active goal / one active journey** — `GoalTarget.status` + `goal_type`; changing goals
  ARCHIVES the previous one. Migration `c3d5f7a9b2e4`.
- **Onboarding reset** — `POST /users/me/onboarding/reset` clears the destination, never the
  evidence; Profile's "Redo onboarding" now calls it (it used to just navigate to
  `/onboarding` with the old answers pre-filled, which is why a redo appeared to do nothing).
- **LLM requirement extraction** — verified against a REAL provider once on a React JD that
  the deterministic matcher had scored **0 of 6**: the model returned UI Composition, UI State
  Management, Effect Synchronization, Async UI Integration, Form Input Handling (all mapped)
  plus Kubernetes Operators (correctly unmapped — Praxis does not model it). The final 16-step
  path was composed by the Goal Engine; the model chose no lesson.
- **Journey Authority** — see [`journey-authority-goal-first.md`](journey-authority-goal-first.md).
- **Content coverage + demand + admin pipeline** — see the backlog's content items.
- **Diagnostic** — see [ADR 0032](../decisions/0032-diagnostic-evidence-contract.md).

### Defects found by BROWSER verification that tests had missed

Both are worth remembering because both were invisible to a green API/unit suite:

1. **The diagnostic panel closed after every answer.** `/goal`'s refresh flipped the page to
   its spinner, which unmounted and remounted the panel — so the learner had to press Start
   again after each question, and the "what changed" explanation vanished. The data was
   correct throughout. Fixed with a silent refresh (`load(silent)`); the accompanying
   `onClick={load}` trap (a MouseEvent landing in the `silent` parameter) was caught by tsc.
2. **Reuse candidates matched substrings.** `"rag"` matches inside `"sto-rag-e"`, so RAG
   Evaluation was offered *Storage and persistence* / *Fragment basics*, and the walkthrough
   admin trusted the shortlist and tagged **SQLAlchemy Models** — which then became the lesson
   every learner needing that skill was sent to. Now whole-word matching, pinned by
   `test_candidate_matching_uses_whole_words_not_substrings`.

### Two legs the final E2E did NOT verify

Neither may be described as verified:

- **Onboarding -> outcome:** the wizard driver stalled in that run, and the learner reached a
  goal through `/goal` instead. The leg was verified separately earlier, but not in the
  end-to-end run.
- **draft -> generate -> publish:** the draft created by the admin flow was deliberately
  empty, so the lesson page offered no Publish (correct — an empty lesson must not publish).
  The supply loop was proved through the reuse-first route (tag an existing published lesson)
  instead: one tagged lesson appeared in three separate learners' journeys.

## Diagnostic Engine — BLOCKED BY DESIGN DECISION (do not implement)

**Status: blocked on a decision, not on engineering** (owner, 2026-08-20). The missing
capability is *evidence acquisition*: the Goal Engine can adapt a path once evidence exists,
but nothing yet answers **"what don't we know about this learner?"**. `needs_assessment`
(shipped 2026-08-20, see P0 Status) is the input this engine consumes.

**Reuse first — most of this already exists.** Do NOT design a new assessment stack:
`assertion_service` already classifies `UNKNOWN / weak / developing / strong` and caps
MCQ-only evidence below Mastery (INV-17); `diagnosis_service` already returns
`NEVER_ATTEMPTED` and, more usefully, the *deepest unmet prerequisite*; exercises already
carry `skill_id`; `certainty` / `distinct_items` already express "is this enough evidence
yet". The genuinely missing pieces are **item selection** (which 3–5 items probe a skill),
**a stopping rule**, and **how the result re-enters the path**.

### The blocking decision

Diagnostic assessment and normal practice are **semantically different evidence events**,
even though both use exercises.

- A diagnostic response answers: *"Does Praxis currently have evidence of this skill?"*
- A practice response answers: *"How is the learner performing on a skill they are
  learning or practising?"*

Therefore **diagnostic attempts must not silently enter the normal mastery stream with
identical semantics.** Concretely: a wrong answer during diagnosis means "we now know this
is a gap" — it must not read as "this learner got worse", which is exactly what the shared
`exercise_attempts` stream would imply today, since `progress_repository._update_mastery`
feeds every attempt to `apply_attempt_evidence` unconditionally.

Decide before implementing:

1. How diagnostic attempts are identified.
2. Whether diagnostic attempts contribute to mastery.
3. Whether incorrect diagnostic answers reduce existing mastery.
4. How diagnostic evidence affects certainty.
5. When diagnostic assessment stops for a skill.
6. How diagnostic results transition UNKNOWN → a known state.
7. How diagnostic evidence is represented in `learner_events` / the Observe log.
8. How the resulting evidence feeds Goal-to-Path recalculation.

**Constraint:** do NOT create a parallel mastery writer. ADR 0019's single-writer contract
(`mastery_repository.apply_attempt_evidence`) remains authoritative unless an ADR explicitly
changes it — and an AST/regex contract test fails the build if another module assigns
`.p_known`.

**Principle to hold:**

> Diagnostic establishes evidence; practice updates learning. Their event semantics must
> remain distinguishable even if they eventually converge into the same learner model.

### Why this is not a P0 failure

P0 proved *"given learner evidence, can Praxis adapt the path?"* — yes. This engine answers
the different question *"how does a brand-new learner acquire that first evidence?"*. Until
it exists, an unassessed learner still receives a path; it is presented as a default plan
rather than a verdict (see P0 Status), which is the honest interim behaviour.

## P0 Proof Criteria

P0 only needs to prove three things reliably:

1. Relevance: JD-required skills are genuinely identified.
2. Personalization: known skills are skipped or validated, while gaps are prioritized.
3. Adaptation: after new evidence, the path recomputes and visibly changes.

If these three work, Praxis's core thesis is demonstrable. UI polish, richer Lucy presence, proactive
mentoring, content-gap generation, multiple goals, deadlines, and readiness scoring are layer-on
features after P0.

## Data Model Direction

This should be additive and event/projection-friendly:

- `goal_targets`: one learner target, such as "Deloitte Applied AI Engineer", "AWS AI certification",
  or "backend job switch".
- `goal_requirement_skills`: normalized required skills mapped to `skill_nodes`, with priority,
  source evidence, and confidence.
- `goal_skill_gaps`: a rebuildable projection comparing required skills with `learner_skill_state`.
- `goal_path_items`: a derived or cached path view over existing content and actions. This should not
  become a second progress system.

Store raw JD text only with clear retention and deletion rules. The durable object should be the
normalized requirement graph plus source spans, not an opaque prompt transcript.

## Roadmap Role

Today's `/roadmap` is track-first: "show the selected track's published lessons."

The Goal-to-Path version should become goal-first: "for this learner's target, what should they do
now?"

That difference must be preserved in implementation. A personalized path is a decision surface over
goals, evidence, and content availability. It is not just a prettier curriculum list.

## MVP: JD to Personalized Path

The smallest useful version should avoid full JD upload complexity at first.

1. Let the learner provide a pasted JD before PDF/DOCX upload.
2. Extract structured requirements into normalized skill candidates.
3. Map requirements to the existing Praxis Skill Graph.
4. Compare mapped requirements with `learner_skill_state`.
5. Retrieve existing published lessons, exercises, projects, and interview actions.
6. Select, skip, and sequence relevant items into a personalized path.
7. Render the path on `/roadmap` or its successor journey surface.
8. Recalculate after completed lessons or assessments produce new evidence.

Map only to existing canonical skills in v1; unmapped skills are shown as "not covered yet" instead of
silently generating generic lessons.

This first slice can be valuable even if it only supports the already-tagged curriculum and a few
hand-authored GenAI/AWS/agentic AI canonical skills.

New content generation is optional and should be explicit. It is a fallback for genuine content gaps,
not the default path.

## Execution Order

### P0

1. Goal/JD data model.
2. JD requirement extraction.
3. Requirement to Skill Graph mapping.
4. Goal vs Learner Skill State gap calculation.
5. Existing-content selection.
6. Path sequencing.
7. `/roadmap` goal-first UI.

P0 must not give the LLM authority to decide the path. LLM output is input evidence for extraction and
mapping; deterministic Goal Engine logic owns the final sequence.

P0 should resist platform sprawl. The end-to-end demo matters more than supporting every role, every
file type, multiple concurrent goals, or sophisticated readiness scoring.

Reuse existing Mentor OS primitives first: Skill Graph, learner skill state, diagnosis, and planner.

### P1

**Next step is LLM requirement extraction, NOT file upload** (owner, 2026-08-20). Extraction is
today a deterministic match against canonical skill names plus a small static vocabulary — good
enough to prove the architecture, and it is why a JD saying "Experience with AWS Bedrock
Knowledge Bases" maps to nothing. The boundary does not move when the LLM arrives:

```
JD -> LLM extracts requirements -> Skill Graph mapping -> deterministic Goal Engine
```

The LLM may say "this role needs Bedrock Knowledge Bases". It may never say "therefore take
lessons 7, 12 and 18." PDF/DOCX upload is an input improvement and comes after.

8. Skip/validate logic.
9. Path recalculation after new evidence.
10. Lucy explanation and presence.
11. Genuine content-gap detection to generation.

### P2

12. Multiple goals.
13. Deadline and time-budget optimization.
14. Interview readiness scoring.
15. Goal completion evidence/report.

## Lucy Role

Lucy should not become an independent planner.

Mentor OS decides:

> RAG evaluation is currently the highest-value gap for this target.

Lucy explains:

> Your target role needs RAG evaluation, and your current evidence shows it is the biggest gap. We will
> close that first.

This keeps the existing constitution intact: Mentor OS is the brain, Lucy is the voice.

## Product Copy

Use this framing:

- "Your path to Deloitte Applied AI Engineer"
- "We removed lessons you already have evidence for."
- "These are the gaps most connected to your goal."
- "This path will change as you prove skills."
- "Reuse first. Generate only when Praxis finds a real content gap."

Avoid:

- "We generated a course from your JD."
- "You are 82% ready" until the scoring model is evidence-valid.
- "Nobody else does this." Safer claim: "Praxis combines target-role requirements, learner evidence,
  canonical skills, and existing content into an adaptive path."

## Implementation Notes

- The current `/roadmap` flow is track-based and stores `users.roadmap_data` as a JSON envelope. This
  feature should not deepen that blob. Use a new service and persistence boundary.
- The deterministic planner patterns in `planner_service.py` are the right model: sort, bound, explain,
  and keep learner agency.
- Requirement extraction is the only LLM-first step. Path composition should be deterministic over
  requirements, skill state, and content availability.
- Unknown or uncovered skills are product signals for content roadmap, not excuses for generic filler.

## Open Questions

- Should a target be learner-owned and editable from profile, or journey-owned and versioned as a
  planning artifact?
- How much JD text may be retained, and for how long?
- What is the first target domain: GenAI job interviews, backend roles, or certifications?
- Should "diagnostic first" be mandatory before any high-confidence skip?
- Does the learner see unmapped skills immediately, or only as "Praxis does not cover this yet" after
  admin review?
