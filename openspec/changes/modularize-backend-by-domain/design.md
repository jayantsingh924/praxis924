# Design — Modularize the backend by business domain

## Context

The backend is a modular monolith: one FastAPI application and one deployment, with thin routers,
SQLAlchemy models, repositories, services, shared integrations, and DBOS workflows. That remains
the right deployment model. The change is about where code lives and how its ownership is
communicated, not introducing microservices or a new architecture framework.

The move has important composition points:

- `app/api/v1/__init__.py` assembles every public router.
- `app/models/__init__.py` imports all model modules for Alembic metadata discovery.
- `app/main.py` imports models for `create_all()` and imports DBOS workflows for registration.
- `backend/migrations/env.py` imports `app.models` before reading `Base.metadata`.

All of these must remain explicit and verifiable after models and routers move.
The baseline exposed a pre-existing registry gap: importing `app.main` registers 59 tables,
while importing `app.models` alone registers only 51. The refactor must register all 27 model
modules through `app.models`; this aligns Alembic discovery with application startup without
changing any model definitions or database schema.

## Goals

- Make a business capability's implementation discoverable in one domain package.
- Keep shared infrastructure and external-provider code distinct from product policy.
- Preserve every API and runtime contract and leave SQLAlchemy metadata unchanged.
- Make startup composition and model/workflow registration easy to audit.
- Update the architecture documentation in the same change.

## Non-goals

- No microservices, new runtime processes, or deployment changes.
- No endpoint, authorization, error-code, request/response, or learner-visible behavior changes.
- No database schema changes, migration revisions, or changes to Alembic ownership.
- No broad business-logic redesign, service API redesign, dependency-injection framework, or
  cross-domain rewrite beyond what is required to update imports.
- No change to Mentor OS v1 boundaries, Lucy's responsibilities, or the existing content-generation
  and learning authorities; their modules are only relocated.
- No frontend restructuring.

## Target structure

```text
backend/app/
|-- api/
|   |-- deps.py                # FastAPI authentication/entitlement dependencies
|   `-- v1/                    # versioned router composition; no domain business logic
|-- core/                      # config, DB, security, logging, middleware, exceptions
|-- integrations/              # reusable external-provider adapters
|   |-- ai/
|   |-- embeddings/
|   |-- email/
|   `-- payments/
|-- domains/
|   |-- identity/
|   |   |-- api/
|   |   |-- models/
|   |   |-- repositories/
|   |   |-- schemas/
|   |   `-- services/
|   |-- curriculum/            # authoring, taxonomy, generation, RAG, pool, translations
|   |-- learning/              # learner state, practice, progress, journey, mastery
|   |-- mentor/                # Lucy, chat, Mentor OS capabilities
|   |-- community/             # messaging, social, engagement, contributions, notifications, push delivery
|   `-- administration/        # analytics, subscriptions, payments, contact, platform settings
|-- models/
|   `-- __init__.py            # explicit registry importing every domain model
|-- prompts/                   # retained until prompt ownership is assigned during inventory
|-- scripts/
|-- seed_data/
|-- tests/
`-- main.py                    # application composition root
```

Each domain contains only the subpackages it actually needs. Durable workflows live with the
domain that owns them (for example, lesson generation with curriculum); startup imports the
workflow registration modules explicitly. Prompt files move into their owning domain when their
ownership is clear; otherwise they remain in `app/prompts/` for this change.

### Domain assignment

| Domain | Initial ownership |
| --- | --- |
| `identity` | Authentication, user profiles, login protection, and user administration |
| `curriculum` | Content catalog and authoring, taxonomy, lesson generation/review, RAG/research, content pool, sync, and localization |
| `learning` | Practice, challenges, interviews, progress, review, learner state, goals, diagnostics, journey, mastery, and skill evidence |
| `mentor` | Lucy/chat runtime, its tools and usage policy, Mentor OS capabilities, and chat audit |
| `community` | Messaging/WebSockets, follows/social, lesson engagement, contributions, notifications, and push subscriptions |
| `administration` | Analytics, subscriptions/payments, contact, and platform settings |

