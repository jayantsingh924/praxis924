> Lucy Everywhere Sprint 4 — continuous presence, under the standing program directive.
> Binding: read-only composition over recorded facts, zero LLM calls, no new event
> writers, push OFF, copy only in `lucy-voice.ts`. Objective: "Lucy should feel
> continuously present."

## 1. Backend

- [x] 1.1 Timeline composer in mentor_delivery: learner_events (lesson_completed, mastery_milestone) + first-pass challenge solves + readiness updates; merged desc, cap 30; batched title resolution with deleted-referent degradation
- [x] 1.2 `GET /mentor/timeline` route + schemas (policy_version, generated_at, entries)
- [x] 1.3 Additive `progressed` per presence item (bulk state-view check) + `practice` surface + surface-shaped greeting seeds (warming-up honest)
- [x] 1.4 Tests: merge order · first-pass dedup · excluded types · deleted-referent degradation · cap · empty honesty · progressed derivation · surface seeds · read-only proof · schema freeze (timeline + presence additive)

## 2. Frontend

- [x] 2.1 `lucy-voice.ts`: timeline entry copy (kind → line), compact-card lines, per-surface framing already server-seeded (no client copy drift)
- [x] 2.2 `lucy-timeline.tsx`: grouped rendering (Today/Yesterday/This week/Earlier) — full on /progress, recent-3 slice on dashboard
- [x] 2.3 `lucy-compact-card.tsx` on learn library, practice discovery, progress (NOT lesson viewer / workspace — richer surfaces exist)
- [x] 2.4 Sidebar: Lucy anchor (mark + name + live today-count badge; hidden at zero/warming-up)
- [x] 2.5 `mentor-service.ts`: timeline types + fetch; presence type gains `progressed`

## 3. Verification

- [x] 3.1 Backend suite + `next build` green (29 mentor-area tests incl. 9 new)
- [x] 3.2 e2e `lucy-continuity.spec.ts`: evidence learner ⇒ timeline entries earned via real API + compact cards + nav badge; fresh learner ⇒ empty timeline, honest card; desktop + 375px; overflow + runtime guards; SWs blocked (4/4 passed)
- [x] 3.3 Removal + Presence Test answers per surface in the PR (#35)

## 4. Close-out

- [x] 4.1 validate --strict · PR #35 · CI green · merged 032a732 · archived after deploy
- [x] 4.2 plan/CHANGELOG close-out; Sprint 5 (launch QA) next
