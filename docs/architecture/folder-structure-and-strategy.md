# Repository structure

The release baseline contains the application code and contributor documentation. Private
curriculum, seed lessons, media assets, operations runbooks, and the original Git history are
excluded pending release review; see [RIGHTS_STATUS.md](../../RIGHTS_STATUS.md).

```text
backend/
  app/api/          FastAPI routes
  app/core/         configuration, database, authentication, startup
  app/models/       SQLAlchemy models
  app/repositories/ database access
  app/services/     domain and provider integrations
  app/prompts/      AI prompt builders
  app/scripts/      developer and data-management utilities
  app/seed_data/    technology taxonomy metadata only
  app/tests/        backend tests
  migrations/       Alembic schema migrations
frontend/
  src/app/          Next.js routes
  src/components/   shared UI components
  src/services/     backend API clients
  src/store/        client state
docs/
  architecture/     system and data design
  decisions/        architecture decision records
  features/         feature implementation notes
```

Backend code is organized around routers, repositories, services, and SQLAlchemy models. Frontend
code uses Next.js App Router; API access lives in `frontend/src/services/` and shared state lives
in `frontend/src/store/`.

## Database changes

New tables are registered through `backend/app/models/__init__.py`. For changes to existing tables,
create an Alembic migration under `backend/migrations/`; `create_all` does not alter existing
tables. Use a local development database and never connect tests or development tools to a
production database.

