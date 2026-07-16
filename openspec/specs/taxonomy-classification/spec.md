# Taxonomy Classification Specification

## Purpose

Admins repeatedly create Technology records for things that are really frameworks or libraries nested under an existing Technology (e.g. "FastAPI" under "Python"), flattening the curriculum hierarchy. This capability provides a standalone taxonomy reference (`TaxonomyEntry`, seeded from a curated file) and a lookup-first, LLM-fallback classification service that answers "is this a technology, a framework, or a library, and what is its parent?" — with admin-approved answers written back so the same question is never paid for twice. The service is deliberately isolated from the `Technology`/`Framework` models; the admin classify-before-create endpoint and the nest-as-framework UI action are its only consumers.

## Requirements

### Requirement: Taxonomy reference table
The system SHALL maintain a `TaxonomyEntry` table (`id`, `name`, `aliases` as a JSON list,
`kind` as `technology`/`framework`/`library`, `parent_id` as a nullable self-referential foreign
key, `source` as `seed`/`ai_approved`, `created_at`), seeded on startup from a curated
`backend/app/seed_data/taxonomy.json` file using a two-pass insert (parent entries first, then
children resolving `parent_id` against the already-inserted parent rows). Seeding SHALL be
idempotent on `name` — re-running it SHALL NOT create duplicate entries.

#### Scenario: Seed data is loaded on a fresh database
- **GIVEN** an empty `taxonomy_entries` table
- **WHEN** the backend starts up
- **THEN** the curated seed entries are inserted, with framework/library entries' `parent_id`
  correctly resolved to their parent technology's row id

#### Scenario: Re-seeding does not duplicate entries
- **GIVEN** a `taxonomy_entries` table already populated from a prior seed run
- **WHEN** the seed step runs again
- **THEN** no duplicate rows are created for names that already exist

### Requirement: Lookup-first, LLM-fallback classification
The system SHALL provide `taxonomy_service.classify(name, description, existing_names: list[str])
-> TaxonomyResult`. It SHALL first normalize (lowercase, strip) and look up `name` against
`TaxonomyEntry.name` and `.aliases`; on a match it SHALL return immediately with zero LLM calls.
On a miss it SHALL call `llm_service.classify_technology(name, description, existing_names)`,
which returns a name-based `kind`, `parent_name` (nullable), `confidence`, and `reason`;
`taxonomy_service` SHALL resolve `parent_name` to an existing `TaxonomyEntry.id` (or `null` if the
parent itself is not yet in the table) before returning, so the LLM-facing shape is name-based but
nothing name-based is ever persisted as the stored relation.

#### Scenario: A known name resolves via lookup with no LLM call
- **GIVEN** `TaxonomyEntry` contains an entry named "FastAPI" with `parent_id` pointing at "Python"
- **WHEN** `classify("FastAPI", ..., existing_names)` is called
- **THEN** it returns `kind=framework`, the parent resolved to Python's row, and no LLM call is made

#### Scenario: A known alias resolves via lookup
- **GIVEN** a `TaxonomyEntry` named "FastAPI" whose `aliases` includes `"fast api"`
- **WHEN** `classify("fast api", ..., existing_names)` is called
- **THEN** it returns the same result as looking up "FastAPI" directly, with no LLM call

#### Scenario: An unrecognized name falls back to the LLM
- **GIVEN** no `TaxonomyEntry` matches `name` or any of its aliases
- **WHEN** `classify(name, description, existing_names)` is called
- **THEN** `llm_service.classify_technology` is called, and any returned `parent_name` is resolved
  to an existing `TaxonomyEntry.id` (or `null` if not found) before the result is returned

### Requirement: Admin-approved classifications are written back
When an admin accepts an AI-suggested classification, the system SHALL insert or update the
corresponding `TaxonomyEntry` with `source="ai_approved"` and the resolved `parent_id`, so that a
subsequent lookup of the same name or alias hits the table directly with no further LLM call.

#### Scenario: Accepting a suggestion makes the next lookup free
- **GIVEN** an admin accepts an AI classification suggesting `"Litestar"` is a framework under
  `"Python"`
- **WHEN** `classify("Litestar", ...)` is called again afterward
- **THEN** it resolves via table lookup with `source="ai_approved"`, and no LLM call is made

### Requirement: Taxonomy service is isolated from Technology/Framework models
`taxonomy_service.py` SHALL NOT import or query the `Technology` or `Framework` models, and SHALL
NOT know that any admin create-Technology flow exists. `existing_names` SHALL always be supplied
by the caller as a plain list of strings; `taxonomy_service` SHALL NOT fetch it itself.

#### Scenario: Classification works without any Technology/Framework import
- **GIVEN** the `taxonomy_service` module
- **WHEN** its imports are inspected
- **THEN** it contains no import of the `Technology` or `Framework` models

### Requirement: Classify-before-create admin endpoint
The system SHALL expose `POST /admin/technologies/classify`, restricted to admin users via
`require_admin`, accepting a candidate Technology name and description, fetching
`existing_names` via the existing `GET /technologies` listing, and returning the
`taxonomy_service.classify(...)` result without creating any row. The existing
`POST /admin/technologies` endpoint SHALL remain unchanged and SHALL NOT itself call
`taxonomy_service`.

#### Scenario: Classify endpoint suggests nesting as a framework
- **GIVEN** an admin submits the name "FastAPI" to `POST /admin/technologies/classify`
- **WHEN** the taxonomy lookup resolves it as a framework under "Python"
- **THEN** the response indicates `kind=framework` and a parent suggestion, and no Technology row
  is created

#### Scenario: Classify endpoint is admin-only
- **GIVEN** an authenticated non-admin user
- **WHEN** they call `POST /admin/technologies/classify`
- **THEN** `require_admin` raises `AuthorizationError` and the request is denied

### Requirement: Nest-as-framework admin UI action
The admin create-Technology form SHALL call the classify endpoint before submitting the create
request. If the classification suggests the name is a framework under an existing Technology, the
UI SHALL present the suggestion and let the admin either accept it — redirecting into the existing
create-Framework flow (`POST /technologies/{tech_id}/frameworks`) pre-filled with the name — or
dismiss it and proceed with the original create-Technology request.

#### Scenario: Admin accepts the nest-as-framework suggestion
- **GIVEN** the classify endpoint suggests "FastAPI" is a framework under "Python"
- **WHEN** the admin accepts the suggestion
- **THEN** the UI navigates to the create-Framework flow under "Python" with the name field
  pre-filled as "FastAPI", and no Technology row is created for "FastAPI"

#### Scenario: Admin dismisses the suggestion
- **GIVEN** the classify endpoint suggests nesting as a framework
- **WHEN** the admin dismisses the suggestion
- **THEN** the original `POST /admin/technologies` create request proceeds unchanged
