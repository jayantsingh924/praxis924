## Why

Practice Engine V2's first visible feature, per the ratified build order (Recommendation
Policy → **Topic Practice** → Guided Practice → Interview Track). The skill graph now
carries 11 canonical competencies with live evidence from two curricula, and every
per-skill challenge query the feature needs already exists in some form — but a learner
still cannot answer the most basic practice question: *"mujhe Routing practice karni hai —
kahan?"* Challenges are reachable only by navigating to a specific lesson. Topic Practice
inverts that: pick the competency, get its practice pool.

Everything ships under the ratified Recommendation Policy
(`docs/plans/recommendation-policy-draft.md`): its Constitution, D-1 (evidence-floor
framing), D-3 (provisional copy), S4 (ordering), and R6 (conservatism) are binding on this
change.

## What Changes

- **Two read-only learner endpoints** (no writes anywhere in this change):
  - `GET /practice/skills` — every canonical skill with ≥1 *eligible* challenge
    (published lesson AND generated problem — the D6 gates), annotated with the learner's
    state (`rung`, `provisional`, `state`, attempts) and eligible/solved counts. Batched
    queries, no N+1.
  - `GET /practice/skills/{skill_id}` — the skill's eligible challenges, ordered by the
    ratified S4 policy: **unsolved-first → difficulty ascending → deterministic
    tie-break**, each annotated with the caller's solved/attempt stats and its parent
    lesson (id + title) for routing into the existing `/practice/[lessonId]` workspace.
- **Frontend `/practice` index + `/practice/topics/[skillId]` detail** (the static
  `topics` segment coexists with the existing dynamic `[lessonId]` route). Skill cards
  render the policy framing from API data: rung < soft ⇒ exploratory copy (never
  "weak"); `provisional` ⇒ "early signal / confirm it in code" copy. Solved challenges
  listed but de-emphasized, never hidden.
- Grading, evidence, progress: **completely untouched** — practice launches into the
  existing challenge workspace; the wire from Submit to Mentor OS is already live.

### Explicitly NOT in this change

Guided Practice (set-of-N + completion ticks), Interview Track / readiness %, any
recommendation *push*, any new evidence path, any write endpoint, lesson-page contextual
surface (D-7 — separate slice), staleness logic (D-8 — planner-side, separate slice),
XP/streaks/leaderboards.

## Capabilities

### New Capabilities
- `topic-practice`: skill-scoped practice discovery — eligibility, ordering, learner-state
  annotation, and evidence-honest framing.

## Impact

- **Backend:** new `services/practice_service.py` + `api/v1/practice.py` (learner-scoped,
  thin router); one repository addition (`challenge_repository`: bulk per-user stats by
  challenge ids + eligible-by-skill queries). **No schema change, no migration.**
- **Frontend:** `practice-service.ts`, `/practice/page.tsx`, `/practice/topics/[skillId]/page.tsx`
  (dashboard shell, mobile-first per CLAUDE.md UI conventions).
- **Tests:** first coverage of the practice read-surface — ordering policy, D6 gates,
  NULL-tolerance, batching, response schema freeze.
- **Risk:** low — read-only composition over shipped primitives; the only novel logic is
  ordering + annotation.
