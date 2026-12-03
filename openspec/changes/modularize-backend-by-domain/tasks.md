## 1. Inventory and lock the contracts

- [x] 1.1 Inventory every backend API module, model, repository, schema, service, workflow,
  prompt, script, test import, and startup registration. Assign each implementation module to one
  target domain or shared package.
- [x] 1.2 Captured the pre-refactor OpenAPI surface (276 route/method/tag entries), SQLAlchemy
  table set (59 tables via `app.main`), and the two DBOS registration modules; the route set is
  stored in this session's temporary baseline file for parity comparison. Found that the
  standalone `app.models` registry currently exposes only 51 tables, so the move must fix its
  eight missing model imports and make the registry match the 59-table startup metadata.
- [x] 1.3 Searched backend application, migration, script, and test imports for consumers of the
  current private module paths; all in-repository imports can be updated with the move.

## 2. Create the package boundaries

- [x] 2.1 Create `app/domains/` packages for identity, curriculum, learning, mentor, community,
  and administration, adding only needed `api`, `models`, `repositories`, `schemas`, `services`,
  and `workflows` subpackages.
- [x] 2.2 Create `app/integrations/` packages for reusable AI, embedding, email, and payment
  adapters; keep database-backed push delivery in the community domain.
- [x] 2.3 Establish the explicit domain router exports consumed by `app/api/v1/__init__.py`;
  preserve every existing prefix and tag.

## 3. Move implementation and update imports

- [x] 3.1 Move identity and administration modules, models, repositories, schemas, and services;
  update all application and test imports.
- [x] 3.2 Move curriculum modules, models, repositories, schemas, services, prompts, and durable
  generation workflows; update all application and test imports.
- [x] 3.3 Move learning modules, models, repositories, schemas, and services; update all
  application and test imports.
- [x] 3.4 Move mentor modules, models, repositories, schemas, services, prompts, and DBOS or
  scheduled workflows where present; update all application and test imports.
- [x] 3.5 Move community modules, models, repositories, schemas, services, and workflows; update
  all application and test imports.
- [x] 3.6 Move reusable external-provider adapters to `app/integrations/` and update their
  callers; do not change provider selection, retry, caching, or failure behavior.
- [x] 3.7 Remove obsolete flat implementation modules after confirming each implementation has
  exactly one new owner and no in-repository imports still target the old paths.

## 4. Preserve application composition

- [x] 4.1 Update `app/models/__init__.py` to explicitly import every domain model; keep
  `backend/migrations/env.py` importing that registry and keep `main.py` loading it before
  `create_all()`.
- [x] 4.2 Update `app/api/v1/__init__.py` to compose the domain routers with unchanged prefixes,
  tags, and registration behavior.
- [x] 4.3 Update `main.py` workflow imports so every DBOS workflow, queue, and scheduled job is
  registered before `DBOS.launch()`.
- [x] 4.4 Confirm no schema drift is introduced and no migration revision is generated.

## 5. Documentation and acceptance

- [x] 5.1 Update `backend/README.md`, `docs/architecture/folder-structure-and-strategy.md`, and
  `docs/architecture/architecture-design.md` to show the implemented package layout and accurate
  domain ownership.
- [x] 5.2 Run a repository-wide stale-import search and resolve all references to removed module
  paths.
- [x] 5.3 Verify application import/startup, complete model registration, OpenAPI route parity,
  and DBOS registration parity against the baselines from 1.2.
- [x] 5.4 Run `cd backend && uv run pytest -q` once against the completed refactor and run the
  documented migration-drift check; both must pass with no generated migration.
- [x] 5.5 Update `docs/project-plan.md` to mark the architecture item complete and bump its
  "Last reconciled" date only after the accepted implementation is verified.
