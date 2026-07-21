## ADDED Requirements

### Requirement: Reset is an offline script, never an HTTP endpoint

The content reset SHALL be invocable only as an offline script (`python -m app.scripts.reset_content`) run by an operator with shell access to the environment. It SHALL NOT be exposed through any API route, admin UI control, or scheduled job.

#### Scenario: No network-reachable path to reset

- **WHEN** the codebase is searched for callers of the reset routine
- **THEN** the only caller is the script entry point
- **AND** no router, background task, or scheduler invokes it

### Requirement: Dry-run is the default and reports learner impact first

Running the script without an explicit destructive flag SHALL report what would be deleted and exit without modifying any data. The report SHALL lead with **learner-owned data** — progress, attempts, review schedules, time-spent, notes, likes, bookmarks, discussion comments, challenge attempts — before listing curriculum counts, because what is destroyed that belongs to a person matters more than the volume of generated content.

The dry-run and the destructive run SHALL execute identical counting and ordering logic, differing only in whether the transaction commits.

#### Scenario: Default invocation changes nothing

- **WHEN** an operator runs the script with no arguments
- **THEN** a report is printed and the process exits without deleting anything
- **AND** every row count in the database is unchanged afterwards

#### Scenario: Report leads with learner impact

- **WHEN** the dry-run report is produced
- **THEN** learner-owned data counts appear before curriculum counts
- **AND** each affected account is counted, so the operator can see how many people are affected rather than only how many rows

#### Scenario: Dry-run predicts the real run

- **GIVEN** a dry-run reported N rows for a table
- **WHEN** the destructive run executes immediately afterwards against unchanged data
- **THEN** it deletes exactly N rows for that table

### Requirement: Destruction requires two independent confirmations

Deleting SHALL require both an explicit destructive flag and a typed confirmation token (`RESET_PRODUCTION_CONTENT`). Neither alone SHALL be sufficient. The script SHALL NOT use an interactive yes/no prompt, which cannot be reviewed in a runbook and trains operators to confirm reflexively.

#### Scenario: Flag without token is refused

- **WHEN** the script is run with the destructive flag but no confirmation token
- **THEN** it refuses, explains what is missing, and deletes nothing

#### Scenario: Token without flag is refused

- **WHEN** the confirmation token is supplied but the destructive flag is absent
- **THEN** the script performs a dry-run and deletes nothing

#### Scenario: Mistyped token is refused

- **WHEN** the confirmation token does not match exactly
- **THEN** the script refuses and deletes nothing

### Requirement: A verified recent backup is a precondition

The script SHALL refuse to run destructively unless a database backup exists within a configured freshness window. The operator SHALL additionally attest that the backup has been restore-tested, and that attestation SHALL be recorded in the run log.

A backup that has never been restored is a hypothesis, not a rollback. The script cannot verify a restore itself, so it records who claimed it rather than silently assuming it.

#### Scenario: Missing or stale backup blocks the run

- **GIVEN** no backup exists within the freshness window
- **WHEN** a destructive run is attempted
- **THEN** the script aborts and deletes nothing

#### Scenario: Restore attestation is recorded

- **WHEN** a destructive run proceeds
- **THEN** the log records the backup identifier, the operator, the timestamp, and the restore-test attestation

### Requirement: Reset aborts when seeding would silently undo it

The script SHALL detect `SEED_POOL_DIR` pointing at an existing directory and abort before deleting anything. That setting causes a content pool to be imported on every application startup, so a reset performed while it is active is reverted by the next restart — and would be misread as the reset having failed.

#### Scenario: Active pool seeding blocks the run

- **GIVEN** `SEED_POOL_DIR` is set to an existing directory
- **WHEN** a destructive run is attempted
- **THEN** the script aborts, names the setting, and deletes nothing

### Requirement: The whole reset is one transaction in dependency order

Deletion SHALL run inside a single transaction and SHALL delete leaf-to-root explicitly rather than relying solely on database cascade, so reported counts are the counts actually deleted. Any failure SHALL roll back completely.

#### Scenario: Failure leaves the curriculum intact

- **GIVEN** a failure occurs partway through deletion
- **WHEN** the transaction is rolled back
- **THEN** the database is byte-for-byte as it was before the run

### Requirement: Preserved tables are explicit and enforced

The reset SHALL NOT delete from `users`, `user_sessions`, or `taxonomy_entries`.

`taxonomy_entries` is preserved despite living in `models/content.py`: it is a curated classification lookup reseeded from `seed_data/taxonomy.json` on every startup and deliberately decoupled from the Technology/Framework catalog.

