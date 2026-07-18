# lesson-discussions Specification

## Purpose
TBD - created by archiving change add-lesson-engagement-features. Update Purpose after archive.
## Requirements
### Requirement: Learner can start and reply to a lesson discussion thread
The system SHALL let an authenticated learner post a top-level comment on a lesson via `POST /api/v1/engagement/lessons/{lesson_id}/comments` and reply to an existing top-level comment via the same endpoint with a `parent_id`, storing each as a `discussion_comments` row with the author, content, optional `parent_id`, and creation timestamp. Replies are single-level: a comment whose `parent_id` itself has a non-null `parent_id` SHALL be rejected with `ValidationError`.

#### Scenario: Posting a top-level comment
- **GIVEN** an authenticated learner viewing a lesson
- **WHEN** they POST `{ "content": "..." }` (no `parent_id`) to `/engagement/lessons/{lesson_id}/comments`
- **THEN** a `discussion_comments` row is created with `parent_id = null` and returned

#### Scenario: Replying to a top-level comment
- **GIVEN** an existing top-level comment on a lesson
- **WHEN** a learner POSTs `{ "content": "...", "parent_id": "<top-level comment id>" }`
- **THEN** a reply row is created referencing that comment

#### Scenario: Replying to a reply is rejected
- **GIVEN** a comment that is itself a reply (non-null `parent_id`)
- **WHEN** a learner attempts to POST a comment with that reply's id as `parent_id`
- **THEN** the system raises `ValidationError` and creates nothing

### Requirement: Discussion listing hides admin-hidden comments from learners
The system SHALL expose `GET /api/v1/engagement/lessons/{lesson_id}/comments` returning top-level comments (oldest or newest first, consistently ordered) each with its replies nested, excluding any comment where `is_hidden = true`, for non-admin callers.

#### Scenario: Listing a lesson's discussion
- **GIVEN** a lesson with two top-level comments, one of which has a reply
- **WHEN** a learner calls `GET /engagement/lessons/{lesson_id}/comments`
- **THEN** both top-level comments are returned, the one with a reply includes it nested, and any `is_hidden` comment is omitted

### Requirement: Learner can report a comment
The system SHALL let an authenticated learner report a comment via `POST /api/v1/engagement/comments/{comment_id}/report` with a required `reason`, persisting a `discussion_reports` row (one per `(user_id, comment_id)`; a repeat report from the same user is a no-op rather than a duplicate row).

#### Scenario: Reporting a comment
- **GIVEN** a comment a learner finds abusive
- **WHEN** they POST `{ "reason": "..." }` to `/engagement/comments/{comment_id}/report`
- **THEN** a `discussion_reports` row is created for `(user_id, comment_id)`

#### Scenario: Reporting the same comment twice is idempotent
- **GIVEN** a learner has already reported a comment
- **WHEN** they report it again
- **THEN** no second `discussion_reports` row is created and the endpoint still returns success

### Requirement: Admin moderation queue and actions
The system SHALL expose `GET /api/v1/admin/discussions/reports` (admin-only, `require_admin`) listing comments with at least one open report, each with its report count and reasons, and SHALL let an admin hide (`POST /api/v1/admin/discussions/comments/{comment_id}/hide`) or permanently delete (`DELETE /api/v1/admin/discussions/comments/{comment_id}`) a comment. Hiding sets `is_hidden = true` (reversible via a corresponding unhide action) rather than deleting data.

#### Scenario: Admin views the report queue
- **GIVEN** three comments with open reports and one comment with none
- **WHEN** an admin calls `GET /admin/discussions/reports`
- **THEN** only the three reported comments are returned, each with its report count

#### Scenario: Admin hides a reported comment
- **GIVEN** a reported comment
- **WHEN** an admin calls `POST /admin/discussions/comments/{comment_id}/hide`
- **THEN** `is_hidden` becomes true and the comment is excluded from learner-facing listings, while the row itself is retained

#### Scenario: Non-admin cannot access moderation routes
- **GIVEN** an authenticated non-admin user
- **WHEN** they call any `/admin/discussions/...` route
- **THEN** `require_admin` raises `AuthorizationError`

