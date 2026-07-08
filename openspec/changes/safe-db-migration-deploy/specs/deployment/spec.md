## MODIFIED Requirements

### Requirement: CD deploys over SSH only after CI passes on main
The system SHALL run the `Deploy` workflow (`.github/workflows/deploy.yml`) via a `workflow_run` gate that triggers on completion of the `CI` workflow on the `main` branch (or manual `workflow_dispatch`), and SHALL proceed only when `github.event.workflow_run.conclusion == 'success'` or the run was manually dispatched. When it proceeds it SHALL SSH to the host using secrets `DEPLOY_HOST`, `DEPLOY_USER`, `DEPLOY_SSH_KEY`, `DEPLOY_PATH` (and optional `DEPLOY_PORT`, default 22), then run `git fetch --prune origin`, `git reset --hard origin/main`, a volume-identity guard check (see the volume-identity requirement below), `docker compose up -d --build --remove-orphans`, `docker image prune -f`, a migration pre-flight check against the running database, `alembic upgrade head`, and health-check the backend (`http://127.0.0.1:8000/health`) and frontend (`http://127.0.0.1:3000/`), failing the deploy if either does not become healthy. The migration pre-flight check SHALL abort the deploy before `alembic upgrade head` runs if the target database is unstamped (no `alembic_version` row); it SHALL proceed unattended in all other cases. A `deploy-production` concurrency group with `cancel-in-progress: false` SHALL prevent interrupting an in-flight deploy.

#### Scenario: Green CI on main triggers an SSH deploy
- **GIVEN** the `CI` workflow completes successfully on `main`
- **WHEN** the `workflow_run` event fires for the `Deploy` workflow
- **THEN** the gate passes (`conclusion == 'success'`), the job SSHes to `DEPLOY_HOST`, hard-resets the server checkout to `origin/main`, passes the volume-identity guard, rebuilds and restarts the Compose stack, passes the migration pre-flight check, runs `alembic upgrade head`, and verifies backend and frontend health before reporting success

#### Scenario: Failed CI does not deploy
- **GIVEN** the `CI` workflow finished with a non-success conclusion on `main`
- **WHEN** the `Deploy` workflow's `workflow_run` trigger fires
- **THEN** the `if` gate is false (not `workflow_dispatch`, `conclusion != 'success'`) and the deploy job is skipped, so nothing ships

#### Scenario: Unstamped production database blocks the deploy before migrations run
- **GIVEN** the production database's `alembic_version` state cannot be determined (no row present)
- **WHEN** the CD workflow reaches the migration pre-flight check, after the Compose stack has been rebuilt but before `alembic upgrade head` runs
- **THEN** the deploy job fails with a message pointing to the stamp-vs-migrate recovery runbook, and `alembic upgrade head` is not executed against production in that run

## ADDED Requirements

### Requirement: Compose volume identity guard prevents silent creation of an orphaned empty data volume
The system SHALL check, before `docker compose up` runs in both local dev tooling (the `rebuild`/`db-reset` skills) and the CD SSH deploy step, whether the Compose stack's expected named volumes (`praxis924_pgdata`, `praxis924_redisdata`, `praxis924_uploads`) already exist. If none of the expected volumes exist AND a differently-named Docker volume exists whose name ends in the same suffix (`_pgdata`, `_redisdata`, or `_uploads`), suggesting a prior instance of this project under a different Compose project identity, the guard SHALL treat this as a likely environment-identity mismatch: it SHALL abort with a clear message in non-interactive contexts (CD), and SHALL require explicit operator confirmation before proceeding in interactive contexts (local dev).

#### Scenario: First-ever setup proceeds without a warning
- **GIVEN** no volume named `praxis924_pgdata`, `praxis924_redisdata`, or `praxis924_uploads` exists, and no other volume ending in those suffixes exists either
- **WHEN** `docker compose up` is invoked
- **THEN** the guard finds no candidate prior-instance volume and proceeds without blocking, and Compose creates fresh empty volumes as expected for a first-time setup

#### Scenario: Local dev rebuild is blocked by a project-identity mismatch until confirmed
- **GIVEN** no `praxis924_pgdata` volume exists, but a `praxis924-main_pgdata` volume exists containing prior data
- **WHEN** a developer runs the `rebuild` skill, which invokes `docker compose up -d --build`
- **THEN** the guard detects the suffix match, warns that a differently-named volume with likely prior data was found, and requires explicit confirmation before continuing, rather than silently letting Compose create a new empty `praxis924_pgdata` volume

#### Scenario: CD deploy aborts non-interactively on a project-identity mismatch
- **GIVEN** the EC2 host has a volume ending in `_pgdata` that does not match the expected `praxis924_pgdata` name
- **WHEN** the CD workflow's SSH step reaches the volume-identity guard before `docker compose up -d --build --remove-orphans`
- **THEN** the guard aborts the deploy job with a message identifying the mismatched volume, since the non-interactive CD context cannot prompt for confirmation
