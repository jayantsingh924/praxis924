# Praxis924 — Documentation

> 🆕 **New here?** → **[Developer Handbook](getting-started/handbook.md)** (clone → first PR)
> 📍 **Whole project on one page?** → **[project-plan.md](project-plan.md)**
> 🧭 **Lost?** → **[Where should I look?](where-to-look.md)** · **[System map](system-map.md)**

There are four ways into these docs. Pick the one that matches how you think: **read it as a book**,
**jump by kind**, **see the whole system**, or **check where we are right now**.

**Every file lives where it always did.** The book below is a *route*, not a relocation — section
headings are reading lists that point into the existing folders.

---

## 📖 Read it as a book (01 → 10)

### 01 · Getting Started
**[getting-started/](getting-started/README.md)** — orientation · **[Developer Handbook](getting-started/handbook.md)** — clone → first PR ·
**[Everyday commands](getting-started/commands.md)** — every `make` target ·
**[Move to a new machine](getting-started/new-machine.md)** — same code, secrets and data on another computer
[`README.md`](../README.md) (run it) · [`.github/CONTRIBUTING.md`](../.github/CONTRIBUTING.md) (conventions + contribution guide) ·
[system-map.md](system-map.md) · [architecture/folder-structure-and-strategy.md](architecture/folder-structure-and-strategy.md)

### 02 · Product
[product/experience-manifesto.md](product/experience-manifesto.md) — **experience-phase design lens** (read before UX debates) ·
[product/prd-and-vision.md](product/prd-and-vision.md) · [product/srs.md](product/srs.md) ·
[product/user-stories.md](product/user-stories.md) · [product/roadmap-and-sprints.md](product/roadmap-and-sprints.md)
Feature specs: [features/build-journal.md](features/build-journal.md) ·
[features/content-pool.md](features/content-pool.md) ·
[features/direct-messaging.md](features/direct-messaging.md) · [features/pwa.md](features/pwa.md) ·
[features/seo-and-marketing-site.md](features/seo-and-marketing-site.md)

### 03 · Architecture
[architecture/system-architecture.md](architecture/system-architecture.md) ·
[architecture/architecture-design.md](architecture/architecture-design.md) ·
[architecture/database-design.md](architecture/database-design.md) ·
[architecture/api-design.md](architecture/api-design.md) ·
[architecture/content-v2.md](architecture/content-v2.md) ·
[architecture/content-vocabulary.md](architecture/content-vocabulary.md) ·
[architecture/domain-design-rules.md](architecture/domain-design-rules.md) ·
[architecture/codebase-report.md](architecture/codebase-report.md) ·
[architecture/content-lifecycle-audit.md](architecture/content-lifecycle-audit.md) — where content
enters, who owns it, what survives the pool (measured 2026-08-13)

### 04 · Development
[`.github/CONTRIBUTING.md`](../.github/CONTRIBUTING.md) — the contribution guide · [openspec-guide.md](openspec-guide.md) — propose before coding ·
[decisions/README.md](decisions/README.md) — all 33 ADRs · [ops/migration.md](ops/migration.md) — schema changes ·

### 05 · Testing
**[getting-started/testing.md](getting-started/testing.md)** — run the tests: `make check` / `make verify`, what each check covers ·
[ops/testing-policy.md](ops/testing-policy.md) — how much to verify, when (binding) ·
[plans/e2e-automation-testing-system.md](plans/e2e-automation-testing-system.md) 🧊 — the frozen E2E blueprint ·
[project-plan.md §5.14](project-plan.md) — what is and isn't covered today

### 06 · Deployment
[ops/production-deployment.md](ops/production-deployment.md) ·
[ops/ci-cd-ghcr-offloading.md](ops/ci-cd-ghcr-offloading.md) ·
[plans/aws-ec2-deployment-plan.md](plans/aws-ec2-deployment-plan.md) ·
[ops/nginx/praxis924.conf](ops/nginx/praxis924.conf) — canonical host config

### 07 · Operations
[ops/sre-troubleshooting-playbook.md](ops/sre-troubleshooting-playbook.md) — start here in an incident ·
[ops/ec2-server-inventory.md](ops/ec2-server-inventory.md) ·
[ops/cloudwatch-monitoring.md](ops/cloudwatch-monitoring.md) ·
[ops/seq-structured-logging.md](ops/seq-structured-logging.md) — request IDs, structured logs, the Seq sink ·
[ops/python-fundamentals-production-migration-runbook.md](ops/python-fundamentals-production-migration-runbook.md) ·
[postmortems/](postmortems/)

### 08 · AI
[architecture/ai-system.md](architecture/ai-system.md) — the canonical AI reference ·
[architecture/prompts.md](architecture/prompts.md) — where prompts live, how to change them ·
[architecture/langfuse.md](architecture/langfuse.md) — LLM tracing, cost, the AI usage panel ·
[ADR 0003](decisions/0003-llm-provider-priority-and-failover.md) provider failover ·
[ADR 0004](decisions/0004-dbos-durable-generation-workflow.md) DBOS generation ·
[ADR 0007](decisions/0007-redis-llm-response-cache.md) response cache ·
[ADR 0009](decisions/0009-langgraph-over-a-runnable-never-native-providers.md) never native providers ·
[ADR 0001](decisions/0001-postgres-pgvector-for-rag.md) pgvector for RAG

