# Lesson Authoring Workspace Specification

## Purpose

The admin lesson-detail page (`/admin/content/[contentId]`) is where an author
turns an AI-generated lesson into a publishable one. This capability defines the
page's information architecture — which controls are primary, which are disclosed,
and how the author moves a lesson from creation through improvement and
verification to publish — so the default view stays focused on authoring while all
power-user and debugging controls remain reachable. It composes existing backend
endpoints (admin-content CRUD/lifecycle/revise, lesson-quality-review, challenges);
it does not change their contracts.

## ADDED Requirements

### Requirement: Default view prioritizes authoring over operation

The system SHALL present the lesson-detail page so that the controls needed to
read and improve lesson content are primary, and controls that exist for debugging
or AI-pipeline operation are disclosed behind progressive-disclosure affordances
rather than shown by default. No existing capability SHALL be removed — every
control remains reachable within the page.

#### Scenario: Debugging surfaces are not shown by default

- **WHEN** an admin opens a generated lesson's detail page for the first time
- **THEN** the raw source (YAML) and the generation Run History are not rendered
  inline by default
- **AND** both remain reachable via an Advanced/Details disclosure on the same page

#### Scenario: Authoring surfaces remain primary

- **WHEN** an admin opens a generated lesson's detail page
- **THEN** the lesson sections and their edit / AI-improve controls are visible
  without opening any disclosure

### Requirement: Regenerate is a guarded destructive action

The system SHALL require explicit confirmation before regenerating a lesson,
because regeneration deletes all existing sections and exercises and bumps the
version. The confirmation SHALL communicate that all current content will be
replaced. A single click SHALL NOT trigger regeneration.

#### Scenario: Regenerate asks for confirmation

- **WHEN** an admin activates the Regenerate action on a generated lesson
- **THEN** the system shows a confirmation that warns all existing content will be
  replaced
- **AND** regeneration proceeds only after the admin confirms

#### Scenario: Cancelling leaves the lesson untouched

- **WHEN** an admin activates Regenerate and then cancels the confirmation
- **THEN** no generation is started and the lesson's sections and exercises are
  unchanged

### Requirement: Missing-content action is clearly labeled and non-destructive

The system SHALL label the fill-gaps action in a way that conveys it only adds
missing content and never changes existing content, and SHALL provide supporting
help text to that effect. The action SHALL continue to call the existing fill-gaps
endpoint.

#### Scenario: Improve-missing-parts action communicates its safety

- **WHEN** an admin views the lesson header actions
- **THEN** the fill-gaps action is labeled to indicate it improves/adds only
  missing parts
- **AND** its help text states that existing work will not change

### Requirement: Per-section AI score is demoted to a triage cue

The system SHALL surface each section's AI review score as a compact status
indicator (a color cue distinguishing strong / moderate / weak) rather than as
prominent inline numeric text, and SHALL keep the exact score and round count
available in a per-section detail disclosure. The score signal SHALL NOT be
removed entirely, because a weak score is a useful "attention here" cue for the
author.

#### Scenario: Score shows as a cue, not prominent numbers

- **WHEN** an admin views a section whose AI review score is available
- **THEN** the section header shows a compact color status cue instead of prominent
  "score N/10 · N rounds" text
- **AND** the exact numeric score and round count are available via a detail
  disclosure on that section

#### Scenario: A weak section is visually distinguishable

- **GIVEN** two sections, one with a strong score and one with a weak score
- **WHEN** an admin scans the sections list
- **THEN** the weak section's status cue is visually distinguishable from the
  strong section's

### Requirement: Secondary learning content is collapsed by default

The system SHALL present coding challenges (and any similar secondary learning
content) collapsed by default under a grouping affordance, since authors rarely
edit them, while keeping them one interaction away.

#### Scenario: Challenges are collapsed on first view

- **WHEN** an admin opens a generated lesson's detail page
- **THEN** the coding-challenges content is collapsed under a grouping affordance
- **AND** expanding it exposes the existing load/regenerate/inspect controls
  unchanged

### Requirement: Progress sidebar is informational and never gates publish

The system SHALL provide a progress sidebar reflecting the state of the lesson's
authoring surfaces (sections, exercises, quality). This sidebar SHALL be purely
informational: it SHALL NOT block, disable, or otherwise gate the Publish action
based on quality findings, because quality review is advisory-only in this system.

#### Scenario: Sidebar reflects lesson state

- **WHEN** an admin views a lesson with generated sections, exercises, and a
  completed quality review
- **THEN** the progress sidebar reflects the presence/state of those surfaces

#### Scenario: Open quality findings do not block publishing

