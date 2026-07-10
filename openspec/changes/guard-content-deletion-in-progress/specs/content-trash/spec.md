## ADDED Requirements

### Requirement: Admin can list trashed content

The system SHALL expose `GET /admin/trash` (admin-only, `require_admin`) returning every soft-deleted Technology, Framework, and ContentItem (i.e. `deleted_at IS NOT NULL`), each annotated with its kind (`technology` | `framework` | `content`), name/title, `deleted_at` timestamp, and days remaining before automatic purge (`TRASH_RETENTION_DAYS - days since deleted_at`).

#### Scenario: Listing trashed items across kinds

- **GIVEN** a soft-deleted technology, a soft-deleted framework, and a soft-deleted lesson
- **WHEN** an admin calls `GET /admin/trash`
- **THEN** all three appear in the response, each with its kind, `deleted_at`, and remaining days before purge

#### Scenario: Non-admin cannot view trash

- **GIVEN** an authenticated non-admin user
- **WHEN** they call `GET /admin/trash`
- **THEN** `require_admin` raises `AuthorizationError`

### Requirement: Admin can restore a trashed item

The system SHALL expose `POST /admin/trash/{kind}/{id}/restore` letting an admin clear `deleted_at` on the named item and on every descendant that was soft-deleted as part of the same deletion (i.e. sharing the same `deleted_at` timestamp, within a small tolerance), leaving independently-trashed descendants untouched.

#### Scenario: Restoring a technology restores its cascaded descendants

- **GIVEN** a technology soft-deleted together with all of its frameworks and lessons in one delete action
- **WHEN** an admin calls `POST /admin/trash/technology/{id}/restore`
- **THEN** the technology, its frameworks, and its lessons all have `deleted_at` cleared, and the technology (with its frameworks/lessons) reappears in normal admin and learner listings

#### Scenario: Restoring a technology does not resurrect an independently-trashed framework

- **GIVEN** a technology soft-deleted at time T1, and one of its frameworks that was already soft-deleted independently at an earlier time T0
- **WHEN** an admin calls `POST /admin/trash/technology/{id}/restore`
- **THEN** the technology's `deleted_at` is cleared, but the framework soft-deleted at T0 remains in trash

#### Scenario: Restoring an unknown or non-trashed item is rejected

- **GIVEN** an id that either doesn't exist or isn't currently soft-deleted
- **WHEN** an admin calls the restore endpoint for it
- **THEN** the system raises `ResourceNotFoundError`

### Requirement: Admin can permanently purge a trashed item immediately

The system SHALL expose `DELETE /admin/trash/{kind}/{id}` letting an admin permanently hard-delete a soft-deleted item (and its cascaded descendants) immediately, without waiting for the retention window.

#### Scenario: Permanently deleting a trashed lesson

- **GIVEN** a soft-deleted lesson
- **WHEN** an admin calls `DELETE /admin/trash/content/{id}`
- **THEN** the lesson row (and its sections/exercises/citations/generation-runs, via existing cascade) is permanently removed and cannot be restored

#### Scenario: Purging an item that is not trashed is rejected

- **GIVEN** an item whose `deleted_at` is `NULL`
- **WHEN** an admin calls `DELETE /admin/trash/{kind}/{id}` for it
- **THEN** the system raises `ValidationError` rather than permanently deleting live content

### Requirement: Automatic retention-window purge at startup

The system SHALL, during backend startup (FastAPI lifespan, alongside the existing orphaned-dataset recovery), permanently hard-delete any Technology/Framework/ContentItem whose `deleted_at` is older than `settings.TRASH_RETENTION_DAYS` (default 30 days), cascading via the existing ORM/DB delete cascade.

#### Scenario: Startup purges expired trash

- **GIVEN** a lesson soft-deleted 31 days ago (`TRASH_RETENTION_DAYS = 30`)
- **WHEN** the backend starts up
- **THEN** the lesson (and its cascaded children) is permanently removed before the app begins serving requests

#### Scenario: Startup leaves recent trash untouched

- **GIVEN** a lesson soft-deleted 5 days ago
- **WHEN** the backend starts up
- **THEN** the lesson remains soft-deleted (recoverable) and is not purged
