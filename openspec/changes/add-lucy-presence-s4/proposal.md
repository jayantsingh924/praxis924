# Lucy Everywhere — Sprint 4: continuous presence

## Why

Sprints 1–3 gave Lucy the entry journey, the learning loop, and the dashboard. But between
those moments she still disappears: navigation shows a generic menu item, past progress
has no story, and screens beyond the dashboard carry no mentor at all. The owner's
Sprint 4 objective (modified from "polish"):

> **"Lucy should feel continuously present."**

Not new intelligence — experience completion. Everything composes from stored facts.

## What changes

1. **Mentor Timeline.** A `GET /mentor/timeline` read-only composition over what Mentor OS
   already records: lesson completions and mastery milestones (`learner_events`),
   challenge solves (passing Submits in `challenge_attempts`), and readiness updates
   (`learner_readiness.updated_at`). Rendered grouped — Today / Yesterday / This week /
   Earlier — on the progress page and dashboard. **Only recorded facts**: no event type
   is invented, no gap is padded (Article V).
2. **Persistent mentor card.** A compact `LucyCompactCard` on the major screens beyond
   the dashboard (learn library, practice discovery, progress): "You're working on
   {track}. N focus items today (~M min) — K moved forward." All fields come from the
   existing presence payload plus one **additive** field (`progressed` per plan item,
   derived by the same state-view check continuity already uses for yesterday).
3. **Contextual presence.** `mentor_delivery.get_presence` becomes surface-aware in its
   greeting seed (learn → next-lesson framing; progress → interpretation framing;
   practice → evidence framing; dashboard unchanged), and a `practice` surface is added
   to the allowed set. Same plan, same data — only the one-line frame changes per screen.
4. **Lucy-first navigation.** The sidebar's Lucy entry becomes her presence anchor: her
   mark, her name, and a live "N today" badge from the presence payload — not just
   another menu label.

## Impact

- Affected specs: `lucy-presence` (ADDED requirements)
- Affected code: `backend/app/services/mentor_delivery.py` (+timeline composer, surface
  seeds, additive `progressed`), `backend/app/api/v1/mentor.py`,
  `frontend/src/components/lucy-compact-card.tsx` (new), `lucy-timeline.tsx` (new),
  sidebar nav, learn/practice/progress pages, `lucy-voice.ts`, `mentor-service.ts`
- Non-goals: any new event writer or LLM call; push/notifications (INV-51); Sprint 5's
  launch QA (empty states audit, performance, accessibility, beta checklist)
