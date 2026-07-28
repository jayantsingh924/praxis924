> Lucy Everywhere Sprint 3 — the Mentor Dashboard, under the standing program directive.
> Binding: read-only additions only (one cache table via create_all), zero LLM calls,
> D-4 verbatim, plan contract untouched, copy only in `lucy-voice.ts`. Judged by the
> owner's Dashboard Test.

## 1. Backend — mentor home (S3-2/3/4)

- [x] 1.1 `learner_readiness` cache model (user, technology, value, fingerprint, skill_count; create_all + import in main.py)
- [x] 1.2 Readiness composer: track technology scope (ContentItemSkill→…→Technology), measured skills, D-4 formula, fingerprint recompute-on-rung-change, <3 skills ⇒ None
- [x] 1.3 Narrative composer: 7-day UTC attempt window (exercise + challenge submits) × StateViews; ≤2 advanced + ≤1 needs-evidence (with reason codes for the practice link); empty ⇒ empty
- [x] 1.4 Digest composer: window aggregates (attempts, correct, challenges_passed, skills_practiced, active_days); zero ⇒ None
- [x] 1.5 `GET /mentor/home` route + schemas (policy_version `mentor-home-v1`, generated_at; thin router)
- [x] 1.6 Tests: D-4 vectors + provisional cap · fingerprint stability & transition · scope filter · thin-evidence null · narrative caps + silent-week silence · digest math · read-only proof · schema freeze (12/12)

## 2. Frontend — Mentor Dashboard (S3-1 + surfaces)

- [x] 2.1 `lucy-voice.ts` dashboard section: `lucyDailyGreeting(hour)` + plan-home copy, narrative phrasing (activity + standing, never deltas), readiness copy ("based on N measured skills"), digest copy
- [x] 2.2 `LucyPresence` hero variant: greeting line, full plan items with challenge-first/lesson-first primary action by item kind (D-5 spirit, no new selection), est minutes — dashboard top
- [x] 2.3 Mentor home section: narrative facts (needs-evidence links to `/practice/topics/{skillId}`), readiness card (honest absence), digest card (absent at zero) — dashboard + narrative reuse on `/progress`
- [x] 2.4 `mentor-service.ts`: `home()` types + fetch; silent-absent on failure everywhere

## 3. Verification

- [x] 3.1 Backend suite + `next build` green
- [x] 3.2 e2e `lucy-dashboard.spec.ts`: fresh learner ⇒ warming-up + no fabricated numbers; evidence-seeded learner ⇒ greeting + plan + narrative visible dashboard-only; desktop + 375px; overflow + runtime guards; SWs blocked (4/4 passed)
- [x] 3.3 Dashboard Test + Removal Test + Presence Test answers per surface in the PR (#34)

## 4. Close-out

- [x] 4.1 validate --strict · PR #34 · CI green · merged 6e57669 · archived after deploy
- [x] 4.2 plan/CHANGELOG close-out; Sprint 4 next
