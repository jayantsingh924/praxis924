> Lucy Everywhere Sprint 2 — greenlit under the standing program directive; ADR 0023
> articles + the owner's REMOVAL TEST cited per surface in design.md. Binding: read-only
> backend addition only, zero LLM calls, judge output never re-evaluated, silent-absence
> on the lesson page, copy only in `lucy-voice.ts`.

## 1. Backend — lesson context (S2-1)

- [x] 1.1 `GET /mentor/lesson-context/{lesson_id}`: taught skills (content_item_skills) → bulk state views → TP-7 reason codes; eligible challenge (D6 gates, deterministic pick); TP-8 snapshot fields; published-lesson gate; thin router
- [x] 1.2 Tests: annotation matches get_state_views · untagged lesson ⇒ empty skills + null challenge, no error · draft lesson 404 · read-only proof · schema freeze

## 2. Frontend — lesson surface

- [x] 2.1 `lucy-voice.ts` lesson section: intro three-beat arc copy (past/current/future — S2-6; reuse practice tiers + new-ground + unwired-lesson honesty), outro explained-choice copy (S2-7), verdict WHY/NEXT lines (S2-8)
- [x] 2.2 Lesson viewer intro card (S2-6 arc; above content, silent-absent on fetch failure, no layout shift)
- [x] 2.3 Lesson viewer outro card on completed state: up to three explained choices — challenge · next lesson · weak-skill review (earned, never padded — S2-7)
- [x] 2.4 Workspace verdict reframe (S2-4/S2-8): WHAT (judge untouched) → WHY (Lucy's deterministic meaning line) → NEXT (composed action)

## 3. Verification

- [x] 3.1 Backend suite + `next build` green (suite: 5/5 new tests; only pre-existing LLM-provider-quota env failures remain, CI runs keyless)
- [x] 3.2 e2e `lucy-lesson.spec.ts`: fresh learner → lesson intro (new-ground) → complete → outro next-action → (challenge path) verdict frame; desktop + 375px; overflow + runtime guards (2/2 passed; grade mocked + SWs blocked so the judge is provably never called; found+fixed a pre-existing workspace hydration mismatch en route)
- [x] 3.3 Removal-test review note per surface in the PR (what the learner would lose)

## 4. Close-out

- [x] 4.1 validate --strict · PR #33 · CI green · merged 8e52e4b · archived after deploy
- [x] 4.2 plan/CHANGELOG close-out; Sprint 3 OpenSpec next
