## ADDED Requirements

### Requirement: The dashboard leads with today's plan

When an onboarded learner with a non-empty daily plan opens the dashboard, the system
SHALL present Lucy's plan as the page's leading surface: a deterministic time-of-day
greeting, every plan item with its skill, its planner-emitted reason, its estimated
minutes, and a direct action link — challenge-first when the item's kind prescribes
practice, lesson-first otherwise. The plan SHALL be the planner's output verbatim; no
surface-side selection, reordering, or invention.

#### Scenario: The dashboard answers "what do I do today" by itself

- **GIVEN** a learner with a daily plan of one or more items
- **WHEN** the dashboard renders
- **THEN** the greeting, each item's skill and reason, the estimated minutes, and a
  working action link per item are all visible without opening any other page

#### Scenario: An empty plan stays honest

- **GIVEN** a learner whose plan is empty (warming up)
- **WHEN** the dashboard renders
- **THEN** Lucy presents the warming-up starting frame and no fabricated plan items

### Requirement: Progress is narrated from measured evidence

The system SHALL derive a weekly narrative from the last-7-day attempt record joined with
current skill state: up to two skills where the learner recorded sustained correct
evidence, and at most one touched skill still below the assertion floor. The narrative
SHALL claim only measured activity and current standing — never a trend or delta the
engine did not measure — and SHALL be empty when the window has no attempts.

#### Scenario: A working week produces named facts

- **GIVEN** a learner with correct attempts on a skill this week whose state is developing
  or strong
- **WHEN** the narrative renders
- **THEN** that skill is named as having gained real evidence this week

#### Scenario: A silent week produces silence

- **GIVEN** a learner with no attempts in the window
- **WHEN** the dashboard renders
- **THEN** no narrative claims appear and no guilt language is shown

### Requirement: Technology readiness follows the ratified formula

The system SHALL expose at most one readiness figure, scoped to the learner's track
technology, computed by the ratified D-4 formula: the mean over measured skills of rung
weight (mastery 1.0, firm 0.75, soft 0.4, silent 0.0) × retrievability, with provisional
skills capped at firm weight. The stored value SHALL change only when a constituent
skill's rung or provisional flag changes, and the surface SHALL always state the number
of measured skills it is based on. With fewer than three measured skills in scope, no
readiness SHALL be shown. No overall (cross-technology) readiness SHALL exist.

#### Scenario: Readiness is stable between rung transitions

- **GIVEN** a learner whose measured skills' rungs are unchanged since the last read
- **WHEN** readiness is requested again later
- **THEN** the same stored value is returned even though retrievability has drifted

#### Scenario: Thin evidence yields honest absence

- **GIVEN** a learner with fewer than three measured skills in their track technology
- **WHEN** the dashboard renders
- **THEN** no readiness figure appears

### Requirement: The weekly digest is deterministic aggregation

The system SHALL provide a last-7-day digest of pure counts (attempts, correct,
challenges passed, skills practiced, active days) computed without any LLM call, rendered
as an ambient dashboard card and absent entirely when the window has zero attempts. No
push or email delivery SHALL be attached.

#### Scenario: A week of work is counted, not judged

- **GIVEN** a learner with attempts this week
- **WHEN** the digest renders
- **THEN** it shows the counts for the window and no evaluative language beyond them
