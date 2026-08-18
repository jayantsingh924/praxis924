## ADDED Requirements

### Requirement: Dashboard is organized into five reasoning-ordered sections
`/admin/analytics` SHALL present Platform Overview, Learner Activity, Learning Outcomes, User
Growth, and Recent Activity as distinct, labelled sections in that order, using only data already
returned by the existing `/overview` and `/trends` endpoints.

#### Scenario: An admin can scan the page top-to-bottom and reach a drill-down
- **WHEN** an admin loads `/admin/analytics`
- **THEN** the page shows, in order, the headline KPIs, a learner-activity trend, learning-outcome
  trends, a growth trend, and a recent-activity section with links to detailed pages

### Requirement: No new metric, definition, or endpoint is introduced
This redesign SHALL NOT add any new backend endpoint, query, or metric definition. Every value
rendered SHALL be traceable to the existing `/overview` or `/trends` response, or to an existing
list endpoint (`recent-completions`, `recent-attempts`) called with a smaller `limit`.

#### Scenario: A "learners needing attention" tile is not present
- **WHEN** an admin views the Recent Activity section
- **THEN** it shows recent completions, recent attempts, latest signups, and most-completed
  lessons — no at-risk/inactive-learner tile, since no such metric exists yet

### Requirement: One range selector governs every trend chart
The 7d/30d/90d range control SHALL apply to all trend charts (Learner Activity, Learning
Outcomes, User Growth) from a single control and a single `/trends` fetch — not one control and
fetch per section.

#### Scenario: Changing the range updates every trend chart together
- **WHEN** an admin changes the range selector from 30d to 7d
- **THEN** the active-learners, completions, attempts, and signups charts all re-render for the
  7-day window from one request

### Requirement: Existing content stats remain visible, demoted not deleted
The Technologies/Lessons/Published KPIs SHALL remain visible on the dashboard, in a smaller,
secondary strip — not removed.

#### Scenario: Content counts are still reachable
- **WHEN** an admin looks at the dashboard below Learning Outcomes
- **THEN** technologies, lessons, and published counts are still shown, just visually secondary to
  the four headline questions
