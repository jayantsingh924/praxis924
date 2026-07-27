> **Gate: owner proposal review required before implementation** (house process — every
> feature crosses the co-founder review before code). Binding context: the ratified
> Recommendation Policy (constitution + D-1/D-3/S4/R6) and design decisions TP-1…TP-6.
> No writes, no schema changes, no scope beyond the proposal's non-goals.

## 1. Backend read-surface

- [ ] 1.1 `challenge_repository`: eligible-challenges-by-skill queries (index aggregate + per-skill detail, D6 gates in SQL) and `stats_for_user_by_challenges` (bulk, per-caller) — batched, no N+1 (TP-5)
- [ ] 1.2 `services/practice_service.py`: compose skills index (canonical-only, TP-1/TP-2) and topic detail with S4 ordering (TP-3), annotating StateView rung/provisional/state/attempts
- [ ] 1.3 `api/v1/practice.py` + schemas: `GET /practice/skills`, `GET /practice/skills/{skill_id}` — learner-scoped (`get_current_user`), thin router, registered in `main.py`
- [ ] 1.4 Schema-freeze test for both response shapes (additive-only contract from day one)

## 2. Backend tests (first coverage of this surface)

- [ ] 2.1 D6 gates: draft-lesson and ungenerated challenges excluded from index and detail
- [ ] 2.2 S4 ordering: unsolved-first → difficulty → deterministic tie; identical across repeated calls; solved visible
- [ ] 2.3 Annotation correctness: rung/provisional/state match `get_state_view`; untouched skill reads unknown/silent (TP-1)
- [ ] 2.4 NULL-tolerance: untagged challenges (skill_id IS NULL) never appear; no errors
- [ ] 2.5 Read-only proof: endpoints write zero rows (state/progress/attempt counts unchanged)

## 3. Frontend

- [ ] 3.1 `services/practice-service.ts` (apiClient, typed responses)
- [ ] 3.2 `practice-framing.ts`: single home for D-1/D-3 copy — `(rung, provisional)` → framing tier + strings (exploratory below soft; "early signal / confirm in code" for provisional; never the word "weak" below Firm) (TP-4)
- [ ] 3.3 `/practice/page.tsx`: skill cards (name, rung badge, provisional marker, counts, framing copy) — dashboard shell, dark tokens, mobile-first (wrap-safe rows, no unresponsive fixed heights, bottom-nav clearance)
- [ ] 3.4 `/practice/topics/[skillId]/page.tsx`: ordered challenge list → links into the existing `/practice/{lessonId}` workspace with challenge preselect (add query-param preselect to the workspace if absent — parameter, not redesign) (TP-6)
- [ ] 3.5 Verify route precedence: static `topics` segment coexists with `[lessonId]` (build + manual nav check)

## 4. Verification

- [ ] 4.1 Full backend suite green (native + CI); frontend `next build` green
- [ ] 4.2 Dev-stack walkthrough: browse index → open a topic → launch a challenge → grade path unchanged (evidence wire untouched); desktop + 375px
- [ ] 4.3 Reasoned 375px pass per CLAUDE.md UI conventions (not just "build passes")

## 5. Close-out

- [ ] 5.1 `openspec validate add-topic-practice --strict`; PR; CI green; owner merge decision
- [ ] 5.2 docs: project-plan V2 arc row + CHANGELOG entry; archive after deploy confirms
