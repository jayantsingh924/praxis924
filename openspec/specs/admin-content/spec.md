# Admin Content Management Specification

## Purpose

Admins build and maintain the curriculum as a three-level hierarchy — Technology → Framework → ContentItem (a "lesson") — through the `/admin` API. This capability covers CRUD on all three levels, two lesson-ingestion paths (JSON paste and `.json` file upload) that convert the source to canonical YAML for storage, and the lifecycle that moves a lesson from `draft` to AI-generated to `published` for learners. Every route in this capability is restricted to admin users via the `require_admin` dependency.

## Requirements

### Requirement: Admin-only access control

The system SHALL restrict every admin content-management endpoint to authenticated users holding the `admin` role, using the `require_admin` dependency.

#### Scenario: Non-admin is rejected

- **GIVEN** an authenticated user whose `role` is not `admin`
- **WHEN** the user calls any `/admin/...` endpoint (e.g. `GET /admin/technologies`)
- **THEN** `require_admin` raises `AuthorizationError` and the request is denied

#### Scenario: Admin is allowed

- **GIVEN** an authenticated user whose `role` is `admin`
- **WHEN** the user calls an `/admin/...` endpoint
- **THEN** the request is processed normally

### Requirement: Technology CRUD

The system SHALL let an admin create, list, read, update, and delete Technology records in the `technologies` table, auto-generating a unique `slug` from the name when none is supplied.

#### Scenario: Create a technology

- **GIVEN** a `TechnologyCreate` payload with a `name` and optional `slug`
- **WHEN** the admin calls `POST /admin/technologies`
- **THEN** the system creates a `technologies` row (unique slug derived from name/slug via `_unique_slug`) and returns it with HTTP 201

#### Scenario: Delete cascades to children

- **GIVEN** an existing technology id
- **WHEN** the admin calls `DELETE /admin/technologies/{tech_id}`
- **THEN** the technology and its frameworks/content are removed (ORM `cascade="all, delete-orphan"`) and HTTP 204 is returned
- **AND** an unknown id raises `ResourceNotFoundError`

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

### Requirement: Lesson ingestion by JSON paste

The system SHALL create a ContentItem lesson from a pasted JSON `source`, converting it to YAML for storage and initializing it as a draft.

#### Scenario: Create content from pasted JSON

- **GIVEN** an existing framework id and a `ContentCreate` payload with `title` and a JSON `source` (object or array)
- **WHEN** the admin calls `POST /admin/frameworks/{fw_id}/content`
- **THEN** the system runs `ingest_source`, stores the result as `content_format="yaml"` and `raw_content` (the YAML), sets `status=draft` and `generation_status=pending`, records `created_by`, assigns a slug unique within the framework, and returns the item with HTTP 201

### Requirement: Lesson ingestion by .json file upload

The system SHALL create a ContentItem lesson from an uploaded `.json` file (multipart form), applying the same JSON→YAML conversion, with an upload size guard.

#### Scenario: Create content from an uploaded file

- **GIVEN** an existing framework id and a multipart upload of a JSON file (optional `title`, `topic`, `level`, `summary`, `order_index` form fields)
- **WHEN** the admin calls `POST /admin/frameworks/{fw_id}/content/upload`
- **THEN** the system reads the bytes, converts them via `ingest_source` to stored YAML, defaults the title to the filename (sans extension) when omitted, and returns the created draft item with HTTP 201

#### Scenario: Oversized or empty upload is rejected

- **GIVEN** an uploaded file that is empty or larger than `MAX_UPLOAD_BYTES` (50 MB)
- **WHEN** the admin calls the upload endpoint
- **THEN** the system raises `ValidationError` and does not create a lesson

### Requirement: Source-to-YAML conversion is canonical

The system SHALL convert the ingested JSON source (parsed object/array, raw JSON string, or bytes) into a YAML document string and store YAML as the canonical `content_format`, rejecting unparseable input.

#### Scenario: JSON is stored as YAML

