# Praxis924 backend

FastAPI application for authentication, lesson management and generation, AI tutoring, practice,
progress tracking, messaging, and related platform services.

## Stack

- FastAPI, Uvicorn, Pydantic, and SQLAlchemy
- PostgreSQL with pgvector
- Redis and DBOS durable workflows
- `uv` for Python dependency management

## Local development

From the repository root, copy `.env.example` to `.env` and set local-only values. Start the
database and Redis with `docker compose up -d db redis`. Then run:

```bash
cd backend
uv sync --dev
uv run uvicorn app.main:app --reload
```

The backend serves `/health` and `/health/ready`. API documentation is at `/docs` in development.

## Tests

```bash
cd backend
uv run pytest -q
```

Some integration checks require the local database and Redis. The release baseline does not include
curriculum or exercise data, so a fresh database has no lessons. See the root
[rights status](../RIGHTS_STATUS.md) before adding any content.

