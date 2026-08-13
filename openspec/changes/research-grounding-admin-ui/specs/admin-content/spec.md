## ADDED Requirements

### Requirement: Add Lesson from the Learning Path lesson outline

The admin Learning Path lesson outline SHALL offer a direct create-lesson action. Creation SHALL NOT
require generating a syllabus or opening the setup drawer's ingest form, which are the only two
paths that exist today and neither of which reads as "add one lesson here".

The action SHALL collect at minimum a title, and SHALL accept an objective/topic and a level,
creating the lesson as a draft through `POST /admin/frameworks/{fw_id}/content` with the existing
draft-first lifecycle unchanged.

#### Scenario: Admin adds a lesson to a path

- **WHEN** an admin invokes Add Lesson from a Learning Path's lesson outline and submits a title
- **THEN** a draft lesson is created on that path and appears in the outline
- **AND** its status is `draft` and its generation status is `pending`

#### Scenario: Add Lesson on an empty path

- **WHEN** an admin invokes Add Lesson on a path with no lessons
- **THEN** the lesson is created as the first entry in the outline

#### Scenario: Creation failure leaves the outline unchanged

- **WHEN** the create request fails
- **THEN** the error is surfaced and no placeholder lesson is left in the outline

### Requirement: A lesson can be inserted between two existing lessons

The lesson outline SHALL allow inserting a new lesson at a chosen position, including between two
adjacent existing lessons, and SHALL NOT require regenerating the syllabus to correct ordering.

Insertion SHALL produce a contiguous, unambiguous ordering: the new lesson takes the target
position and every subsequent lesson's `order_index` is shifted, using the existing
`PATCH /admin/frameworks/{fw_id}/content/reorder` endpoint so ordering stays owned by one code path
rather than being recomputed in two places.

#### Scenario: Insert between two lessons

- **WHEN** an admin inserts a new lesson into the gap between lesson 1 and lesson 2
- **THEN** the new lesson occupies position 2
- **AND** the previously-second lesson and every lesson after it shift down by one
- **AND** the resulting order indexes are contiguous with no duplicates

#### Scenario: Insert at the end

- **WHEN** an admin adds a lesson without choosing a gap
- **THEN** the lesson is appended after the last existing lesson and no existing lesson's position
  changes

#### Scenario: Ordering persists across reload

- **WHEN** an admin inserts a lesson and reloads the Learning Path
- **THEN** the outline renders the same order that was displayed immediately after insertion

#### Scenario: Reorder failure is reported, not silently accepted

- **WHEN** the lesson is created but the follow-up reorder fails
- **THEN** the failure is surfaced to the admin rather than leaving the outline silently displaying
  an order the server does not hold
