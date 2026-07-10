## Context

Praxis924 uses a hybrid schema strategy (documented in CLAUDE.md): new tables are auto-created by `Base.metadata.create_all()` on backend startup, while altering existing tables (add/drop column, change an enum) requires an Alembic migration. This is intentional and out of scope to change here. The gap is operational: nothing verifies the two stay in sync, and nothing protects a deploy when they don't.

Today's incident chain: a dev database was built fresh via `create_all()` after the newest models already included columns that, on other databases, arrived via migrations `0002`–`0004`/`21f22c449dde`. `create_all()` doesn't touch `alembic_version` at all, so the DB ended up with the *target* schema but zero migration history. Running `alembic upgrade head` against it replayed `0002_onboarding_fields`'s `ADD COLUMN goal ...` against a table that already had `goal`, raising `psycopg.errors.DuplicateColumn` and aborting mid-workflow. Separately, `docker-compose.yml`'s pinned volume names (`praxis924_pgdata`, etc. — added to avoid a name collision on the EC2 host) mean that if the Compose *project name* differs between two runs (e.g. a folder rename, or a different `-p`/`COMPOSE_PROJECT_NAME`), Compose provisions a brand-new empty volume under the pinned name instead of an error — silently orphaning the real data volume.

Both failures share a root cause: the system has no explicit, checked notion of "what migration state do we expect to be in," so drift is discovered by crashing (or, worse, by silently starting against the wrong data) instead of being caught ahead of time.

## Goals / Non-Goals

**Goals:**
- Catch model/migration drift in CI, before it merges to `main`.
- Make a deploy-time migration problem fail loudly with a clear, actionable message — never a raw stack trace mid-deploy, and never a silent partial-apply.
- Give operators (human or CD) a documented, deterministic decision procedure for "DB is unstamped or its stamp doesn't match its actual schema": when to `alembic stamp head` (schema already matches) vs. when to actually run the pending migration (schema is genuinely behind).
- Make Compose volume identity mismatches loud (a startup error) instead of silent (a fresh empty volume).

**Non-Goals:**
- Rewriting or replacing the hybrid `create_all` + Alembic model. It stays as documented in CLAUDE.md.
- Automatic, unattended repair of a drifted production database. The pre-flight step aborts and reports; a human decides the recovery action (this design deliberately keeps a human in the loop for prod schema surgery).
- Zero-downtime / online-migration tooling (e.g. blue-green schema changes). Out of scope for this change.
- Adding infrastructure-level protection for the EBS data volume in prod (there is no Terraform or other IaC in this repo — the volume is manually provisioned with no automated destroy-guard); this change only addresses Compose-level volume identity for local dev and the EC2 host's Compose invocation.

## Decisions

**1. CI drift check: `alembic check` (Alembic ≥ 1.13) rather than a custom diff script.**
Alembic ships a built-in `alembic check` command that fails (non-zero exit) if `--autogenerate` would produce a non-empty diff between models and the latest migration. This is exactly the invariant we want and avoids maintaining bespoke diffing logic. Alternative considered: running `alembic revision --autogenerate` into a temp file and diffing it against `/dev/null` — rejected as more moving parts for the same outcome `alembic check` already gives us in one command. The CI job spins up a throwaway Postgres (already available via the existing `db` service pattern used elsewhere) since autogenerate needs to reflect against a real schema at the current migration head.

**2. Deploy pre-flight: compare `alembic current` (actual DB stamp) against expectations before running `alembic upgrade head`, not a broader schema-introspection tool.**
A pre-flight script runs `alembic current` against the target DB. Three outcomes:
   - DB has no `alembic_version` row (unstamped) → **abort deploy**, print the runbook pointer (do not guess).
   - DB is stamped somewhere behind `head` → proceed with `alembic upgrade head` as today (this is the normal, expected case and must keep working unattended).
   - DB is already at `head` → proceed (no-op).
   We do NOT attempt to auto-detect "unstamped but schema actually matches head" and auto-stamp during CD — that decision requires eyes-on judgment (is this truly a fresh/never-migrated DB, or a symptom of something worse?), so it's deliberately a manual runbook step, not automated in the pipeline. This trades a small amount of automation for avoiding a script that could paper over real corruption.

