## Context

Guided Practice is the daily-mentor experience the whole stack was built toward. The
planner already decides WHAT (deterministic, prerequisite-first, 25-minute budget, cached
per day); delivery already resolves eligible lessons/challenges (D6); the policy has
already ruled HOW selection and completion behave (D-5, D-9). This slice gives those
decisions an actionable body. Everything below composes; nothing decides.

## User flow

```
Dashboard (Lucy card)                    /practice
┌──────────────────────────┐             ┌─────────────────────────────────┐
│ "Here's what will help   │   ──────►   │ TODAY'S PRACTICE      ~25 min   │
│  you most today."        │  Start →    │ ┌─────────────────────────────┐ │
│  2 of 3 done · 8 min left│             │ │ ✓ Review: HTTP API Design   │ │
└──────────────────────────┘             │ │   (done — nice work)        │ │
                                         │ ├─────────────────────────────┤ │
                                         │ │ ▶ Solve: Basic Task Model   │ │
                                         │ │   Input Modeling · 8 min    │ │
                                         │ │   why? → quiz-only evidence │ │
                                         │ ├─────────────────────────────┤ │
                                         │ │ ▶ Learn: Effect Sync intro  │ │
                                         │ │   not started · 12 min      │ │
                                         │ └─────────────────────────────┘ │
                                         │ (below: the topic catalogue)    │
                                         └─────────────────────────────────┘
   click Solve → /practice/{lessonId}?challenge={id}   (existing workspace)
   click Learn → /learn/lessons/{lessonId}             (existing viewer)
   complete → return → item ticked (derived, same day)
```

Warming-up (no plan): the section renders Lucy's honest cold-start line and defers to the
topic catalogue below — never an empty box (TP-9 spirit).

## Decisions

### GP-1 — The plan row is read, never rewritten

`GET /practice/today` reads `get_or_build_plan` output and *annotates* it. The cached
plan row (INV-36 stability) is untouched; `done` and action resolution are derived
per-request. Consequence: plan semantics stay exactly as shipped; this endpoint can never
drift the plan.

### GP-2 — D-5 action mapping, verbatim from the ratified ruling

| item diagnosis (shipped planner kinds) | action |
|---|---|
| `varied_practice` (looks_memorized) | **challenge** |
| `practice` (low_mastery) AND rung ≥ soft AND eligible challenge | **challenge** |
| `practice` at rung < soft | **lesson** (exploratory tier — D-1) |
| `teach` (never_attempted), `fix_prerequisite` | **lesson** |
| `review` (decaying) | **lesson**; challenge variant ONLY if that challenge was previously passed (D-2: once per decay episode) |

No eligible challenge for a challenge-action ⇒ degrade to lesson (D6 rule, already
shipped in delivery). The mapping is a pure function with a table test.

### GP-3 — D-9 `done`, derived from today's attempts

- challenge action: EXISTS passing Submit for (learner, challenge) with `created_at` in
  today's UTC day.
- lesson action: `LessonProgress.completed` OR any `ExerciseAttempt` on that lesson today.
Two bulk queries per request (challenge ids IN, lesson ids IN) — presence-endpoint
discipline. UTC day boundary matches the plan's own day key; at midnight both roll
together (documented, not fought).

### GP-4 — API facts, frontend copy (TP-4 continuation)

Response carries `kind`, `action`, `done`, `reason`, `est_minutes`,
`recommendation_id`, lesson/challenge refs, + snapshot fields. All sentences render from
the existing `practice-framing` module, extended with action verbs. No prose in the API.

### GP-5 — Surfaces: /practice top section + dashboard card upgrade only

The lesson page stays untouched (D-7 scope ruling: contextual-only surface is its own
future slice). No push, no toasts (INV-51).

## API surface (proposed)

```
GET /practice/today            → 200, auth required
{
  policy_version: "recommendation-policy-v1",
  generated_at:   "...",
  warming_up:     false,
  est_minutes:    25,
  completed_count: 1,
  items: [{
    recommendation_id, skill_id, skill_name,
    kind,            // planner kind (review|practice|varied_practice|teach|fix_prerequisite)
    action,          // "lesson" | "challenge"   (GP-2)
    done,            // GP-3, derived
    reason,          // planner's existing reason line
    est_minutes,
    lesson_id, lesson_title,
    challenge_id?, challenge_title?, challenge_lesson_id?   // when action == challenge
  }]
}
```

## Risks / Trade-offs

- **Two sources of "the day"** (plan cache date vs derived done-today) — mitigated by
  using the same UTC day key for both; a table test pins the boundary.
- **Completion without celebration** may feel flat — deliberate (D-9: feedback, not
  reward); milestone celebration already exists via mentor events and stays the only
  celebratory channel.
- The dashboard card gains real actions — its e2e coverage extends in the same change.
