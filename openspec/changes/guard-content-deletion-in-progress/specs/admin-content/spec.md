## MODIFIED Requirements

### Requirement: Technology CRUD

The system SHALL let an admin create, list, read, update, and delete Technology records in the `technologies` table, auto-generating a unique `slug` from the name when none is supplied. Deletion SHALL be refused while any lesson under any of its frameworks has `generation_status == generating`, or any dataset under any of its frameworks has `status == indexing`. Otherwise, deletion SHALL be a **soft delete**: it stamps `deleted_at` on the technology and recursively on every framework and lesson beneath it, rather than removing rows. Non-trash list/read endpoints (`GET /admin/technologies`, etc.) SHALL exclude soft-deleted technologies.

#### Scenario: Create a technology

- **GIVEN** a `TechnologyCreate` payload with a `name` and optional `slug`
- **WHEN** the admin calls `POST /admin/technologies`
- **THEN** the system creates a `technologies` row (unique slug derived from name/slug via `_unique_slug`) and returns it with HTTP 201

#### Scenario: Delete soft-deletes the technology and its descendants

- **GIVEN** an existing technology id with no in-progress generation or indexing underneath it
- **WHEN** the admin calls `DELETE /admin/technologies/{tech_id}`
- **THEN** the technology and every framework/lesson beneath it have `deleted_at` stamped with the current UTC time (no rows are removed), and HTTP 204 is returned
- **AND** an unknown or already-deleted id raises `ResourceNotFoundError`

#### Scenario: Delete blocked while a descendant lesson is generating

- **GIVEN** a technology with at least one lesson (under any of its frameworks) whose `generation_status == generating`
- **WHEN** the admin calls `DELETE /admin/technologies/{tech_id}`
- **THEN** the system raises `ValidationError` and does not soft-delete the technology or any of its descendants

#### Scenario: Delete blocked while a descendant dataset is indexing

- **GIVEN** a technology with at least one dataset (under any of its frameworks) whose `status == indexing`
- **WHEN** the admin calls `DELETE /admin/technologies/{tech_id}`
- **THEN** the system raises `ValidationError` and does not soft-delete the technology or any of its descendants

#### Scenario: Soft-deleted technology is excluded from listings

- **GIVEN** a soft-deleted technology
- **WHEN** an admin calls `GET /admin/technologies` (or a learner calls `GET /content/technologies`)
- **THEN** the soft-deleted technology does not appear in the results

### Requirement: Framework CRUD under a technology

The system SHALL let an admin create, list, read, update, and delete Framework records in the `frameworks` table scoped to a parent technology, enforcing a slug unique per `(technology_id, slug)`. Deletion SHALL be refused while any of the framework's lessons has `generation_status == generating`, or any of its datasets has `status == indexing`. Otherwise, deletion SHALL be a soft delete, stamping `deleted_at` on the framework and recursively on every lesson beneath it.

#### Scenario: Create a framework under a technology

- **GIVEN** an existing technology id and a `FrameworkCreate` payload
- **WHEN** the admin calls `POST /admin/technologies/{tech_id}/frameworks`
- **THEN** the system verifies the technology exists, creates a `frameworks` row with a slug unique within that technology, and returns it with HTTP 201

#### Scenario: List frameworks for a technology

- **GIVEN** an existing technology id
- **WHEN** the admin calls `GET /admin/technologies/{tech_id}/frameworks`
- **THEN** the system returns that technology's non-soft-deleted frameworks ordered by `order_index` then `name`

#### Scenario: Delete blocked while a framework's lesson is generating or its dataset is indexing

- **GIVEN** a framework with a lesson whose `generation_status == generating`, or a dataset whose `status == indexing`
- **WHEN** the admin calls `DELETE /admin/frameworks/{fw_id}`
- **THEN** the system raises `ValidationError` and does not soft-delete the framework or any of its descendants

#### Scenario: Delete soft-deletes the framework and its lessons

- **GIVEN** a framework with no in-progress generation or indexing
- **WHEN** the admin calls `DELETE /admin/frameworks/{fw_id}`
- **THEN** the framework and every lesson beneath it have `deleted_at` stamped, and HTTP 204 is returned

### Requirement: Lesson listing, read, update, and delete

The system SHALL let an admin list a framework's lessons, read a single lesson (summary, full detail, or generation runs), update its editable fields, and delete it. Deletion SHALL be refused while the lesson's own `generation_status == generating`. Otherwise, deletion SHALL be a soft delete, stamping `deleted_at` on the lesson without removing its sections/exercises/citations/generation-run rows.

#### Scenario: List lessons for a framework

- **GIVEN** an existing framework id
- **WHEN** the admin calls `GET /admin/frameworks/{fw_id}/content`
- **THEN** the system returns the framework's non-soft-deleted lessons as `ContentSummaryOut` ordered by `order_index` then `title`

#### Scenario: Update editable lesson fields

- **GIVEN** an existing lesson id and a `ContentUpdate` payload
- **WHEN** the admin calls `PATCH /admin/content/{content_id}`
- **THEN** the system applies only the supplied fields (e.g. `title`, `topic`, `level`, `raw_content`, `status`) and returns the updated item; an unknown id raises `ResourceNotFoundError`

#### Scenario: Delete blocked while the lesson is generating

- **GIVEN** a lesson whose `generation_status == generating`
- **WHEN** the admin calls `DELETE /admin/content/{content_id}`
- **THEN** the system raises `ValidationError` and does not soft-delete the lesson

#### Scenario: Delete soft-deletes the lesson

- **GIVEN** a lesson whose `generation_status` is `pending`, `generated`, or `failed`
- **WHEN** the admin calls `DELETE /admin/content/{content_id}`
- **THEN** the lesson's `deleted_at` is stamped with the current UTC time, its rows (sections/exercises/citations) are left intact, and HTTP 204 is returned
- **AND** the lesson immediately stops appearing in any learner-facing or non-trash admin listing