- **GIVEN** a generated lesson with open quality findings
- **WHEN** the admin uses the Publish action
- **THEN** publishing proceeds and the sidebar does not disable or block it on
  account of the findings

### Requirement: Verification is surfaced in-context, not buried

The system SHALL place the lesson's verification surface (Lesson Health) high in
the authoring flow — immediately following the lesson content and before secondary
content such as coding challenges — so that an author acts on a finding while the
relevant content is still in view, rather than discovering it only after scrolling
past all other surfaces.

#### Scenario: Health is reachable without scrolling past secondary content

- **WHEN** an admin views a generated lesson
- **THEN** the Lesson Health surface appears after the lesson sections and before
  the coding-challenges/secondary-content group
- **AND** the admin does not have to scroll past exercises and challenges to reach
  the review

### Requirement: Lesson Health banner summarizes quality and opens a findings drawer

The system SHALL summarize the latest quality review as a Lesson Health banner
showing an overall score and the count of outstanding suggestions, with an action
to re-run the review. Activating the banner SHALL open a drawer listing the review
findings and suggestions. The banner and drawer SHALL read from the existing
persisted `LessonReviewRun` data and SHALL NOT introduce a new review computation.

#### Scenario: Banner reflects the latest review

- **GIVEN** a lesson with at least one persisted quality review
- **WHEN** the admin views the lesson
- **THEN** a Lesson Health banner shows the latest review's overall score and
  outstanding-suggestion count
- **AND** a control re-runs the review using the existing review endpoint

#### Scenario: Opening the banner reveals findings

- **WHEN** the admin activates the Lesson Health banner
- **THEN** a drawer opens listing the latest review's findings and suggestions

#### Scenario: No review yet

- **GIVEN** a lesson that has never been reviewed
- **WHEN** the admin views the lesson
- **THEN** the banner invites running a review rather than showing a stale score

### Requirement: Per-finding "Fix with AI" produces a reviewable, non-destructive diff

The system SHALL let an admin act on a review finding via a "Fix with AI" control
that folds the finding into a revise instruction and produces an AI-proposed
revision using the existing revise behavior — section-scoped when the finding maps
to a specific section, lesson-level as the fallback. The proposed revision SHALL be
presented as a diff of the current content versus the proposed content, and SHALL
NOT replace the current content until the admin explicitly accepts it; the admin
SHALL be able to discard the proposal, leaving the lesson unchanged. After an
accept, the system SHALL offer a re-review to confirm the finding is resolved. No
new review or generation AI pipeline SHALL be introduced (the mechanism reuses the
existing revise behavior; whether a non-persisting preview variant is added is an
implementation decision, but the observable behavior SHALL be non-destructive until
accept).

#### Scenario: Section-scoped finding proposes a section revision

- **GIVEN** a finding that maps to a specific lesson section
- **WHEN** the admin activates "Fix with AI" on that finding
- **THEN** the system derives a revise instruction from the finding and produces a
  proposed revision of that section via the section-scoped revise behavior

#### Scenario: Unscoped finding falls back to lesson-level revise

- **GIVEN** a finding that does not map to a single section (e.g. an `area`-only AI
  finding)
- **WHEN** the admin activates "Fix with AI" on that finding
- **THEN** the system derives a revise instruction from the finding and produces a
  proposed revision via the lesson-level revise behavior

#### Scenario: Proposal is shown as a diff and is non-destructive

- **WHEN** a "Fix with AI" proposal returns
- **THEN** the admin sees the current content and the proposed content as a diff
  with Accept and Discard actions
- **AND** the lesson content is unchanged unless and until the admin accepts

#### Scenario: Discard leaves the lesson unchanged

- **GIVEN** a returned "Fix with AI" proposal
- **WHEN** the admin discards it
- **THEN** the lesson content remains exactly as it was before the proposal

#### Scenario: Accept applies the revision and offers re-review

- **GIVEN** a returned "Fix with AI" proposal
- **WHEN** the admin accepts it
- **THEN** the proposed content replaces the current content
- **AND** the admin is offered a re-review to confirm the finding is resolved

### Requirement: Learner-flagged issue reports stay with review, not debugging

The system SHALL keep learner-flagged content issue reports grouped with the
review/verification surfaces (actionable author work), not relocated into the
Advanced/debugging disclosure alongside logs and raw source.

#### Scenario: Issue reports are in the review area

- **GIVEN** a lesson with open learner-flagged issue reports
- **WHEN** the admin views the lesson
- **THEN** the issue reports appear with the review/verification surfaces and
  retain their resolve/dismiss controls
