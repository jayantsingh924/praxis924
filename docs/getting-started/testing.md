# Testing guide

> **Section 05 of the [documentation book](../README.md).** How to run the tests, what each check
> covers, and what to do when one fails. *When* to run the expensive ones is a separate, binding
> rule: [ops/testing-policy.md](../ops/testing-policy.md) — **edit fast → verify narrow → freeze wide**.
>
> **Last reviewed:** 2026-12-20 · Sources: [`Makefile`](../../Makefile), [`scripts/verify.sh`](../../scripts/verify.sh)

---

## The two commands you need

| | `make check` | `make verify` |
| --- | --- | --- |
| **When** | While coding, as often as you like | Once, before you open a PR |
| **Needs Docker** | No | Yes — it builds and starts the app |
| **Time** | ~2.5 min | ~40 min (browser tests are most of it) |
| **Matches** | The CI checks that don't need a database | CI, plus integration and browser tests that CI does not run |

Both print a result table at the end and save full logs to `.verify-logs/`:

```
Result
------
  OK    Frontend lint      61s
  OK    Frontend build     78s
  FAIL  Backend tests     104s  -> .verify-logs/backend-tests.log
  OK    Content gate       13s
```

A failing step does **not** stop the others, so one run shows you everything that is broken. Open the
log named next to each `FAIL`.

---

## What each check covers

| Check | In | What it catches | Run it alone |
| --- | --- | --- | --- |
| **Frontend lint** | check, verify | ESLint errors. Warnings are reported but don't fail. | `cd frontend && npm run lint` |
| **Frontend build** | check, verify | `next build` — includes the TypeScript type check | `cd frontend && npm run build` |
| **Backend tests** | check, verify | ~1,500 unit and contract tests on a throwaway SQLite DB, run in parallel | `make test` |
| **Content gate** | check, verify | The sample curriculum (`content_pool_sample/`) builds and passes its audits | see below |
| **Start app** | verify | The Docker images build and every service becomes healthy | `make up` |
| **Migrations** | verify | You changed a model but didn't write the Alembic migration ([ADR 0002](../decisions/0002-hybrid-schema-migrations.md)) | `bash scripts/check-migrations.sh` |
| **Integration** | verify | Backend tests that call the **running** API (`@pytest.mark.integration`) | `cd backend && uv run pytest -m integration` |
| **Browser tests** | verify | Playwright drives Chrome at desktop and 375px mobile through real user journeys | `make test-e2e` |

Content gate, alone:
`cd backend && DATABASE_URL=sqlite:///./ci_gate.db uv run python -m app.scripts.ci_content_gate ../content_pool_sample`

In `make verify`, the frontend checks, the backend checks and the live-app tests run **at the same
time** in three lanes, so the total is roughly the browser tests' time, not the sum.

---

## What the full run needs from you

`make verify` sets most things itself. You provide one thing:

- **`ADMIN_EMAIL` and `ADMIN_PASSWORD` in `.env`.** Admin browser tests log in with them and the
  integration tests skip without them. The script warns at the start if they are missing.

What the script sets for you, so you don't have to:

- **`GIT_COMMIT` / `EXPECTED_GIT_COMMIT`** — the app is built with the current commit, and the
  browser tests refuse to run against a build from a different commit.
- **`REGISTER_MAX_PER_IP=0`** — the suite signs up far more test learners than the normal limit
  (20 per hour per network). The limit comes back the next time you run `make up`.
- **`PLAYWRIGHT_API_URL`** — defaults to `http://localhost:8000/api/v1`.

**Don't touch Docker while `make verify` runs.** Another `docker compose up` or rebuild during the
run recreates the backend with normal settings, and every test after that point fails for reasons
that have nothing to do with your change.

---

## Where tests live

| Kind | Location | Notes |
| --- | --- | --- |
| Backend unit / contract | `backend/app/tests/test_*.py` | Fixtures in `conftest.py`: `client` (FastAPI `TestClient`) and `db_session` (rolled back after each test) |
| Backend integration | same folder, marked `pytestmark = pytest.mark.integration` | Skip cleanly when the API is unreachable or admin login is missing |
| Browser | `frontend/e2e/*.spec.ts` | `e2e/archive/` is ignored on purpose — see `playwright.config.ts` |

**Parallel backend tests.** `make test` runs pytest with `-n auto` ([pytest-xdist](https://pytest-xdist.readthedocs.io/)).
Each worker gets its own SQLite file (`test-gw0.db`, `test-gw1.db`, …), removed at the end. A test
that only passes when run alone, or only in a certain order, is relying on another test's leftovers
— fix the test, don't drop `-n auto`.

**Browser tests run one at a time** (`workers: 1`) because admin specs change shared data. That is
why they are slow, and why they are only in `make verify`.

---

## When something fails

| Symptom | Likely cause |
| --- | --- |
| `'eslint' is not recognized` / missing modules | Frontend deps not installed — `make setup` (the check scripts also install missing deps) |
| Many AI tests fail with `ReviewUnavailableError` or 503 | Exhausted LLM provider quota, not your change — rerun the test alone |
| Browser tests: `ADMIN_EMAIL/ADMIN_PASSWORD missing from .env` | Fill them in `.env` |
| Browser tests: `git_commit="unknown"` | The app wasn't built by `make verify` (or was rebuilt during the run) |
| Browser tests: `register failed: 429` | The sign-up limit is back on — same cause as above |
| Migrations step fails | Write the migration: `docker compose exec backend alembic revision --autogenerate -m "…"` — see [ops/migration.md](../ops/migration.md) |
