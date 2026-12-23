# Developer Handbook — clone to first PR

> **The thread; the docs are the beads.** This page sequences existing documentation into a path you
> can follow in 1–2 days. It **links, it does not duplicate** — so when the system changes, the
> linked doc changes and this page usually does not.
>
> **Audience:** a new developer, a returning collaborator, or future-you after six months away.
> **Last reviewed:** 2026-07-24

```mermaid
flowchart LR
  D1["Day 1 · Orient"] --> D2["Day 1–2 · Run & explore"] --> D3["Day 2 · Make a change"]
  D1 -.-> a["01 Getting Started →<br/>system map → Contribution guide"]
  D2 -.-> b["docker compose up · walk the golden path ·<br/>skim the ADR index · run the tests"]
  D3 -.-> c["pick a backlog item · OpenSpec ·<br/>branch → PR → CI green"]
```

---

## Before you start

**Install:** Docker Desktop · Node 20+ · Python 3.14 + [`uv`](https://docs.astral.sh/uv/) · Git ·
GNU make (Windows: `winget install ezwinports.make`). Every command in this handbook is listed in
[Everyday commands](commands.md).

**Configure:** `make setup` (creates `.env` from `.env.example` and installs deps). It runs with **no API keys at all** — generation falls back to
deterministic placeholder content. Add keys when you need real generation; see the AI section of
[`.env.example`](../../.env.example) for the provider chain.

**Ask for:** nothing. There is no external service you must be granted access to in order to run the
whole stack locally.

---

## Day 1 · Orient (≈1 hour, reading only)

1. [`README.md`](../../README.md) — what it is, how to run it.
2. [System map](../system-map.md) — what actually runs, and which doc owns each box. **2 minutes,
   highest ratio of understanding to time in the repo.**
3. [Contributing](../../.github/CONTRIBUTING.md) — setup, code conventions, and pull request guidance.
4. [project-plan.md](../project-plan.md) — where the project is and what is next. Skim §1–§3.

**Checkpoint:** you can say what a *lesson* is made of, and name the four layers of the content
hierarchy, without looking.

---

## Day 1–2 · Run & explore

**Bring it up:**

```bash
make up      # build + start everything
make logs    # live backend logs
```

Frontend `:3000` · API `:8000` · Swagger `/docs`. Admin credentials are seeded from
`ADMIN_EMAIL`/`ADMIN_PASSWORD` in your `.env`.

**Walk the golden path yourself** — this is the product in one pass:

1. Log in as admin → create a Technology → a Domain → a Framework (a "learning path").
2. Generate a syllabus, then generate one lesson. Watch `docker compose logs -f backend` while it
   runs (`make logs`) — you are watching the DBOS workflow ([ADR 0004](../decisions/0004-dbos-durable-generation-workflow.md)).
3. Publish it, log in as a learner, read it, answer an exercise.
4. Open **Lucy** from inside the lesson and ask something — note that she is grounded in that lesson.

**Then skim, don't read:** [decisions/README.md](../decisions/README.md). Thirty-three ADRs; the index
alone tells you where the sharp edges are. Read [ADR 0010](../decisions/0010-exercise-identity-slot-key-vs-uuid.md)
properly if you will touch exercises — it protects learner history.

**Run the tests:**

```bash
make check   # lint, backend tests, content gate, frontend build (~2.5 min)
```

What each check covers: [Testing guide](testing.md).

> If a batch of AI-related tests fails with `ReviewUnavailableError` or 503s, that is almost always
> **exhausted provider quota**, not your change. Confirm by running the same tests in isolation.

**Checkpoint:** you have generated a lesson end-to-end and seen the tests pass.

---

## Day 2 · Make a change

1. **Pick something small** from [backlog.md](../backlog.md) or an unchecked `[ ]` in
   [project-plan.md](../project-plan.md).
2. **Substantial change?** Propose it first — [openspec-guide.md](../openspec-guide.md). Small fix?
   Go straight to code.
3. **Branch.** Never commit to `main` directly — see gotcha #1 below.
4. **Write it** in the house style: inside `backend/app/domains/<domain>/`, thin `api/` routers →
   `services/` for logic → `repositories/` for DB access; custom exceptions in `core/exceptions.py`;
   new models registered in `app/models/__init__.py` (or Alembic can't see them); prompt text only in
   `prompts.py` files ([prompts.md](../architecture/prompts.md)); the copyright header on new files.
5. **Test it.** A behavioural change needs a test that fails without it. Look at
   `backend/app/tests/` for the house style. `make check` while you work; `make verify` once before
   the PR ([Testing guide](testing.md)).
6. **Update the tracker.** [project-plan.md](../project-plan.md) — flip the checkbox and bump
   *Last reconciled*, in the same session.
7. **Open a PR** against `main`. CI runs backend tests + the frontend build (with `tsc` gating).

**Checkpoint:** green CI on a branch, tracker updated, one reviewer-ready diff.

---

## The ten gotchas that will bite you

Curated from project experience and the documentation linked below.

| # | Trap | What happens |
| --- | --- | --- |
| 1 | **A deploy ships all of `main`** | Deploy is a manual workflow, but it ships whatever `main` holds at that moment — including other people's merged work you never looked at. A push to `main` also publishes new images to GHCR. |
| 2 | **`docker compose down -v` drops the volume** | Wipes the database. Dev only; never on the server. The prod DB sits on the root volume with no scheduled backups. |
| 3 | **`create_all` vs Alembic racing for one table** | CD starts the app before migrating, so `create_all` wins and an unconditional `op.create_table` dies with `DuplicateTable` — *after* the new code is live. Guard new-table migrations with a `has_table` check. |
| 4 | **`default=` is Python-side only** | `create_all` and your migration then build *different* schemas from the same model. Declare `server_default=` too. |
| 5 | **`NEXT_PUBLIC_*` is inlined at build time** | Setting it at runtime does nothing. A frontend image built without `NEXT_PUBLIC_SITE_URL` serves `Disallow: /` and de-indexes the site. It comes from a CI build-arg, not the server's `.env`. |
| 6 | **Nginx `proxy_pass` with a trailing slash** | Rewrites `/api/v1/*` → `/v1/*` and every API call 404s. The config lives on the host, so a rebuild can reintroduce it — re-copy [ops/nginx/praxis924.conf](../ops/nginx/praxis924.conf). |
| 7 | **Quota exhaustion looks like a bug** | HF 402, Gemini 429 `limit:0`, Groq 429 TPM. Groq also needs a `User-Agent` header or Cloudflare returns 403. |
| 8 | **Naive `datetime.utcnow()`** | Comparing it against a timezone-aware DB value raises `TypeError` in production. Always `datetime.now(timezone.utc)`. |
| 9 | **A `flex-col` child that scrolls without `min-h-0`** | It overflows instead of scrolling and pushes the sticky footer — the submit button — off-screen. Same class of bug: hand-rolling a `fixed inset-0` overlay instead of using `<SidePanel>` / `<Modal>`. |
| 10 | **Regenerating a lesson used to destroy learner history** | Persistence is an **upsert on `(lesson_id, slot_key)`**, and `exercise_attempts.exercise_id` is nullable `ON DELETE SET NULL` — so any query over attempts must tolerate `NULL`. [ADR 0010](../decisions/0010-exercise-identity-slot-key-vs-uuid.md). |

Bonus, because it costs an hour every time: **run the backend via Docker or `uv run`, never bare
`uvicorn`** — deps live in the uv venv, not system Python.

---

## Where to go deeper

| Section | Start at |
| --- | --- |
| 01 Getting Started | [getting-started/](README.md) |
| 02 Product | [product/prd-and-vision.md](../product/prd-and-vision.md) |
| 03 Architecture | [architecture/system-architecture.md](../architecture/system-architecture.md) |
| 04 Development | [Contributing](../../.github/CONTRIBUTING.md), [openspec-guide.md](../openspec-guide.md) |
| 05 Testing | [plans/e2e-automation-testing-system.md](../plans/e2e-automation-testing-system.md) |
| 06 Deployment | [ops/production-deployment.md](../ops/production-deployment.md) |
| 07 Operations | [ops/sre-troubleshooting-playbook.md](../ops/sre-troubleshooting-playbook.md) |
| 08 AI | [architecture/ai-system.md](../architecture/ai-system.md) |
| 09 Curriculum | [architecture/content-v2.md](../architecture/content-v2.md) |
| 10 Future | [project-plan.md §6](../project-plan.md) |

Full index: [docs/README.md](../README.md) · Any specific task: [Where should I look?](../where-to-look.md)
