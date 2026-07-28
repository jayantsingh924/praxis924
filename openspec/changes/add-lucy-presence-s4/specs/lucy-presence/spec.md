## ADDED Requirements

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
