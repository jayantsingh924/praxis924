# content-issue-reports Specification

## Purpose
TBD - created by archiving change add-lesson-engagement-features. Update Purpose after archive.
## Requirements
### Requirement: Learner can flag a lesson or section as having a content issue
The system SHALL let an authenticated learner submit a content issue report via `POST /api/v1/engagement/lessons/{lesson_id}/report-issue`, capturing a required `reason` (one of `incorrect`, `outdated`, `unclear`, `other`), an optional free-text `note`, and an optional `section_id` (validated to belong to the lesson when supplied), persisted as a `content_issue_reports` row with `status = open`.

#### Scenario: Reporting an issue on a specific section
- **GIVEN** a learner reading a lesson section they believe is outdated
- **WHEN** they POST `{ "reason": "outdated", "note": "...", "section_id": "<section id>" }` to `/engagement/lessons/{lesson_id}/report-issue`
- **THEN** a `content_issue_reports` row is created with `status = open` and the given `section_id`

#### Scenario: Reporting an issue on the whole lesson
- **GIVEN** a learner who does not want to attribute the issue to one section
- **WHEN** they POST `{ "reason": "incorrect", "note": "..." }` without `section_id`
- **THEN** the report is created with `section_id = null`

#### Scenario: Invalid section is rejected
- **GIVEN** a `section_id` that does not belong to the target lesson
- **WHEN** a learner submits a report with it
- **THEN** the system raises `ValidationError` and creates no row

### Requirement: Admin review queue for content issue reports
The system SHALL expose `GET /api/v1/admin/content/{content_id}/issue-reports` (admin-only) listing that lesson's reports (default: `open` only, with a query param to include resolved/dismissed), and SHALL let an admin transition a report's `status` to `resolved` or `dismissed` via `PATCH /api/v1/admin/content/issue-reports/{report_id}`.

#### Scenario: Admin lists open issue reports for a lesson
- **GIVEN** a lesson with two open reports and one previously dismissed report
- **WHEN** an admin calls `GET /admin/content/{content_id}/issue-reports`
- **THEN** only the two open reports are returned by default

#### Scenario: Admin resolves a report
- **GIVEN** an open report
- **WHEN** an admin calls `PATCH /admin/content/issue-reports/{report_id}` with `{ "status": "resolved" }`
- **THEN** the report's `status` becomes `resolved`; this SHALL NOT itself trigger lesson regeneration — resolving is a manual record-keeping action, and any regeneration remains a separate, explicit admin action via the existing fill-gaps flow

#### Scenario: Non-admin cannot access the review queue
- **GIVEN** an authenticated non-admin user
- **WHEN** they call `GET /admin/content/{content_id}/issue-reports` or the PATCH endpoint
- **THEN** `require_admin` raises `AuthorizationError`

