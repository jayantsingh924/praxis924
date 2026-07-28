# Sprint 3 design — the Mentor Dashboard

## Grounding (verbatim constraints)

- **Prime directive:** *Lucy never invents guidance. She only presents what Mentor OS
  already knows.*
- **Fork rulings:** F1 (deterministic hot paths; never spend an LLM call to rephrase
  deterministic data), F3 (technology-readiness-first), F5 (deterministic digest V1).
- **ADR 0023 articles cited per surface below**; Article III (explains, never re-judges)
  and Article V (silent when the data is silent) govern all four.
- **Owner's three tests**, all applied here:
  - *Removal Test* (S1): answered per surface below.
  - *Presence Test* (S2): truthful + useful + actionable — answered per surface.
  - *Dashboard Test* (S3, NEW): dashboard alone must make today's work instantly clear.

## S3-1 Daily Plan — Lucy's home (dashboard hero)

- Frontend-only elevation of the existing presence payload: `LucyPresence` gains a
  `hero` variant used at the top of `/dashboard`.
- **Greeting:** deterministic time-of-day line from the client clock, in `lucy-voice.ts`
  (`lucyDailyGreeting(hour)`: morning / afternoon / evening) + "Here's today's plan." —
  copy only; the plan itself is untouched planner output (Articles I, II).
- **Action per item (D-5 spirit, no new selection logic):** the presence item already
  carries both a lesson and an optional challenge. The frontend picks the *primary* link
  from the item's `kind` the planner already emitted: `practice` / `varied_practice` →
  challenge-first (falls back to lesson); `teach` / `fix_prerequisite` / `review` →
  lesson-first. Both links render when both exist; neither is invented (Article V).
- Warming-up learners keep the S1 starting frame — an empty plan stays honest (D8).
- **Removal Test:** without it the learner opens the app to statistics and must decide
  alone what to do — the mentor's core promise ("solve these N things today") disappears.
- **Presence Test:** truthful (planner output verbatim) · useful (why + minutes per item)
  · actionable (every item deep-links). ✓
- **Dashboard Test:** greeting + N items + est minutes + one-line reasons at the top of
  the page IS the answer to "what do I do today".

## S3-2 Progress narrative

- New composer (backend, read-only): last-7-day attempt record (exercise attempts +
  challenge submits, UTC window) joined with current StateViews over the learner's
  touched skills. Emits deterministic **facts**, not prose:
  - `advanced`: skills with ≥ 3 correct attempts in-window AND state ∈
    {developing, strong} — "you put real evidence behind X this week".
  - `needs_evidence`: touched skills below the assertion floor (state weak/unknown),
    lowest effective mastery first — "Y still needs more evidence".
  - Caps: ≤ 2 advanced + 1 needs-evidence. Empty window ⇒ empty lists (Article V — no
    filler, no guilt).
- **Honesty rule:** the engine stores no rung history, so the narrative never claims a
  *delta* ("you improved by…") — only measured activity + current standing. A false
  trend would violate the prime directive.
- Copy lives in `lucy-voice.ts`; shown on the dashboard below the plan and reused on
  `/progress` (Article VI).
- **Removal Test:** without it, progress is a number; nobody connects the week's work to
  named skills. **Presence Test:** truthful (attempt-counted) · useful (names skills) ·
  actionable (needs-evidence links to its Topic Practice page). ✓

## S3-3 Technology readiness (fork F3, policy D-4)

- **Scope:** one technology — resolved from the learner's `learning_track`; skills that
  are *measured* (a `LearnerSkillState` row exists) and *assessed through that
  technology's content* (`ContentItemSkill → ContentItem → Framework → Domain →
  Technology`). **No overall readiness** (owner ruling), no second scope in V1.
- **Formula (ratified D-4, verbatim):** mean over measured skills of
  `weight(rung) × retrievability`, weights mastery 1.0 / firm 0.75 / soft 0.4 /
  silent 0.0, provisional capped at firm weight (0.75).
- **Stability ("updates only on rung transitions"):** a `learner_readiness` cache row
  (user, technology) stores `{value, fingerprint, skill_count}` where the fingerprint is
  the sorted `(skill_id, rung, provisional)` tuple-hash. Reads recompute the fingerprint
  (cheap — StateViews are already bulk-loadable); the stored value is reused until the
  fingerprint changes, so retrievability drift never jitters the number mid-rung.
  New table via `create_all` (model imported in `main.py`); no ALTER, no migration.
- **Honest absence:** fewer than 3 measured skills ⇒ no card at all (never a fake 0% or
  a number built on 1 skill). Copy always carries the basis: "based on N measured skills".
- **Removal Test:** without it there is no honest answer to "how close am I on Python?".
  **Presence Test:** truthful (D-4 over measured skills only, basis stated) · useful
  (goal-level standing) · actionable (sits beside the plan that moves it). ✓

## S3-4 Weekly digest (fork F5)

- Same 7-day window as S3-2, pure aggregates: `attempts`, `correct`, `challenges_passed`,
  `skills_practiced`, `active_days`. Deterministic; zero LLM. Rendered as one compact
  card ("Your week with Lucy") on the dashboard; hidden entirely at zero attempts
  (Article V — a guilt-free absence, not a zero row).
- Push/email stays OFF (INV-51) — the digest is a surface, not a notification.
- **Removal Test:** without it the week's effort is invisible — the "we're doing this
  together" thread breaks between sessions. **Presence Test:** truthful (counted) ·
  useful (effort reflected) · actionable (pairs with plan + needs-evidence link). ✓

## API shape

`GET /mentor/home` (read-only, learner from token — L2/INV-63):

```json
{
  "policy_version": "mentor-home-v1",
  "generated_at": "…",
  "narrative": {"advanced": [{skill_id, name, correct_attempts}],
                 "needs_evidence": [{skill_id, name, state, reason_codes}]},
  "readiness": {"technology": "Python", "value": 0.68, "skill_count": 5} | null,
  "digest": {"attempts": 0, "correct": 0, "challenges_passed": 0,
              "skills_practiced": 0, "active_days": 0} | null
}
```

The plan continues to arrive via `/mentor/presence` (unchanged contract — S2 froze it).

## Testing

- Backend: D-4 unit vectors (weights, provisional cap, mean), fingerprint stability
  (same rungs ⇒ cached value even as retrievability drifts; rung change ⇒ recompute),
  scope filter (other-technology skills excluded), <3 measured ⇒ readiness null,
  narrative caps + empty-window honesty, digest window math, read-only proof, schema
  freeze on the new payload.
- e2e (`lucy-dashboard.spec.ts`, desktop + 375px): fresh learner ⇒ warming-up + NO
  readiness/digest/narrative fabrication; then attempts seeded via API ⇒ dashboard shows
  greeting + plan items + narrative facts; overflow + runtime guards. The **Dashboard
  Test** is the spec's shape: every assertion reads only what the dashboard shows.
