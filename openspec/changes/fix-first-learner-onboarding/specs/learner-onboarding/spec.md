## ADDED Requirements

### Requirement: Onboarding offers only tracks a learner can actually follow
The onboarding track picker SHALL list only active technologies that have at least `ONBOARDING_MIN_TRACK_LESSONS` published lessons (default 5). It SHALL show each offered track's published lesson count. A technology below the threshold SHALL remain browsable in the library but SHALL NOT be offered as an onboarding track. If no technology meets the threshold, the picker SHALL say so and let the learner continue without a track.

#### Scenario: Thin track is not offered
- **WHEN** a technology has 1 published lesson and the threshold is 5
- **THEN** it does not appear in the onboarding track picker, and it is still listed in `/learn`

#### Scenario: Offered track shows its size
- **WHEN** Python has 118 published lessons
- **THEN** the Python card in the picker shows "118 lessons"

### Requirement: Every onboarding answer, including target text, survives leaving the page
Each onboarding answer SHALL be persisted when it is given. A pasted JD or syllabus SHALL be persisted as a draft (server-side, on the learner's profile or goal draft) when the field loses focus or after typing pauses, provided it is at least 40 characters. The draft SHALL be restored when the learner returns to that step.

#### Scenario: JD survives a refresh
- **WHEN** a learner pastes a 600-character JD on the target step and refreshes the page before submitting
- **THEN** the target step re-opens with the same 600 characters in the field

### Requirement: Resume lands on the first unfinished step and never repeats completed beats
A learner returning to `/onboarding` SHALL land on the first step they have not completed. That includes the target-text step and the final confirmation, not only the four profile facts. Lucy's welcome and the language choice SHALL be shown only when the learner has not yet passed them, tracked server-side. A learner whose journey is already confirmed SHALL be redirected away from `/onboarding` to their journey, unless they explicitly chose "redo onboarding" from Profile.

#### Scenario: All facts given, not finished
- **WHEN** a JD learner has answered goal, experience and commitment, left before submitting the JD, and logs in again
- **THEN** onboarding opens directly on the target-text step, with no welcome and no language step

#### Scenario: Finished learner hits onboarding
- **WHEN** a learner with a confirmed journey navigates to `/onboarding` without an explicit redo
- **THEN** they are redirected to their journey page

### Requirement: Finishing onboarding creates exactly one active goal per intent
Submitting onboarding SHALL create or update a single active goal for the learner. Repeating the submit, double-clicking, or retrying after a failure SHALL NOT create a second goal for the same intent and target. A goal created from a JD SHALL get a human title: the role name extracted from the text, at most 80 characters. The first line of the pasted text SHALL NOT be used verbatim.

#### Scenario: Double submit
- **WHEN** the learner presses Done twice in quick succession
- **THEN** exactly one active goal exists afterwards

#### Scenario: JD goal title
- **WHEN** the JD begins "Junior Python Backend Developer. We are hiring a fresher/junior backend engineer."
- **THEN** the goal title is a role name such as "Junior Python Backend Developer", not the full sentence

### Requirement: Onboarding completion does no wasted work and stays within a time budget
The profile writes made during onboarding SHALL NOT trigger LLM roadmap generation. Finishing onboarding SHALL perform one journey build. For a technology goal, finishing SHALL complete within 5 s at p95 on the dev stack. For a JD or syllabus goal, it SHALL complete within 15 s at p95. While waiting, the UI SHALL name the stage in progress, such as "Reading your job description…" and then "Matching it to lessons…".

#### Scenario: Track change during onboarding
- **WHEN** the learner picks a track during onboarding
- **THEN** no LLM call is made by that PATCH

#### Scenario: JD finish latency
- **WHEN** a learner submits a typical JD of 400–2000 characters
- **THEN** the completion screen is reached within 15 s and the UI shows at least one named progress stage meanwhile

### Requirement: Step labels and progress reflect the learner's real path
The primary button SHALL read "Done" (or "Build my path") on whichever step will finish onboarding for this learner's goal, and "Continue" otherwise. The progress dots SHALL equal the number of steps this learner will actually see: 4 for a technology goal and 4 for a JD/syllabus goal, since the track step is skipped and the target step is added. The current step SHALL be highlighted.

#### Scenario: Skill Enhancement last step
- **WHEN** a Skill Enhancement learner is on the weekly-commitment step
- **THEN** the button reads "Done" and pressing it finishes onboarding

#### Scenario: JD flow dots
- **WHEN** an Interview Prep learner is on the target-text step
- **THEN** the dot count equals the steps they will see, and the last dot is current

### Requirement: Onboarding completion is confirmed by the journey, not the legacy roadmap
The derived onboarding state SHALL reach `ready` only when the learner has an active goal whose path was computed. The path may be empty, provided an honest empty state is shown. A legacy `roadmap_data` blob SHALL NOT make a learner `ready` once that learner has or had a goal. Only an account that never had a goal (one that predates goals) MAY still be `ready` from a saved roadmap. Onboarding SHALL NOT save such a roadmap, so a track picked during onboarding never makes a learner `ready`. The completion celebration SHALL render only at `ready`.

#### Scenario: Legacy roadmap without goal
- **WHEN** a learner whose goal was archived has all required facts and a `roadmap_data` blob, but no active goal
- **THEN** `onboarding_state.state` is `awaiting_roadmap`, not `ready`

#### Scenario: Track picked during onboarding
- **WHEN** a new learner answers goal, track, experience and commitment but has not pressed Done
- **THEN** `onboarding_state.state` is `awaiting_roadmap` and no roadmap is saved
