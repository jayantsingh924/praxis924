> Lucy Everywhere Sprint 2 — greenlit under the standing program directive; ADR 0023
> articles + the owner's REMOVAL TEST cited per surface in design.md. Binding: read-only
> backend addition only, zero LLM calls, judge output never re-evaluated, silent-absence
> on the lesson page, copy only in `lucy-voice.ts`.

## 1. Backend — lesson context (S2-1)

- [ ] 1.1 `GET /mentor/lesson-context/{lesson_id}`: taught skills (content_item_skills) → bulk state views → TP-7 reason codes; eligible challenge (D6 gates, deterministic pick); TP-8 snapshot fields; published-lesson gate; thin router
- [ ] 1.2 Tests: annotation matches get_state_views · untagged lesson ⇒ empty skills + null challenge, no error · draft lesson 404 · read-only proof · schema freeze

## 2. Frontend — lesson surface

- [ ] 2.1 `lucy-voice.ts` lesson section: intro framings (reuse practice tiers + new-ground + unwired-lesson honesty), outro acknowledgment + next-action copy, verdict evidence/no-guilt lines
- [ ] 2.2 Lesson viewer intro card (above content, silent-absent on fetch failure, no layout shift)
- [ ] 2.3 Lesson viewer outro card on completed state: next action = eligible challenge → next lesson → list (composed, S2-3)
- [ ] 2.4 Workspace verdict reframe (S2-4): Lucy mark + deterministic meaning line; judge output untouched

## 3. Verification

- [ ] 3.1 Backend suite + `next build` green
- [ ] 3.2 e2e `lucy-lesson.spec.ts`: fresh learner → lesson intro (new-ground) → complete → outro next-action → (challenge path) verdict frame; desktop + 375px; overflow + runtime guards
- [ ] 3.3 Removal-test review note per surface in the PR (what the learner would lose)

## 4. Close-out

- [ ] 4.1 validate --strict · PR · CI · owner merge call · archive after deploy
- [ ] 4.2 plan/CHANGELOG close-out; Sprint 3 OpenSpec next
