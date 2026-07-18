# lesson-notes Specification

## Purpose
TBD - created by archiving change add-lesson-engagement-features. Update Purpose after archive.
## Requirements
### Requirement: Learner can create, edit, and delete personal lesson notes
The system SHALL let an authenticated learner create a free-text note attached to a lesson via `POST /api/v1/engagement/lessons/{lesson_id}/notes`, optionally anchored to one of that lesson's sections via a `section_id`, and SHALL let the author edit (`PATCH /api/v1/engagement/notes/{note_id}`) or delete (`DELETE /api/v1/engagement/notes/{note_id}`) only their own notes.

#### Scenario: Creating a whole-lesson note
- **GIVEN** an authenticated learner viewing a published lesson
- **WHEN** they POST `{ "content": "..." }` (no `section_id`) to `/engagement/lessons/{lesson_id}/notes`
- **THEN** a `lesson_notes` row is created with `user_id`, `content_id = lesson_id`, `section_id = null`, and the current UTC timestamp, and the note is returned

#### Scenario: Creating a section-anchored note
- **GIVEN** an authenticated learner viewing a lesson section
- **WHEN** they POST `{ "content": "...", "section_id": "<id of a section belonging to this lesson>" }`
- **THEN** the note is created with that `section_id`; supplying a `section_id` that does not belong to the lesson raises `ValidationError`

#### Scenario: A learner cannot edit or delete another learner's note
- **GIVEN** a note authored by learner A
- **WHEN** learner B calls `PATCH` or `DELETE` on that note's id
- **THEN** the system raises `AuthorizationError` and the note is unchanged

### Requirement: Learner can list their notes, per-lesson or across all lessons
The system SHALL expose `GET /api/v1/engagement/lessons/{lesson_id}/notes` (notes for one lesson, author-scoped) and `GET /api/v1/engagement/notes` (all of the caller's notes across lessons, each including lesson title and, if anchored, section label) ordered newest first.

#### Scenario: Listing notes for one lesson
- **GIVEN** a learner with two notes on a lesson (one whole-lesson, one section-anchored)
- **WHEN** they call `GET /engagement/lessons/{lesson_id}/notes`
- **THEN** both notes are returned ordered by `created_at` descending, each carrying its `section_id` (or null)

#### Scenario: "My Notes" lists notes across lessons
- **GIVEN** a learner with notes on three different lessons
- **WHEN** they call `GET /engagement/notes`
- **THEN** all of their notes are returned across lessons, each annotated with its lesson's title (and section label when anchored), newest first

### Requirement: Notes are private to their author
The system SHALL never return a learner's notes to another learner or expose them via any admin or public endpoint; notes are visible only to the authenticated author.

#### Scenario: Another learner cannot list someone else's notes
- **GIVEN** learner A has notes on a lesson
- **WHEN** learner B calls `GET /engagement/lessons/{lesson_id}/notes`
- **THEN** the response contains only learner B's own notes for that lesson (empty if B has none), never A's

