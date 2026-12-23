# Living System Map — what actually runs

> **The running system in one diagram.** Every box names the doc that describes it, so you can go
> from "what is this?" to the authoritative page in one click. Read this before your first change.
>
> **This map holds links, not facts.** When a component's behaviour changes, update *its* doc — this
> page only changes when a **box appears, disappears, or is rewired**.
>
> **Last reviewed:** 2026-12-20 · Companion: [Where should I look?](where-to-look.md)

---

## 1. The whole system

```mermaid
flowchart LR
  U["👤 Learner / Admin"] --> FE["Next.js 16 frontend :3000<br/>App Router · React 19 · Zustand<br/>📄 architecture/system-architecture"]
  FE -->|"REST · AG-UI SSE · WebSocket"| BE["FastAPI backend :8000<br/>domains/*: api → services → repositories<br/>📄 architecture/api-design"]

  BE --> DB[("PostgreSQL 16 + pgvector<br/>content · progress · chat · messaging<br/>📄 architecture/database-design")]
  BE --> RD[("Redis<br/>LLM response cache · login throttle<br/>Lucy daily usage · WS pub/sub")]
  BE --> LLM["LLM providers (failover chain)<br/>PROD: Groq→NVIDIA→Gemini→HF (free tiers)<br/>local only: OpenAI/OpenRouter in front<br/>📄 architecture/ai-system · ADR 0003"]
  BE --> EMB["Hugging Face embeddings<br/>always HF, independent of the chain<br/>📄 ADR 0001"]
  BE --> DBOS["DBOS durable workflows<br/>per-lesson generation pipeline<br/>📄 ADR 0004"]
  DBOS --> DB

  BE --> MAIL["SMTP (best-effort)<br/>verification · contact · digests"]
  BE --> PUSH["Web Push / PWA<br/>📄 features/pwa"]
  BE --> ENG["Engine (ENGINE_PROVIDER)<br/>basic = open source · praxis924-core = private<br/>prompts · authoring · Lucy tutor"]
  BE -.->|"opt-in: keys set"| LF["Langfuse<br/>LLM traces · cost · prompt versions<br/>📄 architecture/langfuse"]
  BE -.->|"opt-in: profile observability"| SEQ["Seq<br/>structured logs<br/>📄 ops/seq-structured-logging"]

  CP[("Content pool (JSON)<br/>praxis924-core/content · or content_pool_sample/<br/>📄 ADR 0015")] -->|"import_content_pool"| DB

  classDef store fill:#10e0a0,stroke:#04261b,color:#04261b;
  classDef ext fill:#1f2937,stroke:#4b5563,color:#e5e7eb;
  class DB,RD,CP store;
  class LLM,EMB,MAIL,PUSH,LF,SEQ ext;
```

**One thing to internalise:** everything that talks to an LLM goes through `LLMService._chat` — that
is where failover, cooldowns, the Redis cache and the no-key placeholder live. Native provider
classes are **banned** outside `llm_service.py` and CI fails the build if one appears
([ADR 0009](decisions/0009-langgraph-over-a-runnable-never-native-providers.md)).

---

## 2. Box → doc

| Box | What it is | Read this |
| --- | --- | --- |
| **Frontend :3000** | Next.js 16 App Router. Learner shell + admin console. | [system-architecture.md](architecture/system-architecture.md), [folder-structure-and-strategy.md](architecture/folder-structure-and-strategy.md) |
| **Backend :8000** | FastAPI, organised by domain: `backend/app/domains/<domain>/` with thin `api/` routers → `services/` → `repositories/`. | [api-design.md](architecture/api-design.md), [architecture-design.md](architecture/architecture-design.md) |
| **PostgreSQL + pgvector** | All durable state, plus RAG vectors. Hybrid schema: `create_all` for new tables, Alembic for alters. | [database-design.md](architecture/database-design.md), [ADR 0002](decisions/0002-hybrid-schema-migrations.md), [ops/migration.md](ops/migration.md) |
| **Redis** | LLM response cache, login throttle, Lucy daily counters, WebSocket pub/sub backplane. Every use is a **cache, not a system of record**. | [ADR 0007](decisions/0007-redis-llm-response-cache.md) |
| **LLM providers** | Failover chain behind one singleton. **Production runs the free tiers only: Groq → NVIDIA → Gemini → HF.** The paid providers (OpenAI, OpenRouter) sit in front of that chain **for local curriculum generation only** — they are blocked outright when `ENV=production` unless `ALLOW_PAID_PROVIDERS=true` (default `false`). This is the runtime half of [ADR 0014](decisions/0014-local-generates-production-receives-frozen-layers.md): local generates, production only receives frozen layers. | [ai-system.md](architecture/ai-system.md), [ADR 0003](decisions/0003-llm-provider-priority-and-failover.md) |
| **Embeddings** | Always Hugging Face, independent of the generation provider. | [ADR 0001](decisions/0001-postgres-pgvector-for-rag.md) |
| **DBOS** | Durable per-lesson generation workflow. Runs in-process; state in Postgres, **not** a separate container. | [ADR 0004](decisions/0004-dbos-durable-generation-workflow.md) |
| **Content pool** | The canonical, faithful curriculum store (JSON). The DB is a *projection* of it. Mounted from `CONTENT_POOL_DIR`: the private `praxis924-core/content` checkout for maintainers, `content_pool_sample/` for contributors. | [ADR 0015](decisions/0015-content-pool-is-the-canonical-faithful-curriculum-store.md), [features/content-pool.md](features/content-pool.md) |
| **Web Push / PWA** | Service worker, offline queue, push subscriptions. | [features/pwa.md](features/pwa.md) |
| **Engine** | The swappable "brain": prompts, lesson authoring, Lucy's tutor. `ENGINE_PROVIDER` empty = the open-source basic engine in `backend/app/engine/basic/`; set = the private `praxis924-core` engine. | [architecture/prompts.md](architecture/prompts.md) |
| **Langfuse** *(opt-in)* | Every LLM call traced with model, tokens, cost and prompt version; prompt overrides. Off unless both keys are set. | [architecture/langfuse.md](architecture/langfuse.md) |
| **Seq** *(opt-in)* | Structured application logs. Docker profile `observability`; not started by default. | [ops/seq-structured-logging.md](ops/seq-structured-logging.md) |

