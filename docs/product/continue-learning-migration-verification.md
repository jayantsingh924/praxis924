# Continue Learning Migration — Verification Report (surface 2 of 6)

**Date:** 2026-07-25 · **Verdict: PASS** · Pattern: the Dashboard reference migration (4 steps).

## What this surface was

The inventory's special case D: **three competing continue mechanisms** — device-local
`localStorage["learn.lastLesson"]` (Library home), the roadmap's own first-incomplete-task
derivation, and the Progress page's blind "Keep learning → /roadmap".

## 1. Sources consumed (LSM only)

| Surface point | Now renders | Was |
|---|---|---|
| Library home "Continue where you left off" | `GET /learner/resume` → `current_lesson` + reason-aware label (continue / review due / up next) | localStorage (device-local, never synced) |
| Roadmap "Continue" button + "Up next" line | the same canonical Resume | `weeks.flatMap(tasks).find(!completed)` — feature-local derivation |
| Progress "Keep learning" | Resume target lesson (fallback `/learn`) | hardcoded `/roadmap` |

## 2. Legacy deleted in the same PR

- `LAST_LESSON_KEY` export removed from `content-service.ts` — grep = **0 remaining usages**.
- Lesson viewer's `localStorage.setItem(...)` write removed.
- Library home's localStorage read + `lastLesson` state removed.
- Roadmap's task-flag "next" derivation removed.

## 3. Scenario verification

The Resume ladder was scenario-verified server-side in the Dashboard verification (A: track_start →
button hidden · B: continue_lesson · C: all_caught_up → button hidden, no false "start" · D: latest
activity wins, cross-track). This surface renders that same object verbatim; guest users (no token)
see no continue button (endpoint requires auth; fetch is gated on `user`).

## 4. Learner-visible changes

1. **Cross-device continue** — the button now follows the learner, not the browser.
2. Roadmap's Continue may differ from the roadmap's own next task when the learner studied outside
   the roadmap — by design: the server's Resume is the single truth.
3. Progress's "Keep learning" now lands on the actual next lesson instead of the roadmap page.

No regressions found. tsc clean; frontend rebuilt.
