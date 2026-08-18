# generation-review-publish-workflow Specification

## Purpose
TBD - created by syncing change harden-generation-review-publish-ux. Update Purpose after archive.
## Requirements
### Requirement: The lesson list surfaces research-grounding and pending-draft state without opening each lesson

`GET /admin/frameworks/{fw_id}/content` and `GET /admin/content` SHALL include, for each lesson,
whether its live content carries a research citation and whether it has a pending unpublished
draft, computed via a bulk query and never via a per-lesson call.

#### Scenario: A research-grounded lesson is visually distinguishable in the list
- **WHEN** an admin views a framework's lesson list containing one research-grounded (published)
  lesson and one standard lesson
- **THEN** the research-grounded lesson's row shows a distinct "Research grounded" indicator and
  the standard lesson's row does not

#### Scenario: A lesson with a pending unpublished draft is visually distinguishable in the list
- **WHEN** a published lesson has an unpublished `LessonRevision` draft (regardless of whether
  that draft is research-grounded)
- **THEN** its row shows a "Draft pending" indicator, independent of and in addition to any
  research-grounded indicator

#### Scenario: List rendering does not add a query per lesson
- **WHEN** a framework's lesson list containing N lessons is requested
- **THEN** the number of database queries issued for research/draft annotation does not scale
  with N (a fixed, small number of bulk queries regardless of list size)

### Requirement: Generation can be cancelled, and the cancellation is cooperative and truthful about its own latency

An admin SHALL be able to request cancellation of an in-progress generation run. The request
SHALL be honored at the next step boundary inside the workflow, MUST NOT be misrepresented to the
admin as instantaneous, and MUST NOT rely on interrupting an in-flight synchronous step.

#### Scenario: Cancel request is accepted and reflected immediately
- **WHEN** an admin clicks Cancel while a lesson's `generation_status` is `generating`
- **THEN** the UI immediately shows a "Cancelling…" state (distinct from both "Generating…" and
  a completed/failed state) without claiming the run has already stopped

#### Scenario: Cancellation takes effect at the next step boundary
- **WHEN** a cancellation is requested during a run
- **THEN** the run's `generation_status` becomes `failed` with `was_cancelled = true` once the
  currently-executing step completes and the workflow's next cooperative check observes the
  request — not before that check runs, and not by force-terminating the in-flight step

#### Scenario: A cancelled run is re-runnable exactly like a failed run
- **WHEN** a run has been cancelled
- **THEN** the lesson's Retry/regenerate action works identically to how it works after any other
  failure, and any sections/exercises already persisted before cancellation was noticed are left
  untouched by the cancellation itself (governed by the existing draft-first and
  upsert-by-`slot_key` rules, unchanged by this requirement)

#### Scenario: A cancelled run is distinguishable from an ordinary failure in the UI
- **WHEN** an admin views a lesson whose latest run has `was_cancelled = true`
- **THEN** the UI states "Generation cancelled", not "Generation failed", while still offering
  the same Try again / Retry action

### Requirement: Generation completion is announced explicitly, with real counts

When a generation run transitions from `generating` to a terminal state, the admin SHALL see an
explicit, one-time completion notice distinguishing a published lesson's draft outcome from an
unpublished lesson's direct outcome, using counts already available to the page (no new backend
call required to render it).

#### Scenario: A published lesson's research-grounded generation completes
- **WHEN** generation completes for a published lesson, landing in a new unpublished draft that
  carries research citations
- **THEN** the admin sees a one-time notice reading "Research draft generated successfully"
  including the draft's section count, exercise count, and citation count, stating the live
  lesson is unchanged, with a control that leads to reviewing the draft

#### Scenario: An unpublished lesson's generation completes
- **WHEN** generation completes for a lesson that is not yet published (content applied directly,
  no draft involved)
- **THEN** the admin sees a one-time notice reading "Lesson generated successfully" including the
  lesson's section and exercise counts, without any "live unchanged" language (there is no
  separate live version to contrast against)

#### Scenario: The notice appears exactly once per completion
- **WHEN** an admin reloads or revisits a lesson page after a generation run has already completed
  and been seen
- **THEN** the one-time completion notice does not reappear (it is not re-shown merely because
  `generation_status` is `generated` on load; only on the observed transition into that state)

### Requirement: The generating state shows which phase is in progress, not one static message

While `generation_status` is `generating`, the admin SHALL see a phase label derived from
already-available data (section and exercise counts) that changes as generation progresses,
rather than a single unchanging "Generating…" message for the run's full duration.

#### Scenario: Early generation shows a preparing phase
- **WHEN** generation has started and no sections have been persisted yet
- **THEN** the phase label reads as preparing/writing sections, not a generic unchanging string

#### Scenario: Phase label advances once sections exist
- **WHEN** sections have been persisted but exercises have not
- **THEN** the phase label changes to reflect exercise generation being in progress

#### Scenario: Phase label reflects near-completion
- **WHEN** both sections and exercises have been persisted but `generation_status` has not yet
  flipped to a terminal state
- **THEN** the phase label reflects final bookkeeping, distinct from the two earlier phases

### Requirement: Exiting a learner-preview correctly restores the live view's own preview state

Exiting a draft/revision preview of a lesson SHALL leave no stale preview indicator visible once
the live version has loaded, regardless of which revision was being previewed.

#### Scenario: Exiting a draft preview clears the preview banner
- **WHEN** an admin is previewing an unpublished draft via `?preview=<revisionId>` and clicks
  "Exit preview"
- **THEN** the page navigates to the plain lesson URL, loads the live lesson content, and the
  preview banner is no longer shown

#### Scenario: A subsequent normal visit shows no preview state
- **WHEN** the same lesson is loaded again without a `preview` parameter, after a previous preview
  session in the same browser tab
- **THEN** no preview banner or preview label is shown, and the content displayed is the live
  lesson's

### Requirement: A finding does not outlive its own accepted fix in the reviewer's view

Accepting an AI-proposed fix for a specific Lesson Health finding SHALL remove that finding from
the visible findings list immediately, without requiring a new review run, while leaving the
lesson's stored score and badge untouched until a genuinely new review actually runs.

#### Scenario: A fixed finding disappears from the drawer immediately
- **WHEN** an admin accepts an AI-proposed fix for one finding in the Lesson Health findings
  drawer
- **THEN** that specific finding is no longer shown in the findings list immediately after
  acceptance, without needing to click "Review again"

#### Scenario: The findings count updates to match
- **WHEN** a finding has just been fixed and removed from view as above
- **THEN** the banner's finding count reflects the reduced number, consistently with the drawer

#### Scenario: The stored score is not silently altered
- **WHEN** a finding has been fixed and removed from view via the mechanism above
- **THEN** the lesson's stored `overall_score` and health badge remain exactly what the last real
  review run produced, unchanged until an admin explicitly runs a new review

#### Scenario: Other, un-fixed findings from the same review remain visible
- **WHEN** a review run produced multiple findings and only one has been fixed
- **THEN** the remaining, un-fixed findings continue to be shown exactly as before
