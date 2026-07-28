# lucy-presence Specification

## Purpose
TBD - created by archiving change add-lucy-presence-s1. Update Purpose after archive.
## Requirements
### Requirement: Lucy owns the entry journey

From registration onward, the learner SHALL meet Lucy before meeting the interface: a
welcome that introduces the mentor honestly (including that she has no evidence yet), a
scripted onboarding conversation in her voice over the existing onboarding data, and a
Lucy-framed starting point on the first dashboard visit. All entry-journey copy SHALL be
deterministic.

#### Scenario: A new learner is welcomed honestly

- **GIVEN** a learner completes registration
- **WHEN** onboarding begins
- **THEN** Lucy introduces herself and states plainly that she doesn't know the learner yet
- **AND** the welcome is skippable

#### Scenario: Onboarding feels conversational, stays deterministic

- **GIVEN** a learner progresses through onboarding
- **WHEN** they make each selection
- **THEN** Lucy acknowledges it with copy keyed to the chosen value
- **AND** no LLM call occurs and the stored onboarding data is identical in shape to today's

#### Scenario: The starting frame navigates, never claims

- **GIVEN** a learner with no evidence finishes onboarding
- **WHEN** they reach the dashboard
- **THEN** Lucy frames the chosen track's first path and lesson as the starting point
- **AND** the copy contains no mastery or personalization claims about the learner
- **AND** a learner who already has evidence sees their plan, unchanged

### Requirement: Entry-journey copy has one testable home

Every Lucy sentence in the entry journey SHALL live in a single copy module with unit
coverage, keyed on engine facts or selection values — never inline in components, never
prose from an API.

#### Scenario: A copy change is a one-file change

- **GIVEN** any Lucy sentence in the entry journey needs rewording
- **WHEN** it is changed
- **THEN** exactly one module changes and its tests pin the honesty rules

### Requirement: Lucy frames the lesson from evidence

When a learner opens a published lesson, the system SHALL be able to present the lesson's
taught skills with that learner's evidence state, using the same evidence-honest framing
rules as practice discovery. A lesson not yet wired to skills SHALL say so honestly rather
than hiding the mentor. A context failure SHALL degrade to the lesson exactly as it
renders today — never an error surface.

#### Scenario: Intro connects the lesson to the learner's evidence

- **GIVEN** a learner opens a lesson whose skills they have evidence on
- **WHEN** the lesson renders
- **THEN** Lucy's intro names the taught skills and the learner's standing on them,
  framed within their evidence (exploratory below the floor, decay-honest, provisional as
  an early signal)

#### Scenario: Intro is a past → current → next arc

- **GIVEN** a learner opens a lesson that has a previous and a next sibling
- **WHEN** the intro renders
- **THEN** it connects what came before, what this lesson teaches, and the next milestone
- **AND** when the previous lesson was not completed, the past beat softens honestly and
  never claims a completion that did not happen

#### Scenario: New ground stays honest

- **GIVEN** a learner opens a lesson on skills they have never attempted
- **WHEN** the intro renders
- **THEN** it frames the lesson as new ground and claims nothing about the learner

### Requirement: Completion earns direction

When a learner has completed a lesson, the system SHALL present an acknowledgment and up
to three explained choices — the lesson's own eligible challenge, the next lesson, and a
weak-skill review when a taught skill's evidence calls for one — each explained in one
line and none forced, without introducing any new cross-lesson selection logic. Choices
the data does not support SHALL be omitted, never padded.

#### Scenario: Outro nudges toward code evidence

- **GIVEN** a completed lesson with an eligible challenge
- **WHEN** the outro renders
- **THEN** the challenge is offered as a choice, framed as confirming the learning in code

#### Scenario: Outro without a challenge still directs

- **GIVEN** a completed lesson with no eligible challenge
- **WHEN** the outro renders
- **THEN** the next lesson (or the lesson list) is offered, never a dead end

#### Scenario: A weak-skill review is earned by evidence

- **GIVEN** a completed lesson where a taught skill's reason codes include a weak or
  decay-review signal
- **WHEN** the outro renders
- **THEN** a review choice for that skill is offered, linked to its practice page
- **AND** the choice is absent when no taught skill carries such a signal

### Requirement: The verdict explains its evidence meaning

A challenge verdict SHALL be presented in the mentor's frame following a fixed
What happened → Why it matters → What next skeleton: the judge's existing output unchanged
(WHAT), a deterministic line stating what the result means for the learner's evidence
(WHY), and one composed action (NEXT) — maintained for pass and fail alike, and nothing
SHALL re-evaluate the submission.

#### Scenario: A pass is framed as evidence

- **GIVEN** a learner passes a skill-linked challenge
- **WHEN** the verdict renders
- **THEN** the frame states it counts as code evidence toward that skill
- **AND** no additional model call evaluated the submission

#### Scenario: A failure is framed without guilt

- **GIVEN** a learner's submission does not pass
- **WHEN** the verdict renders
- **THEN** the frame directs attention to the judge's notes and contains no guilt language

#### Scenario: An untagged challenge claims no evidence

- **GIVEN** a learner passes a challenge on an untagged lesson
- **WHEN** the verdict renders
- **THEN** no evidence claim is made

### Requirement: The dashboard leads with today's plan

When an onboarded learner with a non-empty daily plan opens the dashboard, the system
SHALL present Lucy's plan as the page's leading surface: a deterministic time-of-day
greeting, every plan item with its skill, its planner-emitted reason, its estimated
minutes, and a direct action link — challenge-first when the item's kind prescribes
practice, lesson-first otherwise. The plan SHALL be the planner's output verbatim; no
surface-side selection, reordering, or invention.

