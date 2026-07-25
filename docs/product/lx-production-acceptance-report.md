# Production Acceptance Report — Learner Architecture (Gate LX closure)

**Date:** 2026-07-26 · **Verdict: ACCEPTED — Gate LX CLOSED.**
Production serves the canonical hierarchy `Technology ▸ Domain ▸ Framework ▸ Learning Path ▸
Lesson` on every learner surface, with learner data proven untouched.

## What shipped

| Half | Content | Evidence |
|---|---|---|
| Code (PR #25, `70b615b`) | Flat learner endpoint `GET /content/technologies/{slug}/frameworks` removed; search breadcrumbs emit the full 4-level chain; learner library hides technologies with zero published lessons; both path-pickers migrated (learner → projection flatten, admin → admin endpoints); migration script + runbook committed | CI green → CD deploy green |
| Data (on the box) | `python -m app.scripts.reparent_canonical_hierarchy --commit`: **FastAPI → Python ▸ Web Development**, **React → JavaScript ▸ Frontend Development**, **ASP.NET Core → .NET ▸ Web Development** — one idempotent pass, D9 asserted per item | script output, projection probes below |

## Safety evidence (production-data-safety rule)

1. **Verified backup first:** `~/backups/practiceai-20260725T203843Z.dump`, restored into a
   scratch DB and count-matched against live **exactly** (users 21, lesson_progress 1,
   exercise_attempts 11, content_items 140, exercises 1377) before any write.
2. **Learner-data invariance:** 12-metric before/after snapshot
   (users, progress, completed, attempts, orphaned-attempts, content, published, exercises,
   bookmarks, notes, notifications, chat) — **diff EMPTY**. XP/streak/resume/roadmap/unlocks/
   recommendations are derived from these tables (ADR 0021), so they are covered by construction.
3. **Rollback recorded:** one `UPDATE domains SET parent_domain_id = NULL WHERE id = …` per item,
   printed by the script and preserved in the run log.

## Validation (on production data)

- **Curriculum gates** (`validate_curriculum --all-fastapi`): all paths PASS, 0 gate, 0 warn.
- **Pool** (`validate_pool`): 0 errors.
- **Quality audit** (`path_quality_report --all`): 140 lessons, 1377 exercises,
  **0 deterministic issues outstanding**.

## Projection verification (live API)

- `python`: `fundamentals` + `web-development ▸ fastapi` ✅
- `javascript`: `javascript-fundamentals` + `frontend-development ▸ react` ✅
- `dotnet`: `web-development ▸ aspnet-core` ✅
- Search `q=fastapi`: breadcrumb `Python ▸ Web Development ▸ FastAPI ▸ <path>` ✅
- Retired flat endpoint: **404** ✅

## Browser walkthrough — `frontend/e2e/prod-acceptance.spec.ts`, **12/12 passed**

Desktop (Chrome) + mobile (iPhone SE, 375px), against `https://praxis924.com`:

| # | Scenario |
|---|---|
| 1 | Guest browse Python ▸ Web Development ▸ FastAPI ▸ path ▸ lesson (FastAPI card renders *inside* the Web Development section) |
| 2 | Guest browse JavaScript ▸ Frontend Development ▸ React |
| 3 | Guest browse .NET ▸ Web Development ▸ ASP.NET Core |
| 4 | Search results show the full ancestry chain in the UI |
| 5 | Legacy `/learn/technologies/{slug}` redirects into canonical Browse |
| 6 | New learner: register → 6-step onboarding → dashboard → canonical lesson open → roadmap → progress, zero uncaught page errors |

Walkthrough writes: two labeled accounts (`lx-walkthrough-{desktop,mobile}@praxis924.com`) via
the real signup — created **after** the invariance proof; safe to delete anytime.

## Notes & residuals (non-blocking)

- Prod needed **CREATE-branch** on all three items (no leftover rows); the soft-deleted-branch
  hazard was dev-only, but the script guards both — see the runbook
  (`docs/ops/lx-prod-migration-runbook.md`).
- `.NET` legitimately appears in the learner library (6 published ASP.NET lessons on prod).
- Backend email validation rejects reserved TLDs (`.test`) — prod test accounts must use a real
  domain; dev walkthrough seeds are unaffected (script-inserted).
- Item 3 of the hierarchy plan (`javascript-fundamentals` slug tidy) remains optional/deferred.
- Pre-existing, unrelated: ~32 env-dependent Lucy/review test failures in local runs (CI green).

## Sequencing unlocked

Gate LX closed ⇒ **React P3 release** is next (CCSS sync → publish → prod verification, with a
fresh verified backup), then React P4 / Next.js — every future curriculum inherits the canonical
hierarchy with zero per-course work.
