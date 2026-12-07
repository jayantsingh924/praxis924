# Praxis924 — Platform v1 Foundation · Baseline Freeze Report

**Frozen:** 2026-07-26, immediately after **Gate LX closure** and immediately before the
**React P3 release**. This is the golden baseline: when React Native / Docker / Kubernetes / AWS
curricula land months from now, compare against THIS document to see what the foundation was —
and what was consciously deferred — the day new-curriculum work became routine.

## Completed modules (all production-verified)

| Module | State | Canonical record |
|---|---|---|
| Curriculum Engine | ✅ v1 complete (generation pipeline, review loops, exercise identity/slot_key, DBOS durability) | ADR 0010, `docs/architecture/ai-system.md` |
| Content Pool | ✅ canonical faithful store, export/import idempotent | ADR 0015, `docs/features/content-pool.md` |
| CCSS | ✅ v1.0 Stable, incremental-only against prod | ADR 0016 |
| Curriculum validation & CI gates | ✅ gates green on prod (140 lessons / 1377 exercises / 0 deterministic issues) | `app/scripts/validate_curriculum`, `path_quality_report`, `ci_content_gate` |
| FastAPI Curriculum V1 | ✅ 8 paths / 48 lessons, published, tag `fastapi-v1` | `docs/curriculum/releases.md` |
| Mentor OS v1 | ✅ engine complete & frozen (experience layer is future work) | ADR 0018 + Amendment 1, `docs/plans/mentor-os-STATUS.md` |
| Learner Architecture V1 | ✅ Gate LX **CLOSED 2026-07-26** — canonical hierarchy live on every learner surface | ADR 0021, `docs/product/lx-production-acceptance-report.md` |

## Production snapshot (2026-07-26)

| Fact | Value |
|---|---|
| Deployed SHA (box) | `70b615b` (PR #25 — LX production completion, code half) |
| Hierarchy data | Canonical: FastAPI → Python ▸ Web Development; React → JavaScript ▸ Frontend Development; ASP.NET Core → .NET ▸ Web Development (migrated 2026-07-26, invariance diff EMPTY) |
| Content | **140 published lessons, 1377 exercises** — python 110 published / 15 paths, javascript 24 / 4 paths, dotnet 6 / 1 path |
| Users | 23 (21 organic + 2 labeled `lx-walkthrough-*@praxis924.com` accounts) |
| Learner data | 1 lesson_progress, 11 exercise_attempts, 0 orphaned, 0 bookmarks, 0 notes |
| Backup of record | `~/backups/practiceai-20260725T203843Z.dump` (restore-verified) |
| Acceptance | Prod walkthrough 12/12 desktop+mobile (`frontend/e2e/prod-acceptance.spec.ts`) |
| Infra | Self-hosted Docker Compose behind a TLS reverse proxy; environment-specific details stay in private operations notes |

## Known technical debt (accepted at freeze)

- **4-level schema vs 5-level canonical model** — Framework(library) is *stored* as a leaf Domain,
  Learning Path as a `Framework` row. Known storage workaround, first-class entities are a future
  schema change (`canonical-product-decisions.md` §3).
- **ADR 0017 Integrity subsystem** — designed, not implemented.
- Hierarchy plan **Item 3**: optional `javascript-fundamentals` slug tidy.
- `standardize-db-schema` OpenSpec change (enums→strings, JSON→JSONB, naming) — open.
- ~32 env-dependent Lucy/review test failures in local (non-Docker) runs; CI is green.
- Explain-code still on legacy ad-hoc SSE (`shared/api/stream.ts`) — migrate when its backend moves.
- Pydantic class-based `config` deprecation warnings across schemas (V3 removal horizon).

## Known operational risks (accepted at freeze — §4 of project-plan is the tracker)

- **No scheduled backups; no offsite (S3) copy.** Backups are manual; DB lives on the single
  root EBS volume — instance loss = data loss. *Highest-priority operational gap.*
- Terraform skeleton exists but was never applied — no IaC safety net over the live box.
- Host nginx config can drift from the committed copy on a server rebuild (`/api` slash trap,
  WS block).
- Monitoring/alerting, rate limiting, secrets management: per Gate 3 / §4 tracker, incomplete.
- CD redeploys prod on ANY push to `main`, including docs-only commits.

## Known deferred features

- Mentor OS experience layer ("Lucy Experience") — engine frozen, product/UX phase not started.
- Learner recommendations beyond the Learning State Model's current derivations.
- 2 walkthrough accounts on prod — delete at will.

## Sequencing from this baseline (owner, 2026-07-26)

React P3 → React P4 → React complete → Next.js → React Native → Docker → Kubernetes → AWS.
Every release: verified backup → CCSS sync → publish → prod verification (the runbook pattern
proven by Gate LX closure). New curricula inherit the canonical hierarchy with zero per-course
presentation work — that is what this freeze certifies.
