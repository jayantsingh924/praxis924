# 01 · Getting Started

> **Section 01 of the [documentation book](../README.md).** Orientation for anyone opening this repo
> for the first time — human or agent.
>
> Want the guided, sequential version (clone → first PR)? → **[Developer Handbook](handbook.md)**
>
> **Last reviewed:** 2026-07-24

---

## What Praxis924 is, in one paragraph

An AI-powered skill-practice / learning platform. Admins build a structured syllabus
(**Technology → Domain → Framework → Lesson**) and the system **AI-generates** each lesson — four
sections with a review loop, plus ten exercises — optionally **grounded** in an uploaded dataset via
RAG. Learners browse published lessons, practise exercises, get an AI-graded coding challenge, ask
**Lucy** (an AI Teacher that grounds itself in the lesson you opened it from), run mock interviews,
and have their progress tracked. The curriculum is also a portable **content pool** — a git-friendly
folder of Markdown + JSON — so it can be shared and grown across instances.

---

## Read these four, in this order

| # | Doc | Why | Time |
| --- | --- | --- | --- |
| 1 | [`README.md`](../../README.md) (repo root) | What it is, how to run it | 5 min |
| 2 | [System map](../system-map.md) | What actually runs, and which doc owns each box | 2 min |
| 3 | [Contributing](../../.github/CONTRIBUTING.md) | Development workflow, code conventions, and pull request guidance. | 5 min |
| 4 | [architecture/system-architecture.md](../architecture/system-architecture.md) | The design behind the map | 15 min |

Then keep [Where should I look?](../where-to-look.md) open in a tab — it routes any task to its doc.

---

## Run it

Docker is the source of truth:

```bash
cp .env.example .env        # then fill in keys
docker compose up -d --build
# Frontend http://localhost:3000 · API http://localhost:8000 · Swagger /docs
docker compose logs -f backend
```

Day-to-day development usually runs backend/frontend **natively** with only `db` + `redis` in
Docker — it avoids an image rebuild on every change. Both modes, and the trap where they collide on
ports 8000/3000, see [Contributing](../../.github/CONTRIBUTING.md) and [Local development](../../README.md#local-development).

**No LLM keys?** Everything still runs — generation falls back to deterministic placeholder content.
That is a feature, not a broken install.

---

## The shape of the code

```
backend/app/
  api/v1/        thin routers
  services/      the logic lives here (llm_service, lucy_service, generation_workflow, …)
  repositories/  all DB access
  models/        SQLAlchemy models — new ones must be imported in main.py
frontend/src/
  app/(dashboard)/   learner shell      app/admin/   admin console
  services/          API clients        components/  UI
content_pool_sample/ MIT sample curriculum (the production pool is a private repo)
docs/                you are here
openspec/            proposals for work not yet landed
```

Full tour: [architecture/folder-structure-and-strategy.md](../architecture/folder-structure-and-strategy.md)

---

## Five things that will surprise you

Enough to keep you out of trouble on day one. The full list is in the
[Handbook](handbook.md#the-ten-gotchas-that-will-bite-you).

1. **`docker compose down -v` wipes the database.** Dev only. Never on the server.
2. **Pushing *anything* to `main` redeploys production** — including a docs-only commit. CD is gated
   on the branch, not on what changed.
3. **New tables are auto-created; altering an existing table needs Alembic.** Letting both own the
   same table has already broken one deploy.
4. **Quota errors are the normal failure mode, not bugs.** Free tiers run out; the provider chain
   fails over; a red test suite is often an exhausted key.
5. **`NEXT_PUBLIC_*` is inlined at build time.** Setting it only at runtime silently ships the
   default — which, for `NEXT_PUBLIC_SITE_URL`, de-indexes the whole site.

---

## Where to go next

- **Contributing a change** → [Developer Handbook](handbook.md), then
  [openspec-guide.md](../openspec-guide.md)
- **Any specific task** → [Where should I look?](../where-to-look.md)
- **The whole plan** → [project-plan.md](../project-plan.md)
- **All ten book sections** → [docs/README.md](../README.md)
