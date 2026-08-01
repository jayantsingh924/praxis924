# Beta readiness checklist (Sprint 5)

**Date:** 2026-07-28 · Status legend: ✅ verified · ⚠️ open (owner-gated) · 📋 logged

## Product

- [x] ✅ Lucy Everywhere S0–S4 live in production (PRs #32–#35, deploys health-checked)
- [x] ✅ Empty-state honesty across 11 learner routes (launch-readiness sweep, exit 0)
- [x] ✅ 320px responsive floor holds; 375px is the standing e2e project
- [x] ✅ Keyboard journey: no traps; Lucy anchor reachable
- [x] ✅ Lucy tone consistency (ADR 0023 pass, single copy home)
- [x] ✅ e2e portfolio green: onboarding, lesson loop, dashboard, continuity, topic
      practice, launch sweep (desktop + mobile)

## Engineering

- [x] ✅ CI green on main; deploys health-checked; migration drift + preflight guards active
- [x] ✅ Backend baseline 715 passed (31 known env-only local failures; CI authoritative)
- [x] ✅ Production build type-check gate ON; bundle reviewed (performance-report)
- [x] ✅ robots.txt correct in prod (Allow / ; admin disallowed); site + API 200

## Production safety

- [x] ✅ DB safety rules binding (no reset/truncate; incremental only; ask-rules for prod writes)
- [x] ✅ Disaster-recovery runbook exists (`docs/ops/disaster-recovery-runbook.md`)
- [ ] ⚠️ **Scheduled DB backups NOT yet running** (inventory §10 issue #1: root-volume
      Docker pgdata, no cron). **Owner-gated production window required** to install the
      backup cron + off-box copy per the DR runbook. THE one open pre-beta gate.
- [ ] 📋 CloudWatch monitoring per `docs/ops/cloudwatch-monitoring.md` (partially in
      place; alarm review recommended during the backup window)

## Post-beta logged (non-blocking)

- 📋 L-1 axios abort rejection filter · L-2 sidebar aria-labels · presence fetch dedup ·
  axe-core full pass · www→apex 301
