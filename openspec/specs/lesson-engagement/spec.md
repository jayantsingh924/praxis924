# lesson-engagement Specification

## Purpose
TBD - created by archiving change add-lesson-engagement-features. Update Purpose after archive.
## Requirements
### Requirement: Learner can like a lesson
The system SHALL let an authenticated learner toggle a like on a lesson via `POST /api/v1/engagement/lessons/{lesson_id}/like`, persisting one `lesson_likes` row per `(user_id, content_id)` (created on first like, deleted on unlike), and SHALL return the lesson's total like count and the caller's current liked state.

#### Scenario: Liking a lesson for the first time
- **GIVEN** a learner who has not liked a lesson
- **WHEN** they POST to `/engagement/lessons/{lesson_id}/like`
- **THEN** a `lesson_likes` row is created for `(user_id, content_id)`, and the response returns `{ "liked": true, "like_count": N }`

#### Scenario: Toggling off an existing like
- **GIVEN** a learner who has already liked a lesson
- **WHEN** they POST to the same endpoint again
- **THEN** their `lesson_likes` row is deleted, and the response returns `{ "liked": false, "like_count": N-1 }`

### Requirement: Learner can bookmark a lesson for later
The system SHALL let an authenticated learner toggle a bookmark on a lesson via `POST /api/v1/engagement/lessons/{lesson_id}/bookmark`, persisting one `lesson_bookmarks` row per `(user_id, content_id)`.

#### Scenario: Bookmarking a lesson
- **GIVEN** a learner who has not bookmarked a lesson
- **WHEN** they POST to `/engagement/lessons/{lesson_id}/bookmark`
- **THEN** a `lesson_bookmarks` row is created, and the response returns `{ "bookmarked": true }`

#### Scenario: Removing a bookmark
- **GIVEN** a learner who has bookmarked a lesson
- **WHEN** they POST to the same endpoint again
- **THEN** the bookmark row is deleted, and the response returns `{ "bookmarked": false }`

### Requirement: Saved lessons list
The system SHALL expose `GET /api/v1/engagement/lessons/saved` returning the authenticated learner's bookmarked lessons (as `ContentSummaryOut`-shaped entries), ordered by bookmark creation time descending.

#### Scenario: Viewing saved lessons
- **GIVEN** a learner has bookmarked two lessons
- **WHEN** they call `GET /engagement/lessons/saved`
- **THEN** both lessons are returned ordered most-recently-bookmarked first

#### Scenario: No saved lessons
- **GIVEN** a learner has not bookmarked any lesson
- **WHEN** they call `GET /engagement/lessons/saved`
- **THEN** an empty list is returned

### Requirement: Like/bookmark state is included when viewing a lesson
The system SHALL let the frontend determine a lesson's like count and the caller's like/bookmark state via `GET /api/v1/engagement/lessons/{lesson_id}/state`, without requiring separate calls per toggle control.

#### Scenario: Fetching engagement state for a lesson
- **GIVEN** an authenticated learner who has liked but not bookmarked a lesson
- **WHEN** they call `GET /engagement/lessons/{lesson_id}/state`
- **THEN** the response is `{ "liked": true, "bookmarked": false, "like_count": N }`

