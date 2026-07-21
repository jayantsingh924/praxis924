# Admin Content Management — Domain Hierarchy Delta

This delta inserts a `Domain` level between Technology and Framework in the admin catalog. It ADDs
Domain CRUD and MODIFIES the Framework and Technology requirements to re-parent Framework onto Domain.
Lesson ingestion/lifecycle requirements are unchanged (they key off `framework_id`).

## ADDED Requirements

### Requirement: Domain CRUD as a self-referencing tree under a technology

The system SHALL let an admin create, list, read, update, delete, and reorder `Domain` records in a
`domains` table. A Domain belongs to exactly one Technology (`technology_id`, immutable) and MAY have
a parent Domain (`parent_domain_id`, nullable self-FK) so domains nest arbitrarily deep without a
future migration. A Domain carries a `kind` (validated string: `core`/`specialization`/`framework`/
`library`/`tool`). Slug uniqueness is scoped to siblings: `UniqueConstraint(technology_id,
parent_domain_id, slug)`. Deleting a Domain cascades to its sub-domains, its Frameworks, and their
lessons (`ON DELETE CASCADE` / ORM `cascade="all, delete-orphan"`).

#### Scenario: Create a top-level domain under a technology

- **GIVEN** an existing technology id and a `DomainCreate` payload (`name`, optional `slug`, `kind`)
- **WHEN** the admin calls `POST /admin/technologies/{tech_id}/domains`
- **THEN** the system creates a `domains` row with `parent_domain_id = NULL`, `technology_id = tech_id`,
  a slug unique among the technology's top-level domains, and returns it with HTTP 201

#### Scenario: Create a sub-domain under a parent domain

- **GIVEN** an existing parent domain id
- **WHEN** the admin calls `POST /admin/domains/{parent_id}/domains` with a `DomainCreate` payload
- **THEN** the system creates a child `domains` row whose `parent_domain_id` is the parent and whose
  `technology_id` equals the parent's `technology_id`, and returns it with HTTP 201

#### Scenario: Child technology_id must match parent

- **GIVEN** a create/update that would set a child domain's `technology_id` different from its parent's
- **WHEN** the service validates the write
- **THEN** the system raises `ValidationError` and does not persist the row

#### Scenario: Delete cascades through the domain subtree

- **GIVEN** a domain with sub-domains and frameworks beneath it
- **WHEN** the admin calls `DELETE /admin/domains/{domain_id}`
- **THEN** the domain, its descendant domains, their frameworks, and those frameworks' lessons are all
  removed, and HTTP 204 is returned; an unknown id raises `ResourceNotFoundError`

### Requirement: A domain holds sub-domains XOR learning paths, not both

The system SHALL enforce that a Domain's children are either sub-domains or Frameworks (learning
paths), never a mix — a Domain is a *branch* (has sub-domains) or a *leaf* (has Frameworks). The
service layer rejects adding a Framework to a Domain that already has child domains, and rejects
adding a child domain to a Domain that already has Frameworks.

#### Scenario: Adding a path to a branch domain is rejected

- **GIVEN** a Domain that already has one or more sub-domains
- **WHEN** the admin calls `POST /admin/domains/{domain_id}/frameworks`
- **THEN** the system raises `ValidationError` (domain is a branch, cannot hold learning paths) and
  creates no Framework

#### Scenario: Adding a sub-domain to a leaf domain is rejected

- **GIVEN** a Domain that already has one or more Frameworks
- **WHEN** the admin calls `POST /admin/domains/{domain_id}/domains`
- **THEN** the system raises `ValidationError` (domain is a leaf, cannot hold sub-domains) and creates
  no Domain

### Requirement: Moving a framework or sub-domain preserves all downstream data

The system SHALL let an admin move a Framework (or a whole sub-domain) from one Domain to another as a
re-parent operation — an `UPDATE` of the parent FK — such that all downstream content and learner data
survive unchanged. A move MUST NOT copy-then-delete and MUST NOT duplicate rows.

#### Scenario: Move a framework to another domain

- **GIVEN** `Python → Web → FastAPI` where FastAPI (a Framework) has lessons, exercises, and learner
  `ExerciseAttempt`/progress rows
- **WHEN** an admin moves FastAPI to the `Backend APIs` domain (same technology)
- **THEN** FastAPI's `domain_id` is updated to `Backend APIs`, its lessons/exercises/attempts/progress
  all survive (they key off `framework_id`/`exercise_id`, which do not change), its derived
  breadcrumb/slug-path reflects the new domain, and no rows are duplicated

### Requirement: Slug is the business identity of every catalog node

The system SHALL treat the slug path (`technology_slug → domain_slug → framework_slug`) as the
public/business identity of catalog nodes. Learner-facing lookups, pool export/import, and AI-facing
references SHALL address nodes by slug, never by UUID. Domain slugs are unique among siblings.

#### Scenario: Learner-facing domain lookup is by slug

- **GIVEN** a published domain under a technology
- **WHEN** a learner navigates to `/learn/technologies/{techSlug}/domains/{domainSlug}`
- **THEN** the system resolves the domain by its `(technology, parent, slug)` path, not by UUID, and
  no UUID appears in the learner-facing URL

## MODIFIED Requirements

### Requirement: Framework CRUD under a domain

The system SHALL let an admin create, list, read, update, and delete Framework records in the
`frameworks` table scoped to a parent **Domain** (`frameworks.domain_id`, replacing the former
`technology_id`), enforcing a slug unique per `(domain_id, slug)`. A Framework reaches its Technology
through `framework.domain.technology`; no `technology_id` column is kept on Framework. A transitional
read that lists all frameworks under a technology (across its domains) MAY be retained for convenience.

#### Scenario: Create a framework under a domain

- **GIVEN** an existing (leaf) domain id and a `FrameworkCreate` payload
- **WHEN** the admin calls `POST /admin/domains/{domain_id}/frameworks`
- **THEN** the system verifies the domain exists and is a leaf, creates a `frameworks` row with a slug
  unique within that domain, and returns it with HTTP 201

#### Scenario: List frameworks for a domain

- **GIVEN** an existing domain id
- **WHEN** the admin calls `GET /admin/domains/{domain_id}/frameworks`
- **THEN** the system returns that domain's frameworks ordered by `order_index` then `name`

#### Scenario: Framework carries its technology derivation for breadcrumbs

- **GIVEN** a framework read via any admin framework endpoint
- **WHEN** the DTO is built
- **THEN** the response includes `domain_id`, `domain_name`, `technology_id`, and `technology_name`
  derived via `framework.domain.technology`, without a stored `technology_id` on the framework row

### Requirement: Technology CRUD

The system SHALL let an admin create, list, read, update, and delete Technology records in the
`technologies` table, auto-generating a unique `slug` from the name when none is supplied. A
Technology directly owns **Domains** (not Frameworks); deletion cascades Technology → Domain →
Framework → lesson.

#### Scenario: Create a technology

- **GIVEN** a `TechnologyCreate` payload with a `name` and optional `slug`
- **WHEN** the admin calls `POST /admin/technologies`
- **THEN** the system creates a `technologies` row (unique slug derived from name/slug via
  `_unique_slug`) and returns it with HTTP 201

#### Scenario: Delete cascades to domains and their children

- **GIVEN** an existing technology id
- **WHEN** the admin calls `DELETE /admin/technologies/{tech_id}`
- **THEN** the technology, its domains (and sub-domains), their frameworks, and those frameworks'
  content are removed (ORM `cascade="all, delete-orphan"`) and HTTP 204 is returned
- **AND** an unknown id raises `ResourceNotFoundError`
