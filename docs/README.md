# Praxis924 Docs

## Start here — where does anything live?

Documentation sits in two places, and the split is deliberate:

| I want to… | Go to |
| --- | --- |
| **See the whole plan — done / next / left, start→beta→future, on one page** | **[`project-plan.md`](project-plan.md)** (the canonical work tracker) |
| Run the project / understand it in 5 minutes | [`README.md`](../README.md) (repo root) |
| Work on the code as an AI agent or new dev — conventions, gotchas, traps | [`CLAUDE.md`](../CLAUDE.md) (repo root) |
| Understand anything AI/LLM — providers, prompts, RAG, cost | [`architecture/ai-system.md`](architecture/ai-system.md) |
| Know what's built, tested, blocked, and shipping next | [`project-status.md`](project-status.md) |
| Read a deep codebase-grounded architecture report | [`architecture/codebase-report.md`](architecture/codebase-report.md) |
| See what changed and when | [`CHANGELOG.md`](../CHANGELOG.md) (repo root) |
| Know what's left to build | [`backlog.md`](backlog.md) |
| Propose a *new* change before coding it | `openspec/` — see [openspec-guide.md](openspec-guide.md) |
| Contribute / report a vulnerability | [`.github/CONTRIBUTING.md`](../.github/CONTRIBUTING.md), [`.github/SECURITY.md`](../.github/SECURITY.md) |
| Everything else — design, decisions, ops, features | the folders below |

**Rule of thumb:** repo root = the handful of documents you read *about the project as a whole*.
`docs/` = everything organized by kind. `openspec/` = work not yet landed.

## The `docs/` folders

Documentation is organized by **kind**, not by when it was written. Before adding a new doc, pick
the folder whose question it answers:

| Folder | Answers | Lifespan |
| --- | --- | --- |
| [`architecture/`](architecture/) | "How is the system built, right now?" — system design, DB schema, API surface, repo layout. Kept in sync with the code; treat as living documents. | Living — update in place |
| [`decisions/`](decisions/) | "Why did we build it that way, and what else did we consider?" — one Architecture Decision Record (ADR) per significant technical choice. | Frozen once accepted — superseded by a new ADR, never edited to reverse a decision |
| [`product/`](product/) | "What are we building and for whom?" — PRD/vision, SRS, user stories, roadmap. | Evolves with product direction |
| [`features/`](features/) | "How does this one feature work end-to-end?" — one file per user-facing feature/subsystem (e.g. content pool). | Living — update when the feature changes |
| [`plans/`](plans/) | "What's the plan for a specific piece of work?" — point-in-time implementation/infra plans (e.g. AWS EC2 deployment plan). Once executed, a plan is a historical record, not a source of truth — check the code/architecture docs for current state. | Point-in-time — don't "keep current," supersede with a new plan or fold learnings into `architecture/`/`ops/` |
| [`ops/`](ops/) | "How do I run/operate/fix this in production?" — deployment runbook, SRE troubleshooting playbook, migration notes, the committed Nginx config. | Living — update after every incident or process change |

## Conventions

- **File names**: kebab-case, no numeric prefixes (`database-design.md`, not `04_database_design.md`).
  Ordering within a folder doesn't matter; findability by name does.
- **Cross-linking**: link with relative paths from repo root, e.g.
  `[docs/architecture/database-design.md](architecture/database-design.md)`.
- **New significant technical decision** (new datastore, new provider, new framework, reversing a
  prior decision, etc.) → add an ADR in `decisions/` (see its README for the template) *and*
  update the relevant `architecture/` doc to reflect the resulting state. The ADR captures the
  *why*; the architecture doc captures the *current what*.
- **New feature with real surface area** (new API routes + UI + DB tables) → add a file under
  `features/`, and extend `architecture/database-design.md` / `architecture/api-design.md` rather
  than duplicating schema/endpoint details inside the feature doc — link to them instead.
- Spec-driven change proposals (OpenSpec: proposal → design → tasks → delta specs) live in
  `openspec/`, not here — see `CLAUDE.md`'s "Spec-driven changes (OpenSpec)" section. `openspec/`
  is the workflow for *proposing and landing* a change; `docs/` is where the *result* is recorded
  for long-term reference. New to OpenSpec? Start with the beginner's guide:
  [openspec-guide.md](openspec-guide.md).
