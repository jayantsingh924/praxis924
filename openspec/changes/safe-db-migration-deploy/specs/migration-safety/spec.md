## ADDED Requirements

### Requirement: CI fails a pull request when SQLAlchemy models and Alembic migrations have drifted
The system SHALL run a migration-drift check in the CI `backend` job (`.github/workflows/ci.yml`) that fails the job when `alembic check` (run against a Postgres database migrated to `head`) reports that `--autogenerate` would produce a non-empty diff between the current SQLAlchemy models and the latest checked-in migration.

#### Scenario: A model change without a migration fails CI
- **GIVEN** a pull request adds a column to a SQLAlchemy model in `backend/app/models/` but does not add a corresponding Alembic revision
- **WHEN** the CI `backend` job runs the migration-drift check
- **THEN** `alembic check` detects the undeclared schema change and the CI job fails with a message identifying the drift, before the pull request can be merged

#### Scenario: A model change with a matching migration passes CI
- **GIVEN** a pull request adds a column to a SQLAlchemy model and includes a new Alembic revision that adds the same column
- **WHEN** the CI `backend` job runs the migration-drift check
- **THEN** `alembic check` reports no diff and the CI job passes

### Requirement: Deploy pre-flight validates the target database's migration state before upgrading
The system SHALL run a pre-flight migration-state check immediately before `alembic upgrade head` in the CD workflow (`.github/workflows/deploy.yml`). The check SHALL query the target database's Alembic state (`alembic current`) and classify it as one of: unstamped (no `alembic_version` row), stamped-behind-head (a known prior revision), or already-at-head. Only the unstamped case SHALL abort the deploy; the other two cases SHALL proceed to `alembic upgrade head` as before.

#### Scenario: Unstamped database aborts the deploy with a clear message
- **GIVEN** the target database has no `alembic_version` table or row
- **WHEN** the CD workflow's pre-flight step runs before `alembic upgrade head`
- **THEN** the deploy job fails immediately with a message identifying the database as unstamped and pointing to the stamp-vs-migrate recovery runbook, and `alembic upgrade head` is never executed against that database in this run

#### Scenario: Normally-behind database proceeds unattended
- **GIVEN** the target database is stamped at a known prior revision behind `head`
- **WHEN** the CD workflow's pre-flight step runs
- **THEN** the check passes without operator intervention and `alembic upgrade head` runs as it does today

#### Scenario: Already-current database proceeds unattended
- **GIVEN** the target database is already stamped at `head`
- **WHEN** the CD workflow's pre-flight step runs
- **THEN** the check passes and `alembic upgrade head` runs as a safe no-op, matching current behavior

### Requirement: Documented stamp-vs-migrate recovery runbook for an unstamped or drifted database
The system SHALL document, in `docs/`, a deterministic decision procedure an operator follows when the deploy pre-flight check (or manual inspection) finds a database with no `alembic_version` row: (1) inspect the actual schema against what `head`'s migrations would produce; (2) if the schema already matches `head` exactly, run `alembic stamp head` to record history without re-running DDL; (3) if the schema is genuinely behind, run `alembic upgrade head` to apply the pending DDL. The runbook SHALL NOT be automated into an unattended stamp-or-migrate decision in CI/CD.

#### Scenario: Operator resolves an unstamped database whose schema already matches head
- **GIVEN** a database flagged as unstamped by the pre-flight check, where manual inspection confirms every column/table from the migration chain already exists
- **WHEN** the operator follows the runbook
- **THEN** they run `alembic stamp head`, the database becomes correctly stamped without any DDL being executed, and the next deploy's pre-flight check passes

#### Scenario: Operator resolves an unstamped database that is genuinely behind
- **GIVEN** a database flagged as unstamped by the pre-flight check, where manual inspection shows columns from recent migrations are missing
- **WHEN** the operator follows the runbook
- **THEN** they run `alembic upgrade head` directly (outside the blocked CD run) to apply the pending DDL, after which the database is both schema-current and correctly stamped
