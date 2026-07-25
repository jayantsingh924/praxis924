# Dashboard Migration — Verification Report (surface 1 of 6, reference implementation)

**Date:** 2026-07-25 · **Verdict: PASS with 1 defect found & fixed** · Awaiting owner sign-off before
Continue Learning begins. This is the pattern every remaining surface will repeat.

## 1. Data-source verification (code-level)

Every learner-state value on the dashboard comes exclusively from the LSM endpoints:

| Value | Source | Legacy source removed? |
|---|---|---|
| Continue card (title, breadcrumb, reason label, CTA) | `/learner/state → resume` (canonical Resume object, rendered verbatim) | n/a (new) |
| Primary progress (count + %) | `state.progress[0]` — the track scope, server-ordered; platform never primary | ✅ `progressService.summary()` (global total) **deleted** |
| XP / level / title | `state.xp` (server formula) | ✅ no client formula on this page (the old client XP lives on the Progress page — that surface's own migration) |
| Streak | `state.streak.days` | ✅ came from summary before — removed with it |
| Library cards | `contentService.listTechnologies()` — catalog, not learner state | allowed (Browse surface migrates the deeper levels) |
| Badges tab | `progressService.getAchievements()` | allowed — achievements list, not state computation |
| Leaderboard tab | `socialService.leaderboard` — **server**-computed entries | renders a server field; note: leaderboard is platform-scoped (open product call C3 in the inventory) |

Greps confirm: no `summary()`, no XP math, no completion math, no localStorage reads on this page.

## 2. Scenario verification (server truth, 4 learner profiles, local DB)

| Scenario | Expected (ADR 0021) | Result |
|---|---|---|
| A — new learner (no activity) | `track_start`, no continue card, platform-only scope, XP 0 | ✅ |
| B — in-progress (opened lesson, 1 correct attempt) | `continue_lesson`, breadcrumb `python ▸ fundamentals ▸ python-basics ▸ getting-started…`, full scope chain [path, framework, technology, platform], XP 25, sequential unlocks (next path locked) | ✅ |
| C — finished everything available | terminal state | ❌ **defect found:** fell through to `track_start` — a learner who completed all available content read as brand-new ("Start your track"). **Fixed:** additive resume reason **`all_caught_up`** (service + client type + dashboard label "You're all caught up"); `last_completed` preserved. Re-verified ✅. Tests updated (8/8 green). |
| D — multi-track (python history, latest activity on React) | Position follows LATEST activity; scopes anchored to its ancestry; platform includes all completions | ✅ `javascript ▸ frontend-development ▸ components-and-rendering ▸ your-first-component`, XP counts the python completion |

## 3. Learner-visible changes (intentional, not regressions)

1. **Strip's third cell:** was Accuracy, now **XP + Level** (server-computed). Accuracy remains on the
   Progress page. *(Flag: if Accuracy should stay on the dashboard, it is one additive cell — say so.)*
2. **Primary completion meaning changed by design:** was platform-global ("your % of everything on the
   platform"), now the learner's **track scope** — the whole point of scoped progress.
3. New Continue card above the strip (absent before).

## 4. Regressions found

None beyond scenario C (fixed above). All 13 LSM+Projection tests green; `tsc` clean; live smoke on the
running stack verified `/learner/state` and all three projection endpoints serving frozen shapes.

## 5. The reference pattern for the next 5 surfaces

1. Consume ONLY `/learner/state` / `/learner/resume` / projection endpoints — render verbatim.
2. Delete the surface's legacy state source **in the same PR**.
3. Verify with the 4 learner scenarios (A/B/C/D) before sign-off.
4. Document: sources consumed, legacy removed, learner-visible changes, defects found.
