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
