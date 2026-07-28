# Sprint 5 design — launch readiness, evidence-first

## Method

Audit → findings ledger → fix criticals → re-verify → report. Every report lives under
`docs/ops/launch/` and links its evidence (test output, spec runs, walkthrough notes).
Severity: **critical** (blocks launch: broken flow, data dishonesty, unusable at a
supported width, keyboard-trap) · **major** (degrades the mentor experience; fix in
sprint if cheap, else logged with owner visibility) · **minor** (logged, post-beta).

## Audit tracks

1. **Baseline** — full backend suite, `next build`, and ALL e2e specs (lx-walkthrough,
   topic-practice, lucy-onboarding, lucy-lesson, lucy-dashboard, lucy-continuity,
   prod-acceptance where applicable) on the native stack. A red baseline is fixed before
   any polish work.
2. **UX + empty states** — every learner route enumerated; for each: fresh-learner
   state, error state, loading state. Code-driven sweep (grep for unguarded empties)
   + browser verification. Lucy surfaces re-checked against ADR 0023 Article V.
3. **Responsive** — Playwright viewport sweep at 320 and 768 added to the walkthrough
   spec (375 + desktop already standard); manual reasoning over the CLAUDE.md bug
   classes (fixed heights, unwrapped toolbars, bottom-nav clearance).
4. **Accessibility** — keyboard traversal spec (Tab/Enter through the core journey),
   focus-visible check, ARIA/name audit of Lucy surfaces (icon-only buttons, badges),
   contrast spot-check of the Lucy palette tokens.
5. **Performance** — `next build` size report reviewed per route; dashboard request
   waterfall counted (presence/home/timeline fetch dedup opportunities noted);
   obvious re-render patterns (context/state misuse) noted. Fixes only where cheap and
   safe; the rest logged.
6. **Lucy tone consistency** — one pass over `lucy-voice.ts` + every surface copy
   against the Constitution (truthful/useful/actionable; no guilt; no invention).
7. **Production walkthrough** — the S1–S4 journey against production with a throwaway
   learner; evidence in the walkthrough report. Read-only; any prod WRITE (e.g. backup
   scheduling) stays owner-gated and is only PREPARED here (runbook + checklist item).
8. **Cross-browser** — Playwright WebKit project run of the lucy specs (Chromium is
   the default).

## Out of scope (verbatim owner list)

Guided Practice · Mock Interviews · AI Code Review · Interview Track · new APIs · new
schema · new LLM flows · new Mentor OS logic · new recommendation logic.

## Exit gate

The final `launch-acceptance-report.md` maps each exit criterion → evidence link.
Unresolved criticals block closure; the sprint does not close on assertion.