- **Deferring work?** Any task you decide to do later — a refactor, a follow-up, a known gap — gets
  one row in **[backlog.md](backlog.md)** so it isn't lost. Substantial items also get a full
  OpenSpec change under `openspec/changes/`; the backlog row links to it. This is the one place
  future engineering work is tracked.

## Index

- **[project-plan.md](project-plan.md)** — 📍 the canonical work tracker: the whole arc on one page
  (done / next / left), the phase model, the ordered **Road to Beta** gates, and a dedicated
  **Security & Hardening** tracker. Kept current during development (see the maintenance rule in
  [`CLAUDE.md`](../CLAUDE.md)). Links out to the detail docs below rather than duplicating them.
- **[backlog.md](backlog.md)** — 📋 the engineering backlog: the single index of planned/deferred
  technical work (refactors, migrations, follow-ups). Start here for "what's left to do."
- **[openspec-guide.md](openspec-guide.md)** — beginner's guide to the OpenSpec spec-driven workflow
  (specs vs changes, the propose → apply → sync → archive loop, delta-spec syntax, a worked example)
- **[project-status.md](project-status.md)** — what's built, tested, blocked, and shipping next
- **architecture/** — [system-architecture.md](architecture/system-architecture.md),
  [architecture-design.md](architecture/architecture-design.md),
  [database-design.md](architecture/database-design.md),
  [api-design.md](architecture/api-design.md),
  [folder-structure-and-strategy.md](architecture/folder-structure-and-strategy.md),
  [ai-system.md](architecture/ai-system.md) (canonical AI/LLM reference: providers, prompts,
  generation pipeline, RAG, embeddings, cost),
  [codebase-report.md](architecture/codebase-report.md) (long-form codebase-grounded report)
- **decisions/** — [README.md](decisions/README.md) (ADR index + template)
- **product/** — [prd-and-vision.md](product/prd-and-vision.md), [srs.md](product/srs.md),
  [user-stories.md](product/user-stories.md), [roadmap-and-sprints.md](product/roadmap-and-sprints.md),
  [ai-engineering-curriculum.md](product/ai-engineering-curriculum.md),
  [mentor-engine-vision.md](product/mentor-engine-vision.md) (**vision / not started** — the future
  Learner Intelligence & Mentor Engine; `Skill` as the central entity; living info-gathering doc)
- **features/** — [content-pool.md](features/content-pool.md), [pwa.md](features/pwa.md),
  [direct-messaging.md](features/direct-messaging.md) (real-time DMs — mutual-follow gate, the
  WebSocket + Redis backplane, unread/read receipts, the floating ChatDock),
  [seo-and-marketing-site.md](features/seo-and-marketing-site.md) (public landing/contact/legal pages,
  metadata, robots/sitemap, structured data, analytics — **read §5 before touching `NEXT_PUBLIC_SITE_URL`**)
- **plans/** — [aws-ec2-deployment-plan.md](plans/aws-ec2-deployment-plan.md),
  [aws-scaling-and-cost-model.md](plans/aws-scaling-and-cost-model.md),
  [ai-content-qa-and-taxonomy-check.md](plans/ai-content-qa-and-taxonomy-check.md),
  [learner-intelligence-mentor-engine-design.md](plans/learner-intelligence-mentor-engine-design.md)
  (**design / not started** — code-grounded design for the Mentor Engine's foundational slice: skill
  graph → mastery engine (BKT × decay) → daily plan; pairs with the product vision doc)
- **ops/** — [production-deployment.md](ops/production-deployment.md),
  [sre-troubleshooting-playbook.md](ops/sre-troubleshooting-playbook.md),
  [migration.md](ops/migration.md), [nginx/praxis924.conf](ops/nginx/praxis924.conf),
  [ci-cd-ghcr-offloading.md](ops/ci-cd-ghcr-offloading.md),
  [ec2-server-inventory.md](ops/ec2-server-inventory.md) (full audit of the prod box: instance, storage, docker, TLS, backups, known issues),
  [cloudwatch-monitoring.md](ops/cloudwatch-monitoring.md) (CloudWatch agent config, verification, alarm/SNS runbook, gotchas) + [cloudwatch/amazon-cloudwatch-agent.json](ops/cloudwatch/amazon-cloudwatch-agent.json) (canonical agent config)