---

## 3. The three real-time transports (do not confuse them)

The single most common source of "why doesn't this stream?" confusion.

```mermaid
flowchart TD
  T1["AG-UI over SSE<br/>typed events: RUN_STARTED, TEXT_MESSAGE_*, RUN_ERROR"] --> L["Lucy — the AI Teacher chat"]
  T2["Plain ad-hoc SSE<br/>untyped {t: token}"] --> X["explain-code only (markdown.tsx)"]
  T3["WebSocket + Redis pub/sub<br/>two-way, cross-worker fan-out"] --> M["Direct messaging"]
```

| Transport | Client | Used by | Gotcha |
| --- | --- | --- | --- |
| **AG-UI / SSE** | `domains/mentor/api/agui-stream.ts` | Lucy | Errors are *coded*: 429 `lucy_daily_limit_exceeded` before the run, `RUN_ERROR` mid-run. Branch on the code. |
| **Plain SSE** | `shared/api/stream.ts` | explain-code only | Discards `res.status` — a quota 429 is indistinguishable from a crash. Legacy; migrate when its backend moves. |
| **WebSocket** | `/api/v1/messaging/ws` | Direct messaging | Prod nginx needs an `Upgrade` block; the Next dev server does **not** proxy the upgrade. [features/direct-messaging.md](features/direct-messaging.md) |

---

## 4. Where it runs

```mermaid
flowchart LR
  GH["GitHub main"] -->|"CI green: images → GHCR"| CD["Deploy workflow (SSH)<br/>run manually"]
  CD --> EC2["Ubuntu EC2 (single box)"]
  EC2 --> NG["host Nginx + Let's Encrypt<br/>📄 ops/nginx/praxis924.conf"]
  NG --> DC["docker compose: db · redis · backend · frontend"]
  DC --> VOL[("praxis924_pgdata<br/>on the ROOT volume — no separate EBS")]

  classDef danger fill:#7f1d1d,stroke:#fecaca,color:#fee2e2;
  class VOL danger;
```

Three layers that are easy to conflate — infra (manual AWS console today; `infra/terraform/` is an
**unapplied skeleton**), app deploy (CD), and host config (Nginx/TLS, not in containers).

> ⚠️ **The database is on the single root volume and nothing backs it up on a schedule.** Losing the
> instance loses the data. This is the highest-risk row in
> [project-plan.md §5.13](project-plan.md). Read [ops/ec2-server-inventory.md](ops/ec2-server-inventory.md)
> before touching production.

> **Deploy is manual.** A push to `main` runs CI and publishes new images to GHCR, but production
> only changes when someone runs the Deploy workflow (`workflow_dispatch`). Whatever is on `main` at
> that moment is what ships — including anything merged since the last deploy.

Detail: [ops/production-deployment.md](ops/production-deployment.md) ·
[plans/aws-ec2-deployment-plan.md](plans/aws-ec2-deployment-plan.md) ·
[ops/ci-cd-ghcr-offloading.md](ops/ci-cd-ghcr-offloading.md)

---

## 5. The content model in one line

```
Technology → Domain (self-referencing tree) → Framework ("learning path") → ContentItem ("lesson")
                                                                              ├─ LessonSection ×4
                                                                              └─ Exercise ×10 (MCQ)
```

A Technology does **not** own Frameworks — a Domain does. A Domain is a branch **or** a leaf, never
both. Full rules: [architecture/content-v2.md](architecture/content-v2.md) ·
[ADR 0011](decisions/0011-content-v2-domain-hierarchy.md) ·
[architecture/domain-design-rules.md](architecture/domain-design-rules.md)

---

*Component behaviour changed? Update that component's doc. Only edit this page when a box appears,
disappears, or is rewired.*
