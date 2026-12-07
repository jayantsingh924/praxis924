# Sprint 5 — UX + empty-state + responsive audit (Lucy Everywhere S5)

**Date:** 2026-07-28 · **Auditor:** Builder session (Claude) · **Evidence:**
`frontend/e2e/launch-readiness.spec.ts` (permanent), run exit 0 on the native stack.

## Method

Fresh learner (zero evidence) walked every major learner route with a runtime-error
guard armed, at desktop width, mobile (375px project), and a forced **320px floor**.
Assertions per route: meaningful body text (no blank walls; a spinner may be a moment,
never a terminal state), no leaked `undefined`/`NaN`, horizontal overflow ≤ 1px.

Routes: `/dashboard /learn /practice /progress /roadmap /messages /notes /saved /search
/mock-interview /chat` (admin + marketing pages out of scope for the learner walk).

## Results

| Check | Desktop | Mobile 375 | 320px |
|---|---|---|---|
| Empty-state honesty (11 routes) | ✅ | ✅ | ✅ |
| No `undefined`/`NaN` leaks | ✅ | ✅ | ✅ |
| Horizontal overflow ≤ 1px | ✅ | ✅ | ✅ |
| Runtime errors | ✅ (see L-1) | ✅ (see L-1) | ✅ (see L-1) |

Lucy surfaces specifically re-verified fresh: warming-up starting frame (no fake plan),
no fabricated readiness/digest/narrative/timeline (S3/S4 specs assert the same and are
green in the same run set).

## Findings ledger

| ID | Sev | Finding | Status |
|---|---|---|---|
| L-1 | Minor | Rapid route-hopping cancels in-flight XHRs; axios surfaces an unhandled "Network Error" rejection (console-visible only; every silent-absent UI handler behaves correctly). Not learner-facing; occurs only mid-navigation. | Logged (post-beta: add a global abort-aware rejection filter) |
| L-2 | Minor | Collapsed sidebar links are icon-only with `title` naming (adequate; `aria-label` would be stronger). | Logged (post-beta polish) |

**Criticals: 0. Majors: 0.**

## Lucy tone consistency (ADR 0023 pass)

All learner-facing Lucy copy lives in `frontend/src/domains/mentor/lib/lucy-voice.ts` (Article VI.4 —
single home, verified by import sweep). Reviewed against the Constitution: every line is
evidence-derived or curriculum-derived; failure copy carries no guilt ("No evidence
moves on a miss…"); absence is honest (warming-up frames, "based on N measured skills");
no line invents guidance the engine didn't emit. One voice across S1–S4 surfaces. ✅