During the initial inventory, assign every existing module to one owner and document any
cross-domain calls that already exist. Do not invent abstractions or move ownership solely to
enforce a theoretical dependency rule.

The existing Web Push service remains in `community`: it coordinates database-backed
subscriptions, stale-subscription deletion, and delivery, so it is not a reusable provider-only
adapter. `api/deps.py` remains the shared FastAPI dependency boundary because entitlement and
authentication dependencies are consumed by multiple domain routers.

## Decisions

### 1. Domain packages own application code; API versioning stays centralized

Routes, schemas, services, repositories, and domain models are colocated under their domain.
`app/api/v1/` remains the single place that includes routers and assigns the existing version
prefixes/tags. This preserves the public HTTP contract while making feature ownership visible.

### 2. Keep `core` small and provider adapters explicit

`app/core/` remains for cross-cutting application/runtime concerns. External APIs and reusable
provider clients move to `app/integrations/`; domain-specific orchestration stays in the owning
domain. Do not move product policy into integrations.

### 3. Preserve a central model registry

Keep `app.models` as the stable metadata-registration package, with its `__init__.py` importing
all model modules from the new domain locations. `backend/migrations/env.py` continues to import
`app.models`. `main.py` imports that registry before `create_all()`. The registry is not a second
model implementation and must not omit any table.

### 4. Preserve explicit workflow registration

Keep DBOS decorators and workflow implementations with their owning domain. `main.py` imports
each workflow-registration module before `DBOS.launch()`. Importing the application must not
silently omit a queue, scheduled job, or workflow.

### 5. Change internal import paths atomically

Update all application and test imports in the same structural change. Private Python module paths
are not public API. Add a compatibility shim only if the inventory proves an out-of-repository
consumer depends on that path; do not maintain two parallel layouts by default.

### 6. No schema or runtime changes

Keep SQLAlchemy column definitions, relationships, constraints, and table names identical. Do not
add an Alembic revision. Preserve API registration order and all router prefixes/tags. The full
backend suite, metadata/migration-drift verification, and startup/import checks are the acceptance
gates.

## Migration sequence

The user chose a coordinated all-at-once restructure. Implement it as one complete change, but
perform the work in controlled internal steps:

1. Inventory all backend modules, imports, route registrations, model registrations, workflow
   registrations, and test path references; confirm each module's domain owner.
2. Create the target package skeleton and move shared provider adapters to `integrations/`.
3. Move domain-owned modules and update every internal import, retaining the existing API router
   aggregator and adding an explicit domain-model registry.
4. Update startup workflow registration and test imports; confirm no old implementation copies
   remain.
5. Update backend and architecture documentation, then run the acceptance checks once the tree is
   complete.

Do not leave the application in a mixed old/new structure in the final change.

## Risks and mitigations

| Risk | Mitigation |
| --- | --- |
| A missed model import makes a real table invisible to Alembic autogenerate | Register all 27 modules; verify `app.models` and `app.main` both expose the same 59-table metadata and run the migration-drift check |
| A workflow import is lost so DBOS no longer registers a worker/job | Keep an explicit startup import list and add an import/registration smoke check |
| Router wiring changes a route or tag | Keep `api/v1` as the composition point and compare the generated OpenAPI route surface before/after |
| Circular imports appear after domain moves | Inventory existing dependency directions first; keep API composition out of domain internals and avoid introducing new cross-domain abstractions |
| Hidden references remain in scripts/tests/docs | Repository-wide search for old `app.services`, `app.schemas`, `app.repositories`, `app.api.v1`, and model module paths; update or explicitly retain each reference |
| Structural churn obscures behavior regressions | No feature changes in the same change; run the full backend suite and migration-drift check after the complete move |

## Rollback

The change is an internal code-organization refactor with no data or schema operation. Reverting
the code and documentation changes restores the previous import layout; no database rollback is
required.
