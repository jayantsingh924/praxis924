# Modularize the backend by business domain

## Why

Praxis924 is already a single FastAPI application with a sensible layered starting point, but
the application has grown substantially: 26 versioned API modules and roughly 78 service modules
sit across broad, mostly flat `api/v1`, `models`, `repositories`, `schemas`, and `services`
directories. Finding and changing one capability requires navigating several global folders, and
the current folder-structure guide no longer matches the codebase.

Restructure the backend as a **modular monolith organized by business domain**. Keep the existing
deployment unit and public API; make related routes, contracts, persistence code, and workflows
easier to locate together.

## What Changes

- Move backend application code into domain packages for identity, curriculum, learning, mentor,
  community, and administration, with only the subpackages each domain needs.
- Keep shared runtime concerns in `app/core/` and reusable external-provider adapters in
  `app/integrations/`.
- Retain `app/api/v1/` as the versioned API composition point. It wires domain routers without
  changing route paths, methods, tags, request/response shapes, or status codes.
- Preserve explicit model discovery for both `Base.metadata.create_all()` and Alembic, and
  explicit DBOS workflow registration during application startup.
- Update backend imports, tests, and directly related architecture documentation to match the
  new structure.
- Do not add compatibility shims for old private Python module paths unless the inventory finds
  a real external consumer.

## Capabilities

### New Capabilities

- `backend-architecture`: domain package ownership, versioned router composition, complete model
  registration, and explicit workflow registration.

### Modified Capabilities

_None._ Existing architecture-documentation requirements remain unchanged; the directly related
folder map and backend architecture docs will be updated to reflect the implemented structure.

## Impact

- `backend/app/`: API modules, models, repositories, schemas, services, prompts, and workflow
  registration.
- `backend/migrations/env.py` and the model registry: imports must still register every table.
- `backend/app/tests/`: imports and test organization may need to follow the new module paths.
- `backend/README.md`, `docs/architecture/folder-structure-and-strategy.md`, and
  `docs/architecture/architecture-design.md`.
- `docs/project-plan.md`: track the proposal and its implementation state.

There are **no intended database migrations, endpoint changes, or runtime behavior changes**.
