# achievements Specification

## Purpose
TBD - created by archiving change document-social-achievements-activity. Update Purpose after archive.
## Requirements
### Requirement: Fixed achievement catalog
The system SHALL define a fixed, code-based catalog of 9 achievements (`first_lesson`,
`five_lessons`, `ten_lessons`, `halfway`, `champion`, `streak_3`, `streak_7`,
`sharp_shooter`, `first_follower`), each with a key, label, description, icon, and a
threshold evaluated against a learner's progress summary and/or follower count.

#### Scenario: Threshold evaluation determines currently-met achievements
- **GIVEN** a learner's current progress summary (lessons completed, completion percent,
  streak days, exercises attempted/accuracy) and follower count
- **WHEN** thresholds are evaluated against the catalog
- **THEN** the set of currently-met achievement keys is returned (e.g. `sharp_shooter`
  requires `accuracy_pct >= 80` AND `exercises_attempted >= 5`; `first_follower` requires at
  least 1 follower)

### Requirement: One-way achievement unlocking
The system SHALL persist unlocked achievements as `user_achievements` rows unique on
`(user_id, key)`, and SHALL only ever add new unlocks (never delete or revoke a previously
unlocked achievement even if the learner later falls below the threshold). `unlock_many`
SHALL re-query already-unlocked keys immediately before inserting to narrow (but not fully
eliminate) the window for a concurrent duplicate insert; the unique constraint is the final
guarantee against a duplicate row, and a genuine race SHALL surface as a database integrity
error on the losing request rather than being silently absorbed.

#### Scenario: Falling below a threshold does not revoke an unlock
- **GIVEN** a learner has already unlocked `streak_7` (7-day streak)
- **WHEN** their streak later resets to 0
- **THEN** the `streak_7` `user_achievements` row remains and is still reported as unlocked

#### Scenario: Concurrent unlock attempts for the same key rely on the unique constraint
- **GIVEN** two concurrent requests trigger a sync that both determine `first_lesson` is newly
  met for the same user, and both pass the pre-insert re-check before either commits
- **WHEN** both attempt to insert the unlock
- **THEN** only one `user_achievements` row exists for `(user_id, "first_lesson")`, and the
  losing request's commit raises an integrity error rather than a duplicate row being created

### Requirement: Synchronous re-sync on trigger events
The system SHALL re-evaluate and persist newly-met achievements for the acted-on user,
synchronously and in-request, whenever: a user is followed (for the followee), a lesson
completion is toggled to complete (for the learner), or an exercise attempt is recorded (for
the learner).

#### Scenario: Gaining a follower unlocks first_follower
- **GIVEN** a user with zero followers
- **WHEN** another user follows them
- **THEN** `sync_achievements` runs for the followee within that same request and, if this is
  their first follower, unlocks `first_follower`

#### Scenario: Completing a lesson triggers a sync for the learner
- **GIVEN** a learner marks a lesson complete via the progress endpoint
- **WHEN** the completion is persisted
- **THEN** `sync_achievements` runs for that learner in the same request, unlocking any newly
  met achievements (e.g. `first_lesson`, `halfway`, `champion`)

### Requirement: Achievement listing endpoints
The system SHALL expose `GET /api/v1/progress/achievements` (the caller's own catalog with
unlock state) and `GET /api/v1/social/{user_id}/achievements` (any active user's catalog with
unlock state), both of which SHALL first re-sync the target user's achievements before
returning the catalog, ensuring the response is always current.

#### Scenario: Listing achievements is always up to date
- **GIVEN** a learner who just became eligible for a new achievement via an action that has
  not yet triggered a sync elsewhere
- **WHEN** they `GET /api/v1/progress/achievements`
- **THEN** the endpoint syncs first (unlocking the newly-eligible achievement) and then
  returns the full catalog with `unlocked: true` for it

### Requirement: Achievement grid frontend surface
The frontend SHALL render a learner's or another user's achievement catalog as a grid
(`AchievementGrid`/`achievement-badge`) showing all 9 achievements, with locked achievements
shown dimmed with a lock icon, using an icon-key map that SHALL stay in sync with the
backend catalog's `icon` values.

#### Scenario: Locked achievements render distinctly from unlocked ones
- **GIVEN** a user with some but not all achievements unlocked
- **WHEN** their achievement grid is rendered (own profile or another user's public profile)
- **THEN** unlocked achievements render with their icon and label, and locked ones render
  dimmed with a lock icon

