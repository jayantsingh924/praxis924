# Where should I look?

> **Routes intent → destination.** You know what you want to *do*; this page tells you which doc
> answers it. It deliberately **never re-explains the destination** — if you find an explanation
> here instead of a link, that is a bug in this page.
>
> **Last reviewed:** 2026-12-20 · Companions: [System map](system-map.md) · [Docs index](README.md)

---

## The tree

```mermaid
flowchart TD
  Q{"What do you<br/>need to do?"} --> A["Change or read an **API**"]
  Q --> B["Change the **DB schema**"]
  Q --> C["Work on **AI / Lucy / RAG**"]
  Q --> D["**Deploy**, or fix a deploy"]
  Q --> E["**Debug prod** / handle an incident"]
  Q --> F["Add a **feature**"]
  Q --> G["Understand **why** it is this way"]
  Q --> H["Find **what's left** / a known issue"]
  Q --> I["Work on the **curriculum**"]
  Q --> J["Just **start** — I'm new"]

  A --> A1["architecture/api-design.md<br/>+ backend/app/domains/*/api/"]
  B --> B1["architecture/database-design.md<br/>+ domains/*/models/ + ops/migration.md"]
  C --> C1["architecture/ai-system.md<br/>+ ADR 0003/0004/0007/0009"]
  D --> D1["ops/production-deployment.md<br/>+ plans/aws-ec2-deployment-plan.md"]
  E --> E1["ops/sre-troubleshooting-playbook.md<br/>+ postmortems/*"]
  F --> F1["openspec-guide.md → features/*<br/>+ api & database design docs"]
  G --> G1["decisions/ (ADRs)"]
  H --> H1["project-plan.md + backlog.md"]
  I --> I1["architecture/content-v2.md<br/>+ ADR 0010-0015 + content pool"]
  J --> J1["getting-started/handbook.md"]
```

---

## The same routes, as a table

Searchable form of the tree above. **Start at the first column.**

