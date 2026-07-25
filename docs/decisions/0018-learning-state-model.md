# 0018. The Learning State Model (LSM)

**Status:** PROPOSED — for owner freeze alongside [learner-projection.md](../architecture/learner-projection.md).
**Date:** 2026-07-25
**Relationship:** Learner Projection defines *how the curriculum is shaped for learners* (navigation).
The LSM defines *where the learner is and how far they've come* (state). Every learner surface consumes
both; neither may be re-derived feature-locally.

## Context (audit-verified, 2026-07-25)

Every learner-state subsystem currently computes its own progression on raw keys, independently:
progress % is **platform-global** (React shipping would sink every Python learner's ring), XP is
**client-derived in a page component**, resume lives **only in localStorage** (three competing
"continue" mechanisms), roadmap unlock flattens a whole technology, achievements/review-queue/activity
key raw lesson IDs with no ancestry. Each new feature has re-invented progression logic — that is the
bug factory this ADR closes.

## Decision

**One server-owned Learning State Model. No learner feature may compute its own progression or
navigation. Clients only render projections of this state.**

### 1. The state (per learner)

| Component | Kind | Definition |
|---|---|---|
| **Track** | chosen (stored) | `{technology, domain_path, framework}` — the learner's declared direction (onboarding/customize). Legacy technology-only values remain readable. |
| **Position** | derived | `{technology, domain, framework, path, lesson}` — the resume point: latest lesson activity → next incomplete lesson in that path → next path in the leaf → track default. Never stored redundantly; derived from `LessonProgress` / activity (derive-don't-cache). |
| **Progress** | derived | completion rolled up the hierarchy: per-path %, per-framework %, per-domain %, per-track % — plus the platform aggregate as a secondary stat. The *primary* ring is track-scoped. |
| **XP / level** | derived, server | one server formula (versioned constant), returned in state; clients never compute it. |
| **Streak / active days** | derived | as today (date-based) — already state-shaped. |
| **Daily goal** | derived | today's target vs activity (heartbeat-fed). |
| **Review queue** | stored schedule, projected | `ReviewSchedule` as today, surfaced with ancestry breadcrumbs. |
| **Unlocks** | derived | sequential position within the track's path order (roadmap weeks align to paths per the Projection); no feature-local lock logic. |
| **Recommendations** | derived (v1: trivial) | v1 = "continue Position; then review queue." Anything smarter is the Mentor OS's job — it *feeds* recommendations into this slot, it does not bypass the model. |

### 2. The service and API

- **`services/learner_state.py`** — the ONLY place learner state is computed. It resolves a lesson's
  ancestry (lesson → path → framework → domain → technology) **once**, via one resolver shared with the
  Learner Projection. Everything above is a pure function of (track, LessonProgress, attempts, activity,
  schedules) — consistent with the house rule *derive, don't cache derivable state*.
- **`GET /learner/state`** — one composite response (track, position, progress rollups, xp, streak,
  daily goal, counts). Surface-specific endpoints (`/progress/resume`, summary, roadmap) are thin
  projections over the same service. Contracts additive-only + schema-freeze tests (CCSS discipline).

### 3. Consumption rules (binding)

Dashboard, Continue Learning, Progress, XP, Roadmap, Search (result state), Recommendations, Unlocks,
Notifications, Daily goals — **all consume the LSM**. A PR that computes progression, resume, XP or
unlock logic inside a page/component or a feature-local endpoint is wrong by construction (code review
+ a grep-able rule: the formula constants live only in `learner_state.py`).

## Consequences

- Cross-device resume for free (server-derived Position); localStorage demoted to offline hint.
- Shipping a new technology never distorts existing learners' stats (track-scoped primary progress).
- Mobile/desktop clients inherit identical behavior — they render, never recompute.
- Achievements stay global-threshold in v1; per-track achievements become trivial later (state already
  has rollups).
- Migration: existing stored data (LessonProgress, attempts, schedules, sessions) is already sufficient
  — the LSM is almost entirely a **read-model**; the only schema touch is the structured Track on the
  profile (small migration, legacy value tolerated).

## Out of scope (v1)

Mentor OS intelligence (BKT/skill mastery feeds recommendations *through* the model later) · per-track
achievements · offline sync · notification redesign.

## Rollout (after freeze, within the Learner Projection sequence)

LSM service + `/learner/state` + resume land in the same "backend APIs first" step as the Projection
endpoints; each surface then migrates to consuming them (Dashboard → Roadmap → Browse → Search →
Continue), with the old feature-local computations deleted as each surface flips.
