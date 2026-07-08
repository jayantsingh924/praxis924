## Why

A live incident today showed the current migration/deploy path fails unsafely instead of failing safely: a dev database had no `alembic_version` table at all (schema had drifted to match `head` purely via SQLAlchemy `create_all()` creating fresh tables with every current column), so `alembic upgrade head` crashed with `DuplicateColumn` instead of no-op'ing or giving the operator a clear signal. Separately, `docker-compose.yml` pins explicit volume names for the EC2 naming-conflict fix; when the Compose project identity differed, this silently spun up a fresh, empty `pgdata` volume instead of erroring — orphaning a volume with real user/lesson/progress data with zero warning. There is also no CI gate today ensuring every SQLAlchemy model change ships with a matching Alembic revision, so this kind of drift can reach `main` undetected. Fixing these closes an unsafe-by-default gap between "just works in dev" and "safe in CI/CD."

## What Changes

- Add a CI check (`ci.yml`, backend job) that fails a PR when SQLAlchemy models and the latest Alembic migration have drifted — i.e. `alembic revision --autogenerate` against the checked-in migrations would produce a non-empty diff.
- Add a pre-flight migration safety step to the CD workflow (`deploy.yml`) that runs *before* `alembic upgrade head`: it inspects whether the target DB's Alembic state is consistent (stamped, and either at a known revision or cleanly upgradable) and aborts the deploy with a clear, actionable message instead of letting a raw `DuplicateColumn`/other DDL traceback fail mid-deploy.
- Document an explicit, human-in-the-loop runbook for the "unstamped or drifted DB" recovery case (when to `alembic stamp head` vs. when to actually run the pending migration), replacing today's silent "just re-run it and see" behavior.
- Add a volume-identity guard for Docker Compose so a mismatched/unexpected project or volume name is surfaced loudly (at `docker compose up` time, dev and prod) rather than silently provisioning a fresh empty volume in place of the one holding real data.
- **BREAKING (process only, not runtime)**: PRs that change a SQLAlchemy model without a corresponding Alembic revision will now fail CI; no application behavior changes.

## Capabilities

### New Capabilities
- `migration-safety`: CI drift detection between SQLAlchemy models and Alembic migrations, deploy-time pre-flight validation of DB migration state, and the documented stamp-vs-migrate recovery runbook.

### Modified Capabilities
- `deployment`: the CD workflow gains a pre-flight migration-safety step before `alembic upgrade head`, and the Compose stack gains a volume-identity guard so environment/project-name mismatches fail loudly instead of silently creating an empty data volume.

## Impact

- `.github/workflows/ci.yml` — new backend CI step for migration/model drift detection.
- `.github/workflows/deploy.yml` — new pre-flight step before the existing `alembic upgrade head` line.
- `docker-compose.yml` and/or a wrapper script — volume-identity guard for local dev and EC2 prod.
- `docs/` — new runbook section for diagnosing and recovering from an unstamped/drifted DB.
- No changes to `backend/app/models/*`, `backend/migrations/*` content, or runtime application behavior.