#### Scenario: The dashboard answers "what do I do today" by itself

- **GIVEN** a learner with a daily plan of one or more items
- **WHEN** the dashboard renders
- **THEN** the greeting, each item's skill and reason, the estimated minutes, and a
  working action link per item are all visible without opening any other page

#### Scenario: An empty plan stays honest

- **GIVEN** a learner whose plan is empty (warming up)
- **WHEN** the dashboard renders
- **THEN** Lucy presents the warming-up starting frame and no fabricated plan items

### Requirement: Progress is narrated from measured evidence

The system SHALL derive a weekly narrative from the last-7-day attempt record joined with
current skill state: up to two skills where the learner recorded sustained correct
evidence, and at most one touched skill still below the assertion floor. The narrative
SHALL claim only measured activity and current standing — never a trend or delta the
engine did not measure — and SHALL be empty when the window has no attempts.

#### Scenario: A working week produces named facts

- **GIVEN** a learner with correct attempts on a skill this week whose state is developing
  or strong
- **WHEN** the narrative renders
- **THEN** that skill is named as having gained real evidence this week

#### Scenario: A silent week produces silence

- **GIVEN** a learner with no attempts in the window
- **WHEN** the dashboard renders
- **THEN** no narrative claims appear and no guilt language is shown

### Requirement: Technology readiness follows the ratified formula

The system SHALL expose at most one readiness figure, scoped to the learner's track
technology, computed by the ratified D-4 formula: the mean over measured skills of rung
weight (mastery 1.0, firm 0.75, soft 0.4, silent 0.0) × retrievability, with provisional
skills capped at firm weight. The stored value SHALL change only when a constituent
skill's rung or provisional flag changes, and the surface SHALL always state the number
of measured skills it is based on. With fewer than three measured skills in scope, no
readiness SHALL be shown. No overall (cross-technology) readiness SHALL exist.

#### Scenario: Readiness is stable between rung transitions

- **GIVEN** a learner whose measured skills' rungs are unchanged since the last read
- **WHEN** readiness is requested again later
- **THEN** the same stored value is returned even though retrievability has drifted

#### Scenario: Thin evidence yields honest absence

- **GIVEN** a learner with fewer than three measured skills in their track technology
- **WHEN** the dashboard renders
- **THEN** no readiness figure appears

### Requirement: The weekly digest is deterministic aggregation

The system SHALL provide a last-7-day digest of pure counts (attempts, correct,
challenges passed, skills practiced, active days) computed without any LLM call, rendered
as an ambient dashboard card and absent entirely when the window has zero attempts. No
push or email delivery SHALL be attached.

#### Scenario: A week of work is counted, not judged

- **GIVEN** a learner with attempts this week
- **WHEN** the digest renders
- **THEN** it shows the counts for the window and no evaluative language beyond them

### Requirement: The mentor timeline presents recorded history only

The system SHALL provide a read-only mentor timeline composed exclusively from records
Mentor OS already stores: lesson-completion and mastery-milestone events, first-time
challenge solves, and readiness updates — merged by time, capped, and grouped for
presentation. No event kind SHALL be invented, no gap SHALL be padded, and an entry whose
referent no longer exists SHALL degrade to generic copy rather than break or disappear.

#### Scenario: Real progress becomes visible history

- **GIVEN** a learner who completed a lesson and solved a challenge
- **WHEN** the timeline renders
- **THEN** both appear as entries at their recorded times, newest first

#### Scenario: A re-solve is not a new milestone

- **GIVEN** a learner who passed the same challenge twice
- **WHEN** the timeline renders
- **THEN** only the first pass appears

#### Scenario: A fresh learner has an empty timeline

- **GIVEN** a learner with no recorded events
- **WHEN** the timeline surface renders
- **THEN** no entries are shown and nothing is fabricated

### Requirement: A compact mentor card persists across major screens

Major learner screens beyond the dashboard SHALL carry a compact mentor card stating the
learner's track and today's plan effort (item count, estimated minutes, and how many
items have moved forward), derived entirely from the existing presence payload. For a
warming-up learner the card SHALL stay honest and count-free. Screens that already carry
a richer Lucy surface SHALL NOT add the compact card.

#### Scenario: The thread follows the learner

- **GIVEN** a learner with a daily plan
- **WHEN** they visit the learn library, practice discovery, or progress page
- **THEN** the compact card shows their track and today's counts, linking to the plan

### Requirement: Presence is framed per surface

The presence greeting SHALL be shaped by the surface it appears on — next-lesson framing
on learn, evidence framing on practice, interpretation framing on progress — derived from
the same plan with no surface-side selection logic, and honest (no skill names) while
warming up.

#### Scenario: The same plan, framed for the screen

- **GIVEN** a learner with a plan whose first item is skill X
- **WHEN** presence is requested for the learn and practice surfaces
- **THEN** each greeting names X in that surface's framing, and the plan items are identical

### Requirement: Navigation anchors the mentor

The primary navigation SHALL present Lucy as the mentor — her mark, her name, and a live
badge of today's remaining plan items — rather than a generic feature label. The badge
SHALL be absent while warming up or at zero items.

#### Scenario: Navigation shows the mentor's pull

- **GIVEN** a learner with two plan items today
- **WHEN** the navigation renders
- **THEN** Lucy's entry carries a badge of 2, and opening it reaches Lucy