### 09 · Curriculum
[architecture/content-v2.md](architecture/content-v2.md) — the hierarchy ·
[features/content-pool.md](features/content-pool.md) ·
[product/ai-engineering-curriculum.md](product/ai-engineering-curriculum.md) ·
ADRs [0010](decisions/0010-exercise-identity-slot-key-vs-uuid.md)–[0015](decisions/0015-content-pool-is-the-canonical-faithful-curriculum-store.md) — the curriculum contract ·
[plans/v2-curriculum-taxonomy-brief.md](plans/v2-curriculum-taxonomy-brief.md) ·
[plans/ai-content-qa-and-taxonomy-check.md](plans/ai-content-qa-and-taxonomy-check.md) ·
[curriculum/generator-improvements-backlog.md](curriculum/generator-improvements-backlog.md) ·
[content-verification/](content-verification/)

### 10 · Future
[product/mentor-engine-vision.md](product/mentor-engine-vision.md) 🧊 ·
[plans/learner-intelligence-mentor-engine-design.md](plans/learner-intelligence-mentor-engine-design.md) 🧊 ·
[plans/knowledge-system.md](plans/knowledge-system.md) 🧊 ·
[plans/aws-scaling-and-cost-model.md](plans/aws-scaling-and-cost-model.md) ·
[plans/coding-mentor-future-work.md](plans/coding-mentor-future-work.md) · [backlog.md](backlog.md)

> 🧊 = **design frozen**: the blueprint is complete, implementation is deliberately deferred, and it
> blocks nothing. All frozen designs are indexed in the
> [Frozen Design Library](plans/knowledge-system.md) (§5.1).

---

## 🧭 Or jump by kind

Documentation is organized by **kind**, not by when it was written. Before adding a doc, pick the
folder whose question it answers:

| Folder | Answers | Lifespan |
| --- | --- | --- |
| [`architecture/`](architecture/) | "How is the system built, right now?" — system design, DB schema, API surface, repo layout. | Living — update in place |
| [`decisions/`](decisions/) | "Why did we build it that way, and what else did we consider?" — one ADR per significant technical choice. | Frozen once accepted — superseded by a new ADR, never edited to reverse a decision |
| [`product/`](product/) | "What are we building and for whom?" — PRD/vision, SRS, user stories, roadmap. | Evolves with product direction |
| [`features/`](features/) | "How does this one feature work end-to-end?" — one file per user-facing feature/subsystem. | Living — update when the feature changes |
| [`plans/`](plans/) | "What's the plan for a specific piece of work?" — point-in-time implementation/infra plans. Once executed, a plan is a historical record, not a source of truth. | Point-in-time — don't "keep current", supersede it |
| [`ops/`](ops/) | "How do I run/operate/fix this in production?" — runbooks, playbook, migration notes, the committed Nginx config. | Living — update after every incident |
| [`postmortems/`](postmortems/) | "What went wrong, and what did we change because of it?" | Frozen — a postmortem records a moment |
| [`getting-started/`](getting-started/) | "I'm new — where do I begin?" / "How do I run X?" — orientation, the Developer Handbook, everyday commands, the testing guide. | Living |

**Rule of thumb:** repo root = the handful of documents about the project *as a whole*
(`README.md`, `CLAUDE.md`, `CHANGELOG.md`). `docs/` = everything organized by kind.
`openspec/` = work not yet landed.

---

## 🔍 Or find a topic

**[Where should I look?](where-to-look.md)** routes a *task* ("change the DB schema", "debug prod",
"work on Lucy") to the doc that answers it — a decision tree plus a searchable lookup table.

*Per-topic hubs and a visual knowledge graph are designed but not built — Phase 2 of the
[Knowledge System blueprint](plans/knowledge-system.md).*

---

## 🗺️ Or see the whole system

**[System map](system-map.md)** — everything that runs, in one diagram, each box annotated with the
doc that describes it. Includes the deployment topology and the three real-time transports.

---

## 📍 Where we are right now

| Doc | What it answers | Cadence |
| --- | --- | --- |
| **[project-plan.md](project-plan.md)** | The canonical tracker: done / next / left, the phase model, the Road-to-Beta gates, the security tracker, and the readiness matrix. | Updated whenever a tracked item starts or finishes |
| [project-status.md](project-status.md) | The weekly snapshot — percentages, feature matrix, known issues. | Point-in-time |
| [backlog.md](backlog.md) | Per-item technical detail: risk, sequencing, migration notes. | Living |
| [`CHANGELOG.md`](../CHANGELOG.md) | What shipped, and when. | Per release |

---

## Conventions

- **File names**: kebab-case, no numeric prefixes (`database-design.md`, not `04_database_design.md`).
  Ordering within a folder doesn't matter; findability by name does.
- **Cross-linking**: relative paths, e.g. `[database-design.md](architecture/database-design.md)`.
- **New significant technical decision** → add an ADR in `decisions/` (see its README for the
  template) *and* update the relevant `architecture/` doc. The ADR captures the *why*; the
  architecture doc captures the current *what*.
- **New feature with real surface area** (routes + UI + tables) → a file under `features/`, and
  extend `architecture/database-design.md` / `api-design.md` rather than duplicating schema or
  endpoint details inside the feature doc.
- **Spec-driven proposals** live in `openspec/`, not here — see [openspec-guide.md](openspec-guide.md).
  `openspec/` is where a change is *proposed and landed*; `docs/` is where the *result* is recorded.
- **Deferring work?** One row in [backlog.md](backlog.md) so it isn't lost. Substantial items also
  get an OpenSpec change; the backlog row links to it.
- **Adding a navigation doc?** It links, it never duplicates. If you find yourself explaining
  something on [where-to-look.md](where-to-look.md) or [system-map.md](system-map.md), it belongs in
  the destination doc instead.
