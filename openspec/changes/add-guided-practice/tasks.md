> **⏸ PARKED (owner verdict, 2026-07-28): implementation DELAYED until first closed-beta
> feedback** — "sabse valuable evidence ab code se nahi, users se aayega." Beta learners'
> real Topic Practice behaviour (clicks, confusion points, recommendation follow/ignore)
> feeds back into this design before any code. Unpark trigger: explicit owner call after
> Phase-2 observation (or a strong business reason). The proposal below stays review-ready;
> do NOT implement on any autonomous pass.
>
> **Gate: owner proposal review required — NOTHING here is implemented** (prepared under
> the 2026-07-28 directive: Track B delivers the proposal only). Binding: Recommendation
> Policy (D-5/D-6/D-9, R6), design GP-1…GP-5. No planner changes, no schema, no writes,
> no push, no D-8 (own change later).

## 1. Backend

- [ ] 1.1 Bulk activity reads: today's passing Submits by challenge ids + today's lesson completion/attempts by lesson ids (existing repositories, two queries — GP-3)
- [ ] 1.2 `practice_service.today()`: plan read (untouched, GP-1) → D-5 action mapping (GP-2 pure function) → done derivation (GP-3) → snapshot fields
- [ ] 1.3 `GET /practice/today` route + schemas (auth-bound, thin) + schema-freeze test
- [ ] 1.4 Tests: GP-2 table (every diagnosis → action, incl. rung<soft and degrade cases) · GP-3 done/undone incl. UTC day boundary · warming-up shape · read-only proof (plan row byte-identical after N calls)

## 2. Frontend

- [ ] 2.1 `practice-service.ts` today() + types; framing module action verbs + done copy
- [ ] 2.2 `/practice` Today section above the catalogue (ticks, actions, est-minutes, per-item why; warming-up honest state)
- [ ] 2.3 Dashboard Lucy card upgrade: N-of-M done + "Continue practice" → /practice (no new intelligence on the card)
- [ ] 2.4 Mobile-first pass per CLAUDE.md conventions (wrap-safe, no fixed heights, 375px reasoning)

## 3. Verification

- [ ] 3.1 Full backend suite + `next build` green
- [ ] 3.2 Extend `e2e/topic-practice.spec.ts` (or sibling spec): guided item → solve → return → tick, desktop + 375px
- [ ] 3.3 Dev walkthrough on real data; response snapshot fields verified

## 4. Close-out

- [ ] 4.1 `openspec validate add-guided-practice --strict`; PR; CI; owner merge call; archive after deploy
- [ ] 4.2 project-plan §6.2 + CHANGELOG close-out
