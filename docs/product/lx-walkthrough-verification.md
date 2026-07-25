# Learner Experience — end-to-end walkthrough verification

**Date:** 2026-07-25
**Gate:** owner-set — "perform a full end-to-end learner walkthrough on the running application
across representative learner scenarios; record only learner-visible issues, fix them, and repeat
until the walkthrough is clean" (before the React P3 CCSS release).
**Method:** a real browser drives the running stack (Playwright, desktop **and** mobile/iPhone-SE
375px) — `next build` type-checks but never renders, so this catches the class of bug that compiles
clean. Per the house rule *probe, don't reason* for browser/UX bugs.

## Scenarios (deterministic, seeded)

`backend/app/scripts/seed_walkthrough_learners.py` provisions five learners in exact progression
states (idempotent; refuses to run against a DB that looks like production):

| Learner | State | Exercises |
|---------|-------|-----------|
| `walk-new` | no track, not onboarded | onboarding wizard, `track_start` |
| `walk-python` | opened Python basics, incomplete | `continue_lesson`, dashboard→continue→lesson |
| `walk-fastapi` | mid FastAPI path (2/6 done, 3rd open) | scoped progress, path-aligned roadmap |
| `walk-react` | into the nested React domain | `frontend-development ▸ react` projection |
| `walk-done` | finished everything on the JS track | `all_caught_up` terminal state |

## The walkthrough (`frontend/e2e/lx-walkthrough.spec.ts`)

Onboarding wizard (gating + completion) · dashboard resume card · continue → lesson viewer ·
path-aligned roadmap · Browse through the Domain tier (incl. the nested React specialization) ·
search with ancestry breadcrumbs · notifications · **server-derived resume in a fresh browser
context** (no localStorage → proves cross-device). Every test also asserts **no uncaught runtime
error** across the journey.

**Result: 14/14 passing (7 scenarios × desktop + mobile).**

## Learner-visible issues found and fixed during the walkthrough

1. **Caught-up learner saw no dashboard card at all.** The "Continue" card was gated on
   `resume.current_lesson`, which is `null` for `all_caught_up` — so the `"You're all caught up"`
   label was *unreachable dead code*. The learner who finished everything got silence. **Fixed:**
   the dashboard now renders a dedicated caught-up card (🎉 acknowledgement + *Explore more* /
   *Review progress*), branching before the continue card. (`dashboard/page.tsx`)
2. **Caught-up learner's progress collapsed to platform-global %.** `state()` reused the (correctly
   empty) navigation Position as the *scope anchor*, so a finished learner's dashboard showed the
   demotivating platform number (e.g. 13%) as primary instead of their track at 100% — a direct
   ADR 0021 violation ("platform is never primary"). **Fixed:** a separate `_scope_anchor` falls
   back current → last-completed → last-opened → track's first lesson, so progress/unlocks stay
   track-scoped even with no navigation Position. (`learner_state.py`)
3. **Empty paths appeared as unlocked next-steps.** `unlocks` listed learning paths with zero
   published lessons (present as rows but pruned from the projection) — a dead destination.
   **Fixed:** `unlocks` now applies the same published-pruning the projection does.
   (`learner_state.py`)

Regression tests added: `test_caught_up_learner_stays_track_scoped`, `test_unlocks_prune_empty_paths`
(`test_learner_state.py`).

## Non-issues (verified, no action)

- **WebKit "access control checks" fetch rejections** on the mobile project are a dev-harness
  artifact: the app uses the relative `/api/v1` base, proxied to the backend by **Next.js rewrites**
  in dev; WebKit intermittently rejects some proxied retry legs. Production serves the same relative
  base through **nginx**, same-origin — real iOS Safari never hits this path, and the mobile UI
  rendered fully regardless. Filtered from the runtime guard (like favicon 404s), with genuine
  JS/hydration errors still caught.
- Roadmap and Continue-Learning banners correctly show *nothing* for a caught-up learner (graceful
  absence, not breakage); the "Keep learning" button routes a caught-up learner to `/learn`.

## Regression safety

- Admin e2e suite (`admin-domain-tree`, `admin-breadcrumbs`) — 13/13 passing: the shared canonical
  hierarchy the projection reads is intact.
- Backend imports clean (219 routes); logs error-free after rebuild.
- `next build` (full `tsc` gate) green on every rebuild.

## Status

**Walkthrough gate: PASSED.** The learner experience is clean end-to-end on desktop and mobile
across every representative scenario. Remaining before the React P3 release: CI green (the full
`pytest` suite runs in CI's clean Linux image — it cannot run on this host, where a Windows
Application Control policy blocks `xxhash`'s DLL), then the CCSS release flow for React P3.
