## Why

Lucy Everywhere Sprint 1 (owner-approved program, `docs/plans/lucy-everywhere-plan.md`;
governed by ADR 0023). Today the learner's FIRST minutes — the moment the mentor
relationship should begin — are the platform's least mentor-like: a generic 6-step
onboarding wizard, then a dashboard where Lucy appears as one card among many. The
intelligence behind her is complete; the first impression doesn't show it.

Sprint 1 makes the entry journey Lucy's: she welcomes, she asks (scripted, F2), she
acknowledges the goal, and she frames the starting plan — so the learner's mental model is
"Lucy meri mentor hai" from minute one, not discovered later.

## What Changes

- **Lucy Welcome** — the post-registration landing beat: Lucy introduces herself in one
  honest screen (who she is, what evidence means, that she starts knowing nothing —
  Article V warming-up styled as intent, not emptiness) → leads into onboarding.
- **Scripted onboarding conversation (F2)** — the existing 6-step wizard re-presented as
  a Lucy-voiced exchange: same fields (`goal`, experience, `learning_track`,
  `focus_areas`, timeline), same PATCH, zero LLM calls; Lucy acknowledges each answer with
  deterministic copy keyed on the selection.
- **Goal selection** — within the conversation; selection copy explains how the goal
  shapes what Lucy will watch for (deterministic, from a copy map).
- **Starting plan frame** — post-onboarding dashboard beat: for a cold-start learner (no
  plan possible — no evidence yet), Lucy presents the chosen track's first path/lesson as
  the honest starting point: *curriculum navigation voiced by Lucy, explicitly NOT a
  mastery claim* (prime-directive compliant — the catalogue is something Mentor OS
  "knows"); plus the promise of what happens next ("do a lesson; I start learning you").
  For a learner with evidence, the existing plan card leads (unchanged).

### Explicitly NOT in this change

No free-form onboarding chat (F2). No LLM calls anywhere (Article VI — all Sprint-1
surfaces are high-frequency/first-run). No new backend endpoints or fields — the onboarding
PATCH contract and learner projection endpoints are untouched. No lesson-page or
challenge-feedback work (Sprint 2). No readiness, no weekly summary (Sprint 3). No push.

## Capabilities

### New Capabilities
- `lucy-presence`: Lucy's constitutional presence across the entry journey — welcome,
  scripted onboarding conversation, and the starting-plan frame.

## Impact

- **Frontend only**: `/onboarding` re-presented (same state machine, Lucy-voiced shell),
  a welcome beat, dashboard first-visit frame; one new copy module
  (`lucy-voice.ts` — the Article VI single home for entry-journey copy).
- Backend: **zero changes.**
- Tests: copy-module unit tests (selection → acknowledgment mapping, honesty rules);
  e2e extension: register → welcome → conversation → dashboard frame (desktop + 375px).
- Risk: low-moderate — touches the first-run funnel; the e2e walkthrough and the existing
  onboarding-reset helper keep it honest.
