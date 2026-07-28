# Sprint 4 design — continuous presence

## Grounding

- **Prime directive:** Lucy never invents guidance; she presents what Mentor OS already
  knows. Sprint 4 extends this to *history*: the timeline presents what Mentor OS already
  **recorded**.
- ADR 0023 articles cited per surface; the owner's tests (Removal / Presence / Dashboard)
  answered per surface below. Zero LLM calls (F1); no new writers; push stays OFF.

## S4-1 Mentor Timeline

- **Sources (all existing records, merged by timestamp desc, capped at 30):**
  - `learner_events` where type ∈ {`lesson_completed`, `mastery_milestone`} — the only
    two contextual types with real producers today (`progress_repository`,
    `mastery_repository`). `daily_plan_generated` is deliberately EXCLUDED — plan
    generation is Lucy's own act, not learner progress; narrating it is noise.
  - Challenge solves: `challenge_attempts` where `is_submit AND passed`, first pass per
    challenge only (a re-solve is practice, not a new milestone), joined to the
    challenge title.
  - Readiness updates: `learner_readiness` rows — "Lucy updated your {technology}
    readiness" at `updated_at`.
- Titles resolve through batched queries (lesson title, skill name, challenge title);
  a deleted referent degrades to generic copy ("a lesson you completed") — the event is
  history and never breaks (same reason the model has no FKs on those columns).
- API: `GET /mentor/timeline` → `{policy_version, generated_at, entries: [{kind,
  occurred_at, title_seed, skill_id?, lesson_id?}]}`. Grouping (Today/Yesterday/This
  week/Earlier) is a **presentation** concern — done in the frontend from `occurred_at`,
  so the API stays a pure record.
- Surfaces: progress page (primary home) + a compact "recent" slice (3) on the dashboard.
- **Removal Test:** without it the learner's history is invisible — nothing says "you're
  moving"; the mentor relationship has no memory the learner can see. **Presence Test:**
  truthful (only recorded events) · useful (progress made tangible) · actionable
  (entries link to their lesson/skill where the referent still exists). ✓

## S4-2 Persistent mentor card

- `LucyCompactCard`: Lucy's mark + two lines — "You're working on {prettyTrack}." and
  "N focus items today (~M min)" with "K moved forward" once K > 0. Links to /dashboard
  (the full plan). Warming-up learners get the honest line ("still getting to know you")
  — never a fake count.
- Data: the existing presence payload + one **additive** per-item field `progressed`
  (state ∈ {developing, strong} via the bulk state-view read the delivery layer already
  performs for continuity). S2's schema-freeze test is additive-frozen; the new field
  extends it and the test is updated in the same change.
- Placement: learn library, practice discovery, progress. NOT on the lesson viewer or
  the challenge workspace — those already have richer Lucy surfaces (S2); a second card
  there would be noise, not presence (Article V).
- **Removal Test:** off-dashboard screens lose the thread — the mentor exists only where
  you left her. **Presence Test:** truthful (plan-derived counts) · useful (today's
  remaining effort at a glance) · actionable (links to the plan). ✓

## S4-3 Contextual presence

- `get_presence` greeting seeds become surface-shaped (deterministic, copy-only):
  - `learn`: "Your plan points at {first item skill} — pick it up when ready."
  - `practice`: "Evidence time — {first item skill} is today's best target."
  - `progress`: "Here's what your evidence says — the story, not just numbers."
  - `dashboard`: unchanged (S3's home greeting owns it).
  - Warming-up seeds stay honest per surface (no plan ⇒ no skill name).
- `practice` joins the allowed surface set (router + delivery constant).
- **Removal Test:** without it Lucy repeats one line everywhere — presence collapses
  into wallpaper. **Presence Test:** truthful (derived from the same plan) · useful
  (frames THIS screen) · actionable (names the next target). ✓

## S4-4 Lucy-first navigation

- Sidebar entry becomes Lucy's anchor: her Sparkles mark, "Lucy", and a live badge with
  today's remaining item count (from the same presence fetch the shell already makes —
  no new request; hidden at zero/warming-up). Route unchanged (/chat).
- **Removal Test:** navigation says "features", not "mentor" — Lucy reads as one tool
  among many. **Presence Test:** truthful (plan count) · useful (glanceable pull) ·
  actionable (opens Lucy). ✓

## Testing

- Backend: timeline composition (merged order, first-pass-only challenge dedup,
  excluded event types, deleted-referent degradation, cap), additive `progressed`
  derivation, surface-seed selection incl. warming-up honesty, read-only proof, schema
  freeze (timeline + updated presence).
- e2e (`lucy-continuity.spec.ts`, desktop + 375px, SWs blocked): evidence learner →
  timeline shows the completion/solve/readiness entries just created through the real
  API; compact card visible with counts on learn + practice + progress; nav badge
  present; fresh learner → no timeline entries invented, honest compact card; overflow +
  runtime guards.
