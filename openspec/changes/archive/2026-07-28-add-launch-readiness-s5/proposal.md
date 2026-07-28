# Lucy Everywhere — Sprint 5: launch readiness

## Why

Sprints 0–4 completed Lucy's presence across the learner journey. Sprint 5 builds no
feature. Its single objective, per the owner's directive:

> **"Praxis924 should feel like a launch-ready AI Mentor Platform."**

The sprint closes only when the exit criteria hold, each verified WITH EVIDENCE:
browser walkthrough passes on desktop and mobile; no critical UX or accessibility issue
remains; the beta checklist is complete; production safety gates are satisfied; and the
platform can honestly be presented as *"An AI Mentor Platform powered by Lucy."*
Any critical issue found is fixed before the sprint closes.

## What changes

Audits and fixes only — no new APIs, schema, LLM flows, Mentor OS logic, or
recommendation logic (all explicitly out of scope, as are Guided Practice, Mock
Interview changes, AI Code Review, and Interview Track):

1. **UX polish + empty-state audit** across all major learner flows — every screen
   meaningful and honest when empty (no blank walls, no fabricated content).
2. **Responsive audit** at 320px / 375px / tablet / desktop.
3. **Accessibility audit** — keyboard navigation, focus states, ARIA on interactive
   Lucy surfaces, contrast.
4. **Performance audit** — bundle review, unnecessary re-render patterns, request
   waterfalls on the dashboard (the heaviest Lucy surface).
5. **Lucy tone & presence consistency review** — one voice, ADR 0023 compliant, across
   every surface shipped in S1–S4.
6. **Production walkthrough** — the end-to-end learner journey against production.
7. **Beta launch checklist** incl. **production backups scheduling/runbook
   verification** (the §4 tracker item; any production write remains owner-gated).
8. **Cross-browser smoke** (Chromium + WebKit via Playwright projects).

## Deliverables

Sprint 5 OpenSpec (this change) · UX audit report · accessibility report · performance
report · beta readiness checklist · production walkthrough evidence · final launch
acceptance report — all under `docs/ops/launch/`.

## Impact

- Affected specs: `platform-quality` (new capability — the launch-readiness bar as
  testable requirements)
- Affected code: fix-only diffs in `frontend/src/**` (and docs). Backend changes only
  if an audit finds a critical defect.
- Affected docs: `docs/ops/launch/*`, `docs/project-plan.md` (§4 backups item),
  `docs/ops/backups-runbook` verification
