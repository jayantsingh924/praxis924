# Journey Authority — one current journey, owned by the goal

**Status:** **IMPLEMENTED 2026-08-20.** The resolver (`services/current_journey.py`) and all
four consumers shipped; browser-verified. Retiring legacy `roadmap_data` storage is deliberately
NOT part of it — backlog item 11.
**Date:** 2026-08-20
**Depends on:** [`goal-to-path-engine.md`](goal-to-path-engine.md) (product model + P0 status)

## The rule being locked

> **There is exactly one current learner journey. It is the path toward the learner's active
> goal.**
>
> `/goal` explains why the path exists · `/journey` shows the path · `/dashboard` shows
> today's next action · Mentor OS decides how to guide the learner *within* that path ·
> learner evidence can change the path.
>
> **Course = reusable content. Journey = current decision.**

## What exists today (traced 2026-08-20, read-only)

Five surfaces answer "what should I do next?" and **four of them have never heard of a goal**:

| Surface | Endpoint → source | Its actual input |
| --- | --- | --- |
| `/journey` story spine | `GET /learner/state` → `learner_state.journey_paths()` | `user.learning_track` |
| `/journey` weeks | `GET /roadmap` → `user.roadmap_data` | `learning_track` + `user.goal` |
| Dashboard "Continue" | `GET /learner/state` → `resume.current_lesson` (`_resume_core`) | lesson progress + activity |
| Today's Mission | `GET /mentor/mission` → `planner_service` | skills the learner has *touched* (`learner_skill_state` rows) |
| **`/goal`** | `GET /goal-path/current` → `goal_path_service` | **GoalTarget + evidence + content graph** |

Measured, on a real learner: `learning_track = "python"` produced **15 paths / 110 lessons**
("The whole journey"), entirely independently of any goal. That is the architectural split the
screenshots exposed — the Goal Engine was built, and nothing else consumes it.

Note the planner's candidate universe is *touched skills* (`_candidate_skills`: skills with a
`learner_skill_state` row, plus their framework or canonical DAG component). So Today's Mission
follows the learner's **history**, and can legitimately recommend something the current goal
does not require.

## Target model

```
LEARNER ─ evidence ─┐
                    ▼
              Active Goal  ──►  Goal Path Engine  ──►  CURRENT JOURNEY
                                                            │
                                        ┌───────────────────┼──────────────────┐
                                        ▼                   ▼                  ▼
                                    /journey            Dashboard        Today's Mission
```

### Resolution order (the compatibility rule)

Legacy journeys are NOT deleted or rewritten. The current journey resolves as:

1. **Active `GoalTarget` exists** → the Goal Path IS the current journey.
2. **No active goal, but a legacy learner** (has `learning_track` / `roadmap_data`) → the
   legacy track journey may remain, temporarily, marked as legacy.
3. **Neither** → **no journey**, and a "Set your goal" CTA.

After Redo onboarding the active goal is deliberately archived *and* the track is cleared, so
case 3 applies: no journey at all. That is the clean state the reset was always trying to
produce.

## Surface-by-surface design

### `/journey` — shows the path
Reads the goal path when one exists. The 110-lesson track spine becomes the **legacy** branch
of the resolution order, not the default. Content the goal does not require simply is not on
the route; it remains browsable in the library, which is the whole "course = reusable content"
distinction.

### Dashboard "Continue" — must not silently resume the old destination
`resume.current_lesson` is learner MEMORY and stays valid as memory. What changes is its
authority: it may only be presented as *Continue* when that lesson is **part of the current
path**.

```
current lesson ∈ current path ?  yes → "Continue"      no → "Start next" (first path action)
```

Otherwise a learner who just switched from a FastAPI goal to an AI-Engineer goal is quietly
walked back to "Creating Resources (POST)" — the old destination wearing the new goal's badge.

### Today's Mission — planner stays the intelligence, its universe becomes goal-aware
Do **not** replace `planner_service`. Mentor OS still decides *what should happen today*; the
change is the candidate set it decides over:

```
goal-required skills → learner evidence → Mentor Planner → Today's Mission
```

Out-of-goal work is then a deliberate exception (a prerequisite the goal implies, a decaying
skill worth a review), never the default. Open question: whether prerequisites of goal skills
join the universe automatically — they almost certainly must, since `diagnosis_service` already
answers "the deepest unmet prerequisite", and dropping them would make the planner recommend a
skill the learner cannot yet attempt.

### `roadmap_data` and `learning_track` — retire as authorities, keep as data
Neither is deleted in this change. `roadmap_data` stops being *a* journey and becomes the
legacy branch's storage; `learning_track` keeps its existing jobs (scoping progress, unlocks,
the track-reselect flow) but stops deciding what the learner's route is.

## Sequencing (proposed, not scheduled)

1. **Journey resolver** — one service answering "what is this learner's current journey?",
   implementing the resolution order above. Every surface reads it; nothing re-derives it.
   (A second derivation is exactly how these five inputs drifted apart.)
2. **`/journey` consumes it** — goal path first, legacy branch behind it.
3. **Dashboard Continue gated by path membership.**
4. **Planner universe scoped to goal-required skills + their prerequisites.**

Each step is independently shippable and independently reversible; step 1 is worth nothing on
its own but makes 2–4 small.

## Risks worth stating before any of it is built

- **A legacy learner must not lose their route on deploy day.** The resolution order exists for
  exactly this; it needs a test per branch, not a general assurance.
- **A goal with few mapped skills produces a short journey.** With deterministic extraction that
  is common (a React JD mapped 0 of 6 seeded skills before LLM extraction). A learner whose
  journey collapses to two actions will read that as the product being broken, so the empty and
  thin cases need real copy, not a bare list.
- **Progress percentages change meaning.** "12 of 110" is a track statistic; against a goal path
  the denominator becomes the path. Any surface showing completion has to say which it means.

## Task 1 — SHIPPED 2026-08-20 (the reset leak)

`GET /roadmap` used to build **and persist** a roadmap whenever `roadmap_data` was empty, so
onboarding reset could never stick: the reset nulled the column and the next page load
recreated a route to a destination the learner had not chosen. The read is now pure — no data,
no roadmap — and `PATCH /users/me` rebuilds at the moment of an explicit track change (Profile
never calls `/roadmap/generate`; only onboarding and the track-reselect modal do). Verified
live: after reset, `GET /roadmap` went from 4 weeks to **0**, with `journey_paths = 0` and
`mission items = 0`. Covered by `test_roadmap_no_autogenerate.py`; the track-switch contract in
`test_learner_initialization_pipeline.py` was updated deliberately, not patched around.
