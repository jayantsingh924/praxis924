# Learning Experience Specification

## Purpose
This domain governs the learner-facing curriculum experience: browsing the published content library (Technology → Framework → lessons), reading a generated lesson in a focused viewer that renders its four Markdown sections, navigating a framework's lessons via a chapter rail and a vertical timeline roadmap, and surfacing each lesson's RAG source citations. It exposes only *published* content (guests included) and defers practice, tutor, challenge, and progress behavior to their own specs.
## Requirements
### Requirement: Only published, active content is exposed to learners
The system SHALL serve learner-facing content through `GET /api/v1/content/*` such that only `is_active` technologies/frameworks and `ContentStatus.published` lessons are returned, raising `ResourceNotFoundError` for anything unpublished, inactive, or missing.

#### Scenario: Framework lesson list returns only published lessons
- **GIVEN** a framework that is `is_active` and contains a mix of `draft` and `published` lessons
- **WHEN** a client calls `GET /api/v1/content/frameworks/{fw_id}/items`
- **THEN** `content_repository.list_content(db, fw_id, status=ContentStatus.published)` returns only the published lessons (ordered by `order_index`, then `title`), and an inactive/missing framework raises `ResourceNotFoundError` ("Framework not found")

#### Scenario: Fetching an unpublished lesson is rejected
- **GIVEN** a lesson whose `status` is not `published` (or a nonexistent id)
- **WHEN** a client calls `GET /api/v1/content/items/{content_id}`
- **THEN** the endpoint raises `ResourceNotFoundError` ("Content not found") instead of returning the lesson

### Requirement: Guests and learners can browse the content library
The system SHALL let anyone (no authentication required, via `get_optional_user`) browse the curriculum hierarchy through `GET /content/technologies`, `GET /content/technologies/{tech_slug}/frameworks`, and `GET /content/frameworks/{fw_id}/items`, backing the frontend routes `/learn`, `/learn/technologies/[techSlug]`, and `/learn/frameworks/[fwId]`.

#### Scenario: Guest opens the library home
- **GIVEN** an unauthenticated visitor on `/learn`
- **WHEN** the page loads and calls `contentService.listTechnologies()` (`GET /content/technologies`)
- **THEN** active technologies are listed as cards (ordered by `order_index`, then `name`), a "Browsing as guest" banner is shown, and selecting a card navigates to `/learn/technologies/{slug}`

#### Scenario: Drilling into a technology lists its frameworks
- **GIVEN** an active technology slug
- **WHEN** the client calls `GET /content/technologies/{tech_slug}/frameworks`
- **THEN** its active frameworks are returned; an unknown or inactive slug raises `ResourceNotFoundError` ("Technology not found")

### Requirement: Per-framework vertical timeline roadmap
The system SHALL present a framework's published lessons as a vertical timeline at `/learn/frameworks/[fwId]`, ordered basics → advanced (by `level` order `basic < intermediate < advanced`, then `order_index`), marking lessons the learner has completed.

#### Scenario: Lessons render in a completion-aware timeline
- **GIVEN** a framework with published lessons at varying levels
- **WHEN** the page loads `contentService.listLessons(fwId)` and `progressService.completedLessonIds()`
- **THEN** lessons appear as numbered timeline nodes sorted by level then `order_index`, each completed lesson shows a check mark instead of its number, and clicking a card navigates to `/learn/lessons/{id}`

#### Scenario: Empty framework
- **GIVEN** a framework with no published lessons
- **WHEN** the timeline page loads
- **THEN** it shows a "No published lessons here yet." empty state rather than a timeline

### Requirement: Focused lesson viewer renders the four Markdown sections
The system SHALL render a published lesson at `/learn/lessons/[lessonId]` from `GET /content/items/{content_id}` (a `ContentLearnerOut` carrying `sections`, `exercises`, and `citations`), displaying the lesson header (level badge, topic, title, summary) and each `LessonSection` in order as Markdown with its `SECTION_LABELS` heading, plus a collapsible chapter rail and a focus (fullscreen) reading mode.

#### Scenario: Sections render in order as Markdown
- **GIVEN** a published lesson with its four sections (`main_explanation`, `practical_explanation`, `key_principles`, `summary`)
- **WHEN** the viewer loads the lesson
- **THEN** each section is rendered in `order_index` order through the `Markdown` component under its human label, and the header shows the level badge, optional topic, gradient title, and summary

#### Scenario: Chapter rail lists sibling lessons grouped by level
- **GIVEN** the lesson's `framework_id`
- **WHEN** the `LessonChapters` rail loads `contentService.listLessons(framework_id)`
- **THEN** it lists every published lesson in the framework grouped basics → advanced, highlights the current lesson (`aria-current="page"`), marks completed lessons with a check, and links each to `/learn/lessons/{id}` for client-side navigation

### Requirement: Practice, tutor, and share affordances gated by auth
The system SHALL, within the lesson viewer, offer a "Practice this lesson" callout linking authenticated learners to the dedicated workspace `/practice/{lessonId}` (showing the exercise count) while prompting guests to `/register`, and SHALL render the lesson-anchored AI tutor drawer and progress-tracked practice only for logged-in users.

#### Scenario: Logged-in learner opens practice
- **GIVEN** an authenticated learner viewing a lesson with N exercises
- **WHEN** they view the Practice callout
- **THEN** it reports "{N} interactive exercises" plus an AI-graded coding challenge and links to `/practice/{lessonId}`, and the AI tutor drawer (`LessonTutor`) is mounted

#### Scenario: Guest is prompted to sign up
- **GIVEN** an unauthenticated visitor viewing a lesson (no token)
- **WHEN** they view the Practice callout
- **THEN** it shows a "Sign up to practice" link to `/register`, and the tutor drawer is not rendered

### Requirement: Lesson source/citation display
The system SHALL, when a published lesson carries RAG `citations`, render a closing "Sources" section listing each citation's `source_name` and `snippet` (truncated beyond 220 chars with a Show more/less toggle), showing a relevance percentage only for semantic matches (`method == "vector"` with a numeric `score`).

#### Scenario: Vector-grounded citation shows a relevance badge
- **GIVEN** a citation with `method == "vector"` and a numeric `score`
- **WHEN** the Sources section renders it
- **THEN** it displays the source name, the (optionally truncated) snippet, and a `{round(score*100)}% match` badge

#### Scenario: Lesson without citations hides the Sources section
- **GIVEN** a published lesson whose `citations` list is empty
- **WHEN** the viewer renders (outside focus mode)
- **THEN** no Sources section is shown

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

