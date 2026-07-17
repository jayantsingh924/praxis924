# Lesson Quality Review Specification (delta)

This change replaces the admin presentation of lesson quality — from an inline
"Lesson Quality panel" to a Lesson Health banner + on-demand findings drawer defined
in the `lesson-authoring-workspace` capability. To avoid two specs describing the
same admin surface, this delta narrows the `lesson-quality-review` requirement to the
*data contract* the admin surface consumes (which review data must be conveyed and
how it is derived), and delegates the *form and placement* of that surface to
`lesson-authoring-workspace`. The review computation, persistence, and API
requirements in this capability are unchanged.

## MODIFIED Requirements

### Requirement: Admin Lesson Quality panel

The system SHALL surface the latest `LessonReviewRun` to the admin in the
content-detail view. The *form and placement* of this surface (a Lesson Health
banner that opens an on-demand findings drawer, positioned high in the authoring
flow) are defined by the `lesson-authoring-workspace` capability. Regardless of
form, the admin quality surface SHALL convey: the latest run's per-dimension scores
and `overall_score`; a quality badge derived from `overall_score`
(9-10 Excellent, 8-9 Good, 7-8 Acceptable, 6-7 Needs Review, <6 Major Issues);
each finding, with low-`confidence` findings visually distinguishable (de-emphasized)
from higher-confidence ones; the run's suggestions; and access to the prior runs for
the same lesson. This surface SHALL remain advisory and SHALL NOT gate publishing.

#### Scenario: Quality badge reflects the latest score

- **GIVEN** a lesson's latest `LessonReviewRun` has `overall_score` of 8.4
- **WHEN** the admin opens that lesson's detail page
- **THEN** the admin quality surface shows the "Good" badge

#### Scenario: Low-confidence findings are visually de-emphasized

- **GIVEN** a review run with a finding whose `confidence` is 0.3
- **WHEN** the admin quality surface renders that finding
- **THEN** it is displayed with a de-emphasized (dimmed) style relative to
  higher-confidence findings

#### Scenario: Prior runs remain accessible

- **GIVEN** a lesson with more than one persisted `LessonReviewRun`
- **WHEN** the admin views the current review surface
- **THEN** the prior runs for that lesson are accessible from it
