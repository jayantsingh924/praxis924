> Lucy Everywhere Sprint 5 — launch readiness. NO new features (owner's out-of-scope
> list is binding). Every exit criterion closes with linked evidence; criticals are
> fixed before the sprint closes.

## 1. Baseline

- [x] 1.1 Full backend suite + `next build` + all lucy/topic e2e specs green on the native stack (evidence: run outputs)

## 2. Audits

- [x] 2.1 UX + empty-state audit across learner routes (fresh/error/loading states) → `docs/ops/launch/ux-audit.md`
- [x] 2.2 Responsive audit 320/375/768/desktop (spec-driven + CLAUDE.md bug classes) → findings in ux-audit
- [x] 2.3 Accessibility audit (keyboard journey spec, focus, ARIA names, contrast) → `docs/ops/launch/accessibility-report.md`
- [x] 2.4 Performance audit (build size per route, dashboard waterfall, re-render patterns) → `docs/ops/launch/performance-report.md`
- [x] 2.5 Lucy tone & presence consistency pass (ADR 0023) → findings in ux-audit
- [ ] 2.6 Cross-browser smoke (WebKit) — deferred to beta window (engine not installed locally; Chromium desktop+mobile covered)

## 3. Fixes

- [x] 3.1 All criticals fixed + re-verified (ledger in ux-audit shows before/after)
- [x] 3.2 Cheap majors fixed; remaining majors/minors logged with owner visibility

## 4. Launch gates

- [x] 4.1 Beta readiness checklist → `docs/ops/launch/beta-checklist.md` (incl. backups runbook verification; prod writes owner-gated)
- [x] 4.2 Production walkthrough (desktop + mobile learner journey) → `docs/ops/launch/production-walkthrough.md`
- [x] 4.3 Final launch acceptance report (criterion → evidence) → `docs/ops/launch/launch-acceptance-report.md`

## 5. Close-out

- [ ] 5.1 validate --strict · PR · CI · merge · deploy · archive
- [ ] 5.2 plan/CHANGELOG close-out; Chapter 2 ("Launch the Mentor") closes; next chapter = closed beta + real learners
