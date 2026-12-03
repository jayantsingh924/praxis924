## ADDED Requirements

### Requirement: Backend business code is organized by domain
The backend SHALL organize business-owned API handlers, schemas, models, repositories, services,
and workflows in domain packages under `backend/app/domains/`. Shared runtime concerns SHALL
remain in `backend/app/core/`, and reusable external-provider adapters SHALL be separated under
`backend/app/integrations/`. A domain package SHALL contain only the subpackages it uses.

#### Scenario: Developer locates a capability
- **WHEN** a developer needs to find or change one backend capability
- **THEN** its domain-owned implementation is located under one corresponding
  `app/domains/<domain>/` package rather than spread across global business-code folders

### Requirement: Versioned API composition preserves the public contract
The backend SHALL keep `app/api/v1/` as the composition point for versioned domain routers. The
domain refactor SHALL preserve every existing route path, HTTP method, request and response shape,
status code, authorization behavior, and router tag.

#### Scenario: Existing API client calls the refactored backend
- **WHEN** a client sends a request supported before the refactor
- **THEN** the same route is registered with the same externally observable contract

### Requirement: All SQLAlchemy models remain discoverable
The backend SHALL explicitly register every domain model through `app.models` so application
startup and Alembic both load the complete `Base.metadata`. A structural refactor SHALL NOT change
the table or column metadata and SHALL NOT require a database migration.

#### Scenario: Alembic loads model metadata
- **WHEN** Alembic imports `app.models` to compare models with the database
- **THEN** metadata includes every existing application table and no table is treated as removed

#### Scenario: Application startup creates metadata
- **WHEN** the application performs its existing `Base.metadata.create_all()` startup step
- **THEN** all existing model tables are registered as before

### Requirement: Durable workflow registration is explicit
The application composition root SHALL import each domain-owned DBOS workflow registration module
before DBOS launches, preserving all existing workflows, queues, and scheduled jobs.

#### Scenario: DBOS launches after the module reorganization
- **WHEN** application startup reaches `DBOS.launch()`
- **THEN** every workflow, queue, and scheduled job that was registered before the refactor has
  been registered
