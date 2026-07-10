## MODIFIED Requirements

### Requirement: Only published, active content is exposed to learners

The system SHALL serve learner-facing content through `GET /api/v1/content/*` such that only `is_active` technologies/frameworks, `ContentStatus.published` lessons, and rows with `deleted_at IS NULL` (i.e. not soft-deleted/trashed) are returned, raising `ResourceNotFoundError` for anything unpublished, inactive, soft-deleted, or missing.

#### Scenario: Framework lesson list returns only published lessons

- **GIVEN** a framework that is `is_active` and contains a mix of `draft` and `published` lessons
- **WHEN** a client calls `GET /api/v1/content/frameworks/{fw_id}/items`
- **THEN** `content_repository.list_content(db, fw_id, status=ContentStatus.published)` returns only the published, non-soft-deleted lessons (ordered by `order_index`, then `title`), and an inactive/missing framework raises `ResourceNotFoundError` ("Framework not found")

#### Scenario: Fetching an unpublished lesson is rejected

- **GIVEN** a lesson whose `status` is not `published` (or a nonexistent id)
- **WHEN** a client calls `GET /api/v1/content/items/{content_id}`
- **THEN** the endpoint raises `ResourceNotFoundError` ("Content not found") instead of returning the lesson

#### Scenario: A soft-deleted (trashed) lesson is invisible to learners

- **GIVEN** a previously-published lesson that an admin has soft-deleted (`deleted_at` set)
- **WHEN** a learner calls `GET /api/v1/content/items/{content_id}` for it, or lists its framework's lessons
- **THEN** the lesson raises `ResourceNotFoundError` / is absent from the list, identically to how a hard-deleted lesson would behave — restoring it from Trash makes it visible again (subject to its `published` status)
