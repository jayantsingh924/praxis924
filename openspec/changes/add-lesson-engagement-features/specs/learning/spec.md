## ADDED Requirements

### Requirement: Lesson viewer offers notes, like/bookmark, discussion, and issue-report affordances
The system SHALL, within the authenticated lesson viewer at `/learn/lessons/[lessonId]`, surface: a notes panel for creating/viewing the learner's own notes on the lesson (optionally per-section); a like and bookmark control in the sticky action bar alongside the existing Share/Focus controls; a discussion section below Sources for reading and posting comments; and a "Suggest an edit" affordance per section for submitting a content issue report. All four SHALL be hidden for guests (no token), consistent with the existing tutor/practice gating.

#### Scenario: Logged-in learner sees engagement controls
- **GIVEN** an authenticated learner viewing a published lesson
- **WHEN** the lesson viewer renders
- **THEN** the sticky action bar shows like and bookmark controls reflecting `GET /engagement/lessons/{lesson_id}/state`, a notes panel is available, a discussion section is rendered below Sources, and each section offers a "Suggest an edit" action

#### Scenario: Guest does not see engagement affordances
- **GIVEN** an unauthenticated visitor viewing a published lesson (no token)
- **WHEN** the lesson viewer renders
- **THEN** notes, like/bookmark, discussion posting, and "Suggest an edit" are not shown (read-only discussion viewing may still be shown, matching the existing guest-browsing model for published content)
