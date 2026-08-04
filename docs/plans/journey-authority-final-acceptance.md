# Journey Authority — Final Acceptance Report (2026-08-04)

> **What this is.** The owner-requested acceptance matrix closing the Learner State /
> Journey Authority stabilization arc (JA 2.0.2 → Learner State Consumer Audit →
> pre-Sprint-2 gate). Every verdict below is backed by evidence produced this cycle —
> a browser run against production, a pinned regression test, or both — never by "the
> code looks right". After the PENDING rows close, this area is **FROZEN**: new issues
> are normal regressions fixed in the centralized rules
> (`journey_authority.py` / `learner_state.py` / `track_scope.py`), with a pin on the
> exact repro path — never widget patches, never a design reopen.

**Deployed baseline at sign-off:** commit `539b727` (backend + frontend), production
`https://praxis924.com`. Verification accounts (throwaway, learner-role only, available
for re-checks): `presprint-check-l6qjl3b@example.com`, `gate-reverify-2l22ry01@example.com`,
`qa.trackaudit.1785862143998@example.com` (credentials in the session's verification
reports; owner may delete them at will).

## Acceptance matrix

| Surface / behavior | Verdict | Evidence |
|---|---|---|
| Resume (position derivation) | **PASS** | Track-scoped (JA 2.0.2, `4c56590`), act-authority on disagreement (`3eb42cf`); pins: `test_journey_authority_2_0_2.py`, `test_act_and_current_lesson_never_disagree_after_a_quiz_with_wrong_answers`; prod: JS→Python→JS round-trip byte-identical |
| Reviews (journey act scoping) | **PASS** | In-track only for the act; cross-track queue labeled on /progress (G1); pins in `test_journey_authority_2_0_2.py` + `test_track_scope_consumers.py` |
| Lucy (grounding + presence) | **PASS** | Chat inference track-scoped (2.0.2); presence focus scoped at delivery, warming-up honest when plan is all other-track; prod chat run grounded correctly in the open lesson |
| Mentor Notes | **PASS** | Track-relevant filter (S1); evidence rows persist, payload scoped — pinned split test; prod: names in-track skill on-track, honest no-evidence copy off-track, returns byte-identical on switch-back |
| Practice CTA ("Practice it now") | **PASS** | Follows Mentor Notes scope (S1); prod: absent off-track, returns on-track |
| Weekly Narrative ("Your week, as I measured it") | **PASS** | Skill-naming lines scoped (S2); digest counts deliberately global (owner ruling S6); prod verified both arms |
| Timeline / Recently | **PASS** | Labeled, never filtered (S5) — all four entry kinds carry home technology (incl. `mastery_milestone`/`readiness_updated`, gap caught by verification and fixed same-day); prod: JAVASCRIPT chip renders on Python dashboard, no chip on own track |
| Dashboard (Continue card + tiles) | **PASS** | Consumes Resume only (Dashboard IA D7); badge/CTA/subtitle agreement verified in all three ladder states (fresh / mid-read / post-quiz-review) on prod after `3eb42cf`; copy fixes `6ef3f42` + `resumeWhere(act)` verified verbatim |
| Roadmap | **PASS** | Track-validated envelope (`28862e5` + `992f3c9`); prod: correct across every switch in every run |
| Progress page | **PASS** | Scoped rollups from the in-track anchor; global streak/accuracy/XP by design; cross-surface number check found zero contradictions (path-vs-platform scopes correctly distinct) |
| Profile | **PASS** | Facts read back correctly in every run; track dropdown drives the whole chain |
| Search | **N/A** | No learner-position semantics (utility surface — audit §3) |
| Messages | **N/A** | No learner-position semantics; separate WS subsystem, untouched this arc |
| Practice (hub + topics) | **PASS** | Topics index track-scoped (S4), detail URL-reachable by design; prod verified both tracks. *Caveat: most curriculum lacks skill tags (~16% of exercises), so the hub is legitimately sparse — content gap, not a state bug (backlog: Skill Tagging Expansion)* |
| Quiz (attempt flow) | **PASS** | Full 10-question runs on prod: attempts persist, accuracy/facts correct, `quiz_done` derived correctly; the ladder-crossing 500 root-caused and fixed (see Achievement row) |
| Achievement | **PASS** | Race under concurrency fixed (`3eb42cf`, 10/10 concurrent 200s, was 6/10 locally); refused-SMTP-recipient 500 on first unlock fixed (`539b727` — notifications best-effort, action always wins) and **prod-confirmed post-deploy**: 10/10 attempt POSTs 200 incl. the crossing one, both first-unlock achievements (`first_lesson`, `sharp_shooter`) persisted with their emails firing into the guarded path; pins: `test_achievement_notify_best_effort.py` |
| Review Queue | **PASS** | Cross-track by design, items labeled with technology (G1); pinned + API-verified. *In-browser render of the "reviews waiting elsewhere" line not yet exercised live (needs an aged review row — folds into next-day gate)* |
| Logout/Login | **PASS** | Prod: dashboard text byte-identical across the round trip; no forced re-onboarding |
| Track Switch | **PASS** | The arc's core scenario, verified on prod repeatedly: every guidance surface reflects the new track or labels history; switch-back lossless |
| Same Track Regen | **PASS** | Redo-onboarding matrix: same-track redo produces one coherent roadmap, no duplicate weeks, identical task counts |
| New Account | **PASS** | Full core journey (register → onboarding → dashboard → roadmap → lesson → practice → Lucy) clean on prod, twice (gate + re-verify runs) |
| Existing Account | **PASS** | Multi-day-old accounts (track-audit, gate accounts) re-used across runs: state consistent, history intact |
| Next-Day Verification | **PASS** (2026-08-05, post-UTC-midnight) | Streak 2 on both surfaces (sources agree); due review returned by the queue (`next_review_date: 2026-08-05`) with the Authority correctly registering `certainty: competing` against the in-progress lesson; planner/presence rebuilt clean for the new UTC day; backfilled entry groups under YESTERDAY and a fresh completion's timeline entry appeared under TODAY immediately (live-path proof, 9/9 attempt POSTs 200); cross-track review badge visually confirmed on prod: "Reviews waiting outside your current track: JavaScript — 1" (screenshot `cross-track-badge.png`) |

