# platform-quality Specification

## Purpose
TBD - created by archiving change add-launch-readiness-s5. Update Purpose after archive.
## Requirements
### Requirement: Empty states are honest and directive

Every major learner screen SHALL render a meaningful state when its data is empty: what
this screen will show once earned, and one way to earn it. No screen SHALL render a
blank region, a bare spinner as a terminal state, or fabricated placeholder data.

#### Scenario: A fresh learner meets no blank walls

- **GIVEN** a learner with no evidence, no progress, and no history
- **WHEN** they visit the dashboard, learn, practice, progress, and messages surfaces
- **THEN** each surface explains itself and offers a next step, and nothing is invented

### Requirement: The platform holds a 320px responsive floor

Every learner surface SHALL render without horizontal overflow and with reachable
primary actions from 320px wide upward, including with the mobile bottom navigation
present.

#### Scenario: The narrowest supported phone works

- **GIVEN** a 320px-wide viewport
- **WHEN** the major learner flows are walked
- **THEN** no surface overflows horizontally and every primary action is tappable

### Requirement: Core journeys are keyboard-operable

The core learner journey — login, onboarding, opening a lesson, completing practice
surfaces, reaching Lucy — SHALL be operable by keyboard alone, with visible focus and
accessible names on interactive controls.

#### Scenario: Tab-only traversal reaches the mentor

- **GIVEN** a keyboard-only user on the dashboard
- **WHEN** they traverse by Tab and activate by Enter
- **THEN** plan items, navigation (including Lucy's anchor), and primary actions are
  reachable and visibly focused

### Requirement: Launch claims are backed by walkthrough evidence

A launch or beta declaration SHALL cite a recorded production walkthrough of the
end-to-end learner journey (desktop + mobile) and a completed beta checklist whose
production-safety items (including backup scheduling status) are verified, not assumed.

#### Scenario: The acceptance report is evidence, not assertion

- **GIVEN** the sprint's exit review
- **WHEN** the launch acceptance report is produced
- **THEN** every exit criterion links to its evidence (test runs, walkthrough record,
  checklist state) and any unresolved critical issue blocks closure