#### Scenario: Accounts survive intact

- **GIVEN** a reset completes
- **WHEN** a pre-existing learner authenticates
- **THEN** login succeeds and their email, name, role, phone, avatar, experience level, target role, and onboarding state are unchanged

#### Scenario: Taxonomy survives

- **WHEN** a reset completes
- **THEN** `taxonomy_entries` row count is unchanged

### Requirement: User-side state derived from content is reconciled, not orphaned

Two records hang off `users` with no foreign key to content and therefore survive the cascade in a state that contradicts reality. The reset SHALL reconcile both:

- `users.roadmap_data` SHALL be cleared, so a roadmap is regenerated against the new curriculum instead of rendering references to deleted lessons.
- Activity-derived achievements SHALL be removed and achievement sync re-run, so badges reflect post-reset truth.

A reset that reports success while leaving a learner holding a badge for work the system no longer records, and a roadmap of dead links, is worse than an obvious failure — it reads as a bug rather than a decision.

#### Scenario: Roadmap does not point at deleted lessons

- **GIVEN** a learner had a generated roadmap referencing lesson ids
- **WHEN** the reset completes and the learner opens their roadmap
- **THEN** no reference to a deleted lesson is rendered

#### Scenario: Badges match remaining evidence

- **GIVEN** a learner held `sharp_shooter`, earned from attempts that the reset destroyed
- **WHEN** achievement sync runs after the reset
- **THEN** the learner no longer holds a badge unsupported by any remaining record

### Requirement: Every registered user is emailed before the reset

All registered users SHALL be notified by email before the reset executes, stating plainly that testing progress will be cleared, that accounts and logins are unaffected, and why the new curriculum is better. The notice SHALL go to every account, not only active ones — an inactive tester who returns months later deserves to have been told.

#### Scenario: Notice precedes destruction

- **WHEN** the operational sequence runs
- **THEN** the notification step completes, and the agreed waiting period elapses, before any destructive run is permitted

#### Scenario: Every account is included

- **GIVEN** 22 registered accounts
- **WHEN** the notification is sent
- **THEN** all 22 receive it, regardless of activity

### Requirement: Early testers are commemorated with a granted badge

Users who completed more than 2 lessons before the reset SHALL receive a commemorative achievement recognising them as early testers. This badge is a **grant, not a threshold**: `evaluate_thresholds` derives badges from current stats, and the stats that would qualify these users are precisely what the reset destroys. Therefore:

- Eligibility SHALL be snapshotted from pre-reset data, before any deletion.
- The badge SHALL be granted directly into `user_achievements`, outside threshold evaluation.
- The badge SHALL survive the reset's achievement reconciliation — it is not activity-derived, so removing unsupported activity badges must not remove it.
- A catalog entry SHALL exist for it (with the grant documented as manual), because `list_achievements` renders only catalog keys — a grant without a catalog entry is invisible.

Measured on production 2026-07-18, eligibility (>2 completed lessons) covers 4 accounts, of which 2 are the maintainer's own (`jayantsingh924@`, `jayantsingh9242@`). Whether the maintainer's accounts receive the badge is an explicit decision, not an accident of the query.

#### Scenario: Eligibility is decided before deletion

- **GIVEN** a learner with 5 completed lessons at snapshot time
- **WHEN** the reset later destroys their `lesson_progress`
- **THEN** they still receive the badge, because eligibility was computed from the snapshot

#### Scenario: Badge survives reconciliation

- **GIVEN** the reset removes activity-derived achievements no longer supported by data
- **WHEN** reconciliation completes
- **THEN** the commemorative badge remains unlocked for its holders

#### Scenario: Badge is visible

- **WHEN** a holder views their achievements
- **THEN** the commemorative badge renders with its label and description like any catalog achievement

### Requirement: Destructive content reset is forbidden after public launch

A destructive content reset SHALL be permitted only before public launch, and SHALL be performed at most once, with advance notice to existing users. After public launch it SHALL NOT be performed; curriculum change SHALL happen through revisions, versioning, and migration instead.

Every invocation SHALL be logged with operator and timestamp, so a second run is visible rather than quiet.

#### Scenario: The policy is discoverable where it will be needed

- **WHEN** an engineer reads the project's destructive-operations guidance
- **THEN** the reset policy and its pre-launch/post-launch boundary are stated there

#### Scenario: Runs are attributable

- **WHEN** a destructive run completes
- **THEN** a log entry records operator, timestamp, and per-table deleted counts