## Closure record (2026-08-05)

- **Day-transition gate:** PASS on every check (see matrix row). The gate also caught —
  before passing — the arc's most consequential bug: completion side-effects
  (spaced-review scheduling + timeline events) silently dead on the modern path since
  2026-07-31. Fixed via the shared `record_completion_side_effects()` (`7481213`),
  events routed through the log's single writer (`0ccd954`).
- **Owner manual check:** Lucy renders correctly on the celebration screen in a real
  browser — closed as a headless-only artifact.
- **Production backfill** (owner-approved on dry-run numbers, run via the dispatch
  workflow, runbook enforced in-job): backup `pre-backfill-20260805-062640.sql.gz`
  (655K, non-empty verified) → dry-run **6 learners · 3 lessons · 7 reviews · 7
  events** (matching the expected QA-account footprint) → execute applied 7+7 →
  immediate re-scan 0/0 → second full run **0 changes**. The one-off dispatch workflow
  was deleted after confirmation, as designed.

**STATUS: 🔒 FROZEN** — all required conditions met; the four-condition change rule above
is now in force.

## Freeze criteria (owner, 2026-08-04 — verbatim)

```
Journey Authority Freeze

Required:

✓ Production verified
✓ Regression suite green
✓ Next-day gate green
✓ Manual celebration verification
✓ Acceptance report committed

Rule:

No changes allowed unless:

1. Production evidence contradicts the contract.
2. Security requires modification.
3. A data migration requires it.
4. An intentional product redesign changes the contract.
```
*(Amended 2026-08-05 by the owner from three conditions to these four.)*

Scope of the freeze: `journey_authority.py`, `learner_state.py`, `track_scope.py`,
Resume, review scoping, Lucy grounding inference.

## What "frozen" means after this report closes

- The three permitted change reasons above are the ONLY reasons; each change carries an
  RCA and a pinned regression test on the exact repro path (the 2.0.1/2.0.2 precedent).
- Consumers (dashboard, roadmap, Lucy surfaces, practice) fix their own copy/rendering
  bugs consumer-side and never re-derive journey state (Dashboard IA D7).
- The ratified loop for any new issue: **bug → identify violated authority → fix central
  rule → regression test on the exact repro path → verify production.**
- **Architectural rule ratified by this arc** (owner): a user action is
  `write → commit → HTTP 200`; notifications are best-effort afterwards, and a failed
  notification never fails the action. This applies platform-wide, not only here.