| I need to… | Go here | Then |
| --- | --- | --- |
| **Start from zero — clone to first PR** | [getting-started/handbook.md](getting-started/handbook.md) | [system-map.md](system-map.md), [Contributing](../.github/CONTRIBUTING.md) |
| **See the whole project on one page** | [project-plan.md](project-plan.md) | [project-status.md](project-status.md) for the weekly snapshot |
| **Understand what runs, in 2 minutes** | [system-map.md](system-map.md) | [architecture/system-architecture.md](architecture/system-architecture.md) |
| **Change or read an API** | [architecture/api-design.md](architecture/api-design.md) | `backend/app/domains/<domain>/api/` — routers stay thin, logic goes in that domain's `services/` |
| **Change the DB schema** | [architecture/database-design.md](architecture/database-design.md) | [ADR 0002](decisions/0002-hybrid-schema-migrations.md) (new table = `create_all`, alter = Alembic), [ops/migration.md](ops/migration.md) |
| **A migration is failing / the stamp looks wrong** | [ops/sre-troubleshooting-playbook.md](ops/sre-troubleshooting-playbook.md) — Play 5 | [ops/migration.md](ops/migration.md) |
| **Work on AI, providers** | [architecture/ai-system.md](architecture/ai-system.md) | [ADR 0003](decisions/0003-llm-provider-priority-and-failover.md) (failover), [ADR 0007](decisions/0007-redis-llm-response-cache.md) (cache) |
| **Change or add a prompt** | [architecture/prompts.md](architecture/prompts.md) | [architecture/langfuse.md](architecture/langfuse.md) to compare versions |
| **See LLM traces, cost, which prompt ran** | [architecture/langfuse.md](architecture/langfuse.md) | The admin dashboard's AI usage panel |
| **Run the app / a command** | [getting-started/commands.md](getting-started/commands.md) | `make` prints the list |
| **Set up my work on another computer** | [getting-started/new-machine.md](getting-started/new-machine.md) | [getting-started/commands.md](getting-started/commands.md) |
| **Run the tests / check before a PR** | [getting-started/testing.md](getting-started/testing.md) | [ops/testing-policy.md](ops/testing-policy.md) — how much, when |
| **Work on Lucy (the AI Teacher chat)** | [AI system architecture](architecture/ai-system.md) | [ADR 0009](decisions/0009-langgraph-over-a-runnable-never-native-providers.md) — native provider classes are **banned** and CI enforces it |
| **Work on RAG / embeddings** | [architecture/ai-system.md](architecture/ai-system.md) | [ADR 0001](decisions/0001-postgres-pgvector-for-rag.md) |
| **Work on lesson generation** | [ADR 0004](decisions/0004-dbos-durable-generation-workflow.md) (DBOS) | [plans/ai-content-qa-and-taxonomy-check.md](plans/ai-content-qa-and-taxonomy-check.md) |
| **Work on the curriculum / content model** | [architecture/content-v2.md](architecture/content-v2.md) | [ADR 0011](decisions/0011-content-v2-domain-hierarchy.md), [architecture/domain-design-rules.md](architecture/domain-design-rules.md), [architecture/content-vocabulary.md](architecture/content-vocabulary.md) |
| **Change exercises / regenerate a lesson** | [ADR 0010](decisions/0010-exercise-identity-slot-key-vs-uuid.md) — **read before touching this**; `slot_key` is business identity and regeneration must not destroy learner history | [ADR 0012](decisions/0012-approved-curriculum-is-source-of-truth-regeneration-is-exploratory.md), [ADR 0013](decisions/0013-coverage-principle-four-section-rubric-is-a-pinned-contract.md) |
| **Ship curriculum to production** | [ADR 0014](decisions/0014-local-generates-production-receives-frozen-layers.md) | [ops/python-fundamentals-production-migration-runbook.md](ops/python-fundamentals-production-migration-runbook.md) |
| **Deploy / fix a deploy** | [ops/production-deployment.md](ops/production-deployment.md) | [ops/ci-cd-ghcr-offloading.md](ops/ci-cd-ghcr-offloading.md), [plans/aws-ec2-deployment-plan.md](plans/aws-ec2-deployment-plan.md) |
| **Debug production / an incident** | [ops/sre-troubleshooting-playbook.md](ops/sre-troubleshooting-playbook.md) | [postmortems/](postmortems/), [ops/ec2-server-inventory.md](ops/ec2-server-inventory.md) |
| **Set up or read monitoring** | [ops/cloudwatch-monitoring.md](ops/cloudwatch-monitoring.md) | [project-plan.md §4](project-plan.md) for what's still missing |
| **Add a feature** | [openspec-guide.md](openspec-guide.md) — propose before coding | then [features/](features/) + the api/database design docs |
| **Understand *why* something is the way it is** | [decisions/README.md](decisions/README.md) — the ADR index | ADRs are frozen once accepted; supersede, never edit to reverse |
| **Know what's left / find a known issue** | [project-plan.md](project-plan.md) | [backlog.md](backlog.md) for per-item detail |
| **Work on the public site / SEO** | [features/seo-and-marketing-site.md](features/seo-and-marketing-site.md) — **§5 before touching `NEXT_PUBLIC_SITE_URL`** | |
| **Write a blog post / Instagram slides** | [features/build-journal.md](features/build-journal.md) | |
| **Work on messaging / notifications** | [features/direct-messaging.md](features/direct-messaging.md) | [system-map.md §3](system-map.md) — three transports, don't confuse them |
| **Work on the PWA / push** | [features/pwa.md](features/pwa.md) | |
| **Read the long-form codebase report** | [architecture/codebase-report.md](architecture/codebase-report.md) | |
| **See a design we froze for later** | [plans/knowledge-system.md §5.1](plans/knowledge-system.md) — the Frozen Design Library | |

---

## Rules of thumb

- **Root = the project as a whole.** [`README.md`](../README.md) (run it),
  [Contributing](../.github/CONTRIBUTING.md) (conventions), [`CHANGELOG.md`](../CHANGELOG.md) (what changed).
- **`docs/` = organized by kind.** Not by date — see the folder table in [README.md](README.md).
- **`openspec/` = work not yet landed.** Proposals live there; results are recorded in `docs/`.
- **Two things disagree?** The code wins over the doc, and an ADR wins over a description of
  behaviour. Then fix whichever was wrong — in the same session.

*Route missing? Add a row. This page is the cheapest doc in the repo to keep correct — it holds
links, not facts.*
