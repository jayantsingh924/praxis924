## Why

A first-time-learner audit on 2026-12-20 found several problems. It drove three fresh learners through the live stack: Interview Prep with a Python-backend JD, Skill Enhancement → Python as a fresher, and Skill Enhancement → AWS. Registration and the per-answer onboarding flow work. What a learner gets **after** onboarding does not:

- The Interview Prep learner gets a journey with zero actions, and the dashboard's primary button sends them back to `/onboarding`.
- The Python fresher is told to start at "Agentic AI" on one surface and at "What FastAPI Is" on another.
- The diagnostic reports "All set" without having asked anything.

The root cause is data and authority, not UI. Only 8 of 155 published lessons are tagged to the skill graph, which holds 7 skills in total. Three different surfaces each compute their own "first step". The owner's current priority is to perfect the existing product (2026-12-18), and this is the first thing every new learner touches.

## What Changes

The twelve audit findings map to the changes below. Every finding is covered.

| # | Finding (observed) | Change |
|---|---|---|
| F1 | JD learner: 9/9 requirements unmapped, 0 path actions. Dashboard `start_track` sends them back to `/onboarding` | Skill graph coverage (F2). A finished learner is never routed to `/onboarding`. An honest empty-journey state with library actions |
| F2 | 8/155 lessons tagged, 7 skills, and the content pool does not carry skill tags | A canonical skill taxonomy for every published track. Every published lesson is tagged. The pool exports and imports tags. A coverage gate in CI and at startup |
| F3 | Goal path, dashboard and legacy roadmap each pick a different first step. A fresher is started on FastAPI because all Python domains tie at `order_index` 0 | One authority for the first step: the goal path. Deterministic domain ordering. Foundation content first for freshers. The legacy roadmap is derived, never LLM-invented |
| F4 | `/diagnostic/plan` returns `complete: true` with 0 assessed and 0 items. The panel says "All set" | The diagnostic distinguishes `complete`, `nothing_to_assess` and `in_progress`. The UI never claims an assessment that did not happen |
| F5 | AWS (1 lesson, no description) is offered in onboarding as an equal to Python (118) | Onboarding offers only tracks above a configurable minimum. Each track shows its lesson count |
| F6 | JD submit takes ~20 s, including a wasted synchronous LLM roadmap during the profile PATCH | No LLM roadmap during onboarding. One journey build. Progress copy for the remaining wait |
| F7 | The pasted JD/syllabus is not persisted until the final submit | The target text is persisted as a draft when the learner leaves the field. It is restored on return |
| F8 | Returning with all answers given but not finished restarts at step 1, repeats the welcome and language steps, and can create a duplicate goal | Resume lands on the first unfinished step. Welcome and language are shown once. Goal creation is idempotent per intent |
| F9 | The final button reads "Continue" when it actually finishes. Dots show 4 while the JD flow has 5 steps | The button label reflects the action. The dot count matches the learner's actual step count |
| F10 | The verify-email link fails when the learner is signed out or on another device | The link works signed out, or round-trips through login back to the link |
| F11 | With `REQUIRE_VERIFIED_EMAIL_FOR_LOGIN=true`, register shows "already have an account? log in" instead of "verify your email" | Register distinguishes the unverified-login case and shows a check-your-inbox screen |
| F12 | SMTP is unset, so verification and reset mail is only logged. Nothing stops a production deploy in this state | Production refuses to start (or loudly warns, per flag) when email flows are required but SMTP is unset |

Not breaking for the API in shape. `GET /diagnostic/plan` gains a `status` field. `complete` keeps its name but becomes truthful, so `complete: false` is now possible where `true` was returned before.

## Capabilities

### New Capabilities
- `learner-onboarding`: the first-run flow from account creation to a confirmed journey. It covers resume, target-text persistence, track eligibility, step labelling, idempotent goal creation, and the time budget.
- `learner-journey-start`: what a learner who has just finished onboarding sees and is told to do first. It covers single-authority next action, never routing a finished learner back to onboarding, the honest empty-journey state, fresher ordering, and truthful diagnostic status.
- `skill-graph-coverage`: the guarantee that the goal engine has a skill graph to plan from. It covers canonical taxonomy per published track, tagging of every published lesson, and a coverage gate.

### Modified Capabilities
- `auth`: registration behaviour is re-specified to match the shipped anti-enumeration behaviour and the 10-character minimum. It adds the signed-out verify-link flow, the unverified-login message on register, and production SMTP enforcement.
- `content-pool`: the export/import format carries lesson ↔ skill tags and the skill taxonomy, so a fresh instance has a usable skill graph.

## Impact

- **Backend (public):**
  - `domains/learning/services/journey_authority.py`, `onboarding_state.py`, `goal_path_service.py`, `track_scope.py`
  - `domains/learning/api/diagnostic.py`, `roadmap.py`
  - `domains/identity/api/users.py` (PATCH stops building the LLM roadmap), `auth.py`
  - `domains/curriculum` (domain ordering, skill tagging, pool import/export, technology listing)
  - `core/config.py`, `main.py` (SMTP gate)
  - new `scripts/` for taxonomy seeding and the coverage report
- **Engine (private `praxis924-core`):** the path planner's requirement → skill mapping and ordering, if they live there. The public `app/engine/basic` gets matching behaviour.
- **Frontend:**
  - `app/onboarding/page.tsx`, `app/register/page.tsx`, `app/verify-email/page.tsx`, `app/login/page.tsx`
  - `domains/learning/api/journey-service.ts`, `components/diagnostic-panel.tsx`
  - the dashboard and `/goal` empty states
- **Data:** a skill taxonomy and lesson tags for Python, JavaScript, .NET and AWS. Domain `order_index` is backfilled. No column drops. New columns, if any, go via Alembic per convention.
- **Config:** `ONBOARDING_MIN_TRACK_LESSONS`, `REQUIRE_SMTP_IN_PRODUCTION`. Both are added to `config.py`, `docker-compose.yml` and `.env.example`.
- **Ops:** CI gains a skill-coverage gate (`ci_content_gate.py`).