**3. Volume-identity guard: an explicit expected-project-name check wrapping `docker compose up`, not a Compose-native feature.**
Docker Compose has no built-in "refuse to create a new volume with this exact name" behavior. The guard is a thin pre-check (shell, invoked by the same entry points that already run `docker compose up` — local `rebuild`/`db-reset` skills and the CD SSH step): before `up`, check whether the expected named volumes (`praxis924_pgdata`, `praxis924_redisdata`, `praxis924_uploads`) already exist; if none exist AND at least one differently-prefixed volume exists that looks like a prior instance of this project (heuristic: same suffix `_pgdata`/`_redisdata`/`_uploads`), warn loudly and require explicit confirmation (local) or abort (CD, non-interactive) rather than silently proceeding to create empty volumes. This is intentionally conservative: false positives (warning when there's genuinely no prior data) are cheap; false negatives (silently orphaning real data) are the incident we just had.

**4. Keep the pre-flight and drift-check logic in plain scripts under `backend/scripts/`, not a new dependency.**
Consistent with existing conventions (`backend/app/scripts/export_pool.py` etc.) and avoids introducing new tooling. CI and CD both shell out to the same script so behavior is identical in both places.

## Risks / Trade-offs

- **[Risk] CI drift check needs a live Postgres to run `alembic check` against.** → Mitigation: reuse the same `pgvector/pgvector:pg16` service-container pattern most CI setups already use for integration tests; spin it up only for this step, migrate to head, then run `alembic check` — bounded, cheap, and matches prod's engine.
- **[Risk] The CD pre-flight abort could block a legitimate deploy if a prod DB is ever legitimately unstamped.** → Mitigation: this is exactly the failure mode we want surfaced, not hidden — the runbook gives an operator a fast, documented path (`alembic stamp head` after verifying schema equivalence) to unblock manually, which is safer than letting CD guess.
- **[Risk] Volume-identity guard heuristic (matching `_pgdata`/`_redisdata`/`_uploads` suffixes) could false-positive on an unrelated volume that happens to share a suffix.** → Mitigation: the guard only warns/blocks, it never deletes or auto-migrates data; a false positive costs a manual confirmation, not data loss.
- **[Risk] Adding a required CI step increases pipeline time and could be seen as friction by contributors making unrelated changes.** → Mitigation: the check only runs in the existing `backend` CI job (which already stands up dependencies) and only fails when there's a genuine drift — it's a correctness gate, not a style gate.
- **[Trade-off] Recovery from an unstamped-but-correct DB remains a manual step rather than fully automated.** Accepted deliberately (see Decision 2) — automating "is this schema drift or is this the exact expected state" risks masking real corruption behind an auto-heal.

## Migration Plan

1. Add `backend/scripts/check_migration_drift.py` (wraps `alembic check`) and wire it into `ci.yml`'s backend job.
2. Add `backend/scripts/preflight_migration_check.py` (wraps `alembic current` + the stamped/unstamped/behind decision) and call it from `deploy.yml` immediately before the existing `alembic upgrade head` line.
3. Add the volume-identity guard as a script invoked by the `rebuild`/`db-reset` skills and inserted into `deploy.yml`'s SSH step before `docker compose up -d --build`.
4. Document the stamp-vs-migrate runbook in `docs/` (linked from CLAUDE.md's existing Alembic gotcha section).
5. Roll out CI drift check first (lowest risk, catches new problems going forward) and validate on a few PRs before enabling the CD pre-flight abort (which can block a deploy) and the volume guard.

No rollback beyond reverting the workflow/script files is needed — none of this touches runtime application code or existing migrations.

## Open Questions

- Should the CD pre-flight abort page/notify (e.g. Slack/email) in addition to failing the GitHub Actions run, given this repo currently has no such integration? Defaulting to "no" (Actions failure + logs is the existing pattern for `ci.yml`/`deploy.yml` failures) unless the user wants alerting added.
- Should the volume-identity guard's "looks like a prior instance" heuristic be configurable (e.g. via an explicit allowlist in `.env`) rather than a fixed suffix match? Starting with the fixed heuristic since it directly matches the incident just observed; revisit if it proves too noisy.
