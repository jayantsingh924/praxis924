## ADDED Requirements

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
