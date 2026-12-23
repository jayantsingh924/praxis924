# Everyday commands (`make`)

> **Section 01 of the [documentation book](../README.md).** Every command you need day to day,
> from the repo root. Run `make` on its own to print this list in your terminal.
>
> **Last reviewed:** 2026-12-20 · Source of truth: [`Makefile`](../../Makefile)

---

## One-time install

| You need | Why |
| --- | --- |
| Docker Desktop | Runs Postgres, Redis, the backend and the frontend |
| Python 3.14 + [`uv`](https://docs.astral.sh/uv/) | Backend tests and local hot reload |
| Node 20+ | Frontend lint, build and browser tests |
| Git | — |
| GNU make | Runs the commands below |

**Windows:** install make with `winget install ezwinports.make` (or `choco install make`), then open a
new terminal. The Makefile runs its commands in **Git Bash**, so Git for Windows must be installed
at `C:\Program Files\Git`. Works from PowerShell, cmd or Git Bash.

**macOS / Linux:** `make` is usually already installed.

---

## First run

```bash
make setup     # creates .env from .env.example, installs backend + frontend deps
make up        # builds and starts everything in Docker
```

Open http://localhost:3000 (app) and http://localhost:8000/docs (API). The first start takes a few
minutes; after `make up` returns, give the frontend ~30 seconds.

The app runs with **no API keys**. Admin login is seeded from `ADMIN_EMAIL` / `ADMIN_PASSWORD` in
`.env`, so fill those in before you log in.

---

## The commands

### Run the app

| Command | What it does |
| --- | --- |
| `make up` | Build and start the whole app in Docker |
| `make down` | Stop the app. **Your data is kept.** |
| `make build` | Rebuild backend + frontend after you change code |
| `make logs` | Show live backend logs (Ctrl+C to stop watching) |
| `make reset` | ⚠ **Deletes the database** and starts fresh. Needed after you change a model, because new tables are created on startup, not by migrations ([ADR 0002](../decisions/0002-hybrid-schema-migrations.md)). |

### Develop with hot reload

| Command | What it does |
| --- | --- |
| `make dev` | Postgres + Redis stay in Docker; backend and frontend run on your machine and reload when you save. Ctrl+C stops both. |
| `make kill` | Frees ports 3000 and 8000 when a dev server got stuck. It never kills Docker; if Docker holds the port, run `make down`. |

### Test

| Command | What it does | Time |
| --- | --- | --- |
| `make test` | Backend unit tests, in parallel | ~1.5 min |
| `make test-e2e` | Browser (Playwright) tests against the running app. Start it first with `make up`. | ~35 min |
| `make check` | **While coding.** Lint, backend tests, content check, frontend build. No Docker needed. | ~2.5 min |
| `make verify` | **Before a PR.** Everything in `check`, plus migration check, integration tests and browser tests. | ~40 min |

What each check covers, and what to do when one fails: **[Testing guide](testing.md)**.

---

## Common situations

| Situation | Do this |
| --- | --- |
| I changed backend or frontend code and want to see it in Docker | `make build` |
| I added or changed a database model | `make reset` (wipes local data) |
| Port 3000 or 8000 is "already in use" | `make kill`; if Docker holds it, `make down` |
| Something is broken and I want to see why | `make logs` |
| I'm about to open a pull request | `make verify` |
| A command I need isn't here | Use `docker compose …` directly — see the [README](../../README.md#quickstart) |