- **GIVEN** a JSON object, array, or JSON string source
- **WHEN** `ingest_source` runs during content creation
- **THEN** it returns `("yaml", raw_yaml)` where `raw_yaml` is `yaml.safe_dump(...)` of the parsed data (keys unsorted, unicode allowed) and that YAML is stored in `raw_content`

#### Scenario: Invalid JSON is rejected

- **GIVEN** a `source` string that is not valid JSON
- **WHEN** ingestion parses it
- **THEN** the system raises `ValidationError` describing the JSON decode error

### Requirement: Lesson listing, read, update, and delete

The system SHALL let an admin list a framework's lessons, read a single lesson (summary, full detail, or generation runs), update its editable fields, and delete it.

#### Scenario: List lessons for a framework

- **GIVEN** an existing framework id
- **WHEN** the admin calls `GET /admin/frameworks/{fw_id}/content`
- **THEN** the system returns the framework's lessons as `ContentSummaryOut` ordered by `order_index` then `title`

#### Scenario: Update editable lesson fields

- **GIVEN** an existing lesson id and a `ContentUpdate` payload
- **WHEN** the admin calls `PATCH /admin/content/{content_id}`
- **THEN** the system applies only the supplied fields (e.g. `title`, `topic`, `level`, `raw_content`, `status`) and returns the updated item; an unknown id raises `ResourceNotFoundError`

### Requirement: Draft-to-published lifecycle

The system SHALL keep a newly ingested lesson in `draft` status and publish it (set `status=published`) only after it has been AI-generated, so that only vetted content becomes visible to learners.

#### Scenario: Publish a generated lesson

- **GIVEN** a lesson whose `generation_status` is `generated` (or that has `optimized_content`)
- **WHEN** the admin calls `POST /admin/content/{content_id}/publish`
- **THEN** the system sets `status=published` and returns the item

#### Scenario: Publishing an ungenerated lesson is blocked

- **GIVEN** a lesson whose `generation_status` is not `generated` and that has no `optimized_content`
- **WHEN** the admin calls `POST /admin/content/{content_id}/publish`
- **THEN** the system raises `ValidationError` ("Generate the lesson before publishing") and the lesson stays a draft

### Requirement: Review-run admin endpoints

The system SHALL expose, under the existing admin-content API surface and restricted to admin
users via `require_admin`: `GET /admin/content/{content_id}/review-runs` (list review runs for a
lesson, newest first), `PATCH /admin/content/{content_id}/review-runs/{id}` (update a run's
`status`, mirroring the existing `IssueReport` status-update pattern), and
`POST /admin/content/{content_id}/review-runs` (manually compute and persist a review run for a
lesson, for use when generation skipped or failed review).

#### Scenario: Non-admin cannot access review-run endpoints

- **GIVEN** an authenticated user whose `role` is not `admin`
- **WHEN** the user calls any `/admin/content/{content_id}/review-runs` endpoint
- **THEN** `require_admin` raises `AuthorizationError` and the request is denied

#### Scenario: Admin updates a finding's status

- **GIVEN** an existing `LessonReviewRun` with `status="open"`
- **WHEN** an admin calls `PATCH /admin/content/{content_id}/review-runs/{id}` with
  `status="dismissed"`
- **THEN** the run's `status` is updated to `dismissed` and subsequent list calls reflect it

### Requirement: Technology classify-before-create endpoint

The system SHALL expose `POST /admin/technologies/classify`, restricted to admin users via
`require_admin`, accepting a candidate Technology name and description and returning a
taxonomy classification (per the `taxonomy-classification` capability) without creating any
Technology row. The existing `POST /admin/technologies` create endpoint SHALL be unchanged.

#### Scenario: Classify does not create a Technology row

- **GIVEN** an admin calls `POST /admin/technologies/classify` with name "FastAPI"
- **WHEN** the classification completes
- **THEN** a suggestion is returned and no row is inserted into `technologies`

#### Scenario: Non-admin cannot access the classify endpoint

- **GIVEN** an authenticated user whose `role` is not `admin`
- **WHEN** the user calls `POST /admin/technologies/classify`
- **THEN** `require_admin` raises `AuthorizationError` and the request is denied
