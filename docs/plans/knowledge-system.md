# Praxis924 Knowledge System — Design Blueprint

> **Status: 🧊 DESIGN COMPLETE · IMPLEMENTATION NOT STARTED**
> Design & research only. One new file (this one); no existing docs moved, renamed, or edited by
> this blueprint. The freeze-the-design artifact for a future **Knowledge Phase**, in the same
> tradition as [Mentor OS](learner-intelligence-mentor-engine-design.md) and the
> [E2E testing system](e2e-automation-testing-system.md).
>
> **Author role:** Knowledge / Documentation Architect.
> **What this is:** not "docs cleanup" — the design for a **Knowledge System**: a guided,
> searchable, visual, self-auditing layer over Praxis924's already-strong by-kind documentation, so
> anyone (a newcomer, a future collaborator, or future-you) can *find, see, and understand* the whole
> project without opening 30 files and building the map themselves.
>
> **Supersedes the working title "Documentation System v2"** — that is now the *core component* (§6)
> of this larger system.
>
> **Last reviewed:** 2026-07-24 · **Owner:** Jayant Singh

---

## Table of contents

1. [Executive summary](#1-executive-summary)
2. [Current-state audit](#2-current-state-audit)
3. [The real problem](#3-the-real-problem)
4. [The key design decision — navigation layer, not a file reorg](#4-the-key-design-decision)
5. [The Knowledge System — components overview](#5-the-knowledge-system--components-overview)
6. [Core: the 10-section book + single entry point](#6-core-the-10-section-book--single-entry-point)
7. [Discovery artifacts](#7-discovery-artifacts) — *the five additions*
   - 7.1 [Topic Search Index (knowledge hubs)](#71-topic-search-index)
   - 7.2 [The "Where should I look?" decision tree](#72-the-where-should-i-look-decision-tree)
   - 7.3 [Visual Knowledge Graph](#73-visual-knowledge-graph)
   - 7.4 [Living System Map](#74-living-system-map)
   - 7.5 [Documentation Coverage Matrix](#75-documentation-coverage-matrix)
8. [Per-document front-matter standard](#8-per-document-front-matter-standard)
9. [The Developer Handbook](#9-the-developer-handbook)
10. [Knowledge Portal — future website readiness](#10-knowledge-portal)
11. [Naming & folder conventions](#11-naming--folder-conventions)
12. [Writing style guide](#12-writing-style-guide)
13. [Diagram standards](#13-diagram-standards)
14. [Cross-linking strategy](#14-cross-linking-strategy)
15. [Document roles & de-duplication](#15-document-roles--de-duplication)
16. [Templates](#16-templates)
17. [Maintenance rules & ownership](#17-maintenance-rules--ownership)
18. [Review checklist](#18-review-checklist)
19. [Migration plan](#19-migration-plan)
20. [Roadmap / phases](#20-roadmap--phases)
21. [Risks & tradeoffs](#21-risks--tradeoffs)
22. [Pre-implementation checklist](#22-pre-implementation-checklist)
- [Appendix A — the 57 existing docs mapped to the 10 sections](#appendix-a)
- [Appendix B — Knowledge System component index](#appendix-b)

---

## 1. Executive summary

Praxis924 has **57 markdown files** under `docs/` (plus root `README.md`/`CLAUDE.md`/`CHANGELOG.md`),
**already well-organized by *kind*** — `architecture/`, `decisions/` (30 ADRs), `features/`, `plans/`,
`ops/`, `product/` — with a solid by-type `docs/README.md`. **The storage is good.** What is missing
is everything *on top* of it: a way to **read** it in sequence, **find** a topic in one place, **see**
the whole shape at a glance, and **know what's under-documented**.

This blueprint designs that layer — the **Knowledge System** — in three tiers:

```mermaid
flowchart TB
  subgraph T3["🧭 Discovery & navigation (NEW — the gap)"]
    Book["📖 10-section guided book<br/>(README as index)"]
    Hub["🔍 Topic Search Index<br/>(one page per topic)"]
    Tree["🌳 'Where should I look?'<br/>decision tree"]
    Graph["🗺️ Visual Knowledge Graph"]
    Map["🏗️ Living System Map"]
    Cov["📊 Coverage Matrix"]
    HB["👨‍💻 Developer Handbook"]
  end
  subgraph T2["📚 The docs (EXISTS — good, unchanged)"]
    K["by-kind folders:<br/>architecture · decisions · features · plans · ops · product"]
  end
  subgraph T1["📍 Live trackers (EXISTS)"]
    Tr["project-plan · project-status · backlog · CHANGELOG"]
  end
  T3 -->|"links into"| T2
  T3 -.->|"'where are we now?'"| T1
  classDef nav fill:#10e0a0,stroke:#04261b,color:#04261b;
  class Book,Hub,Tree,Graph,Map,Cov,HB nav;
```

**Recommendation (confirmed with the project owner):** build the discovery/navigation tier **over**
the existing by-kind storage — **do not physically renumber the 57 files into `01-10/` folders**
(§4). Readers get the book, the search hubs, the graph, and the map; the filesystem stays sane and
no cross-link breaks. Effort is additive and low-risk (~6 new navigation docs + a front-matter pass),
not a 57-file migration.

**Everything is designed for a future documentation *website*** (Docusaurus/MkDocs, §10) so the same
structure serves both the GitHub repo today and a portal tomorrow, with no rework.

---

## 2. Current-state audit

### 2.1 What exists (grounded, 2026-07-24)

| Area | Folder | Files | State |
| --- | --- | --- | --- |
| Entry index | `docs/README.md` | 1 | ✅ Good — by-kind routing table + conventions |
| Trackers | `docs/{project-plan,project-status,backlog}.md` | 3 | ✅ Strong, distinct roles (§15) |
| Architecture | `docs/architecture/` | 10 | ✅ system, db, api, ai-system, content-v2, vocabulary, domain-rules, codebase-report, folder-structure |
| Decisions (ADRs) | `docs/decisions/` | 15 + README | ✅ Numbered 0001–0015, own README/template |
| Product | `docs/product/` | 5–6 | prd-and-vision, srs, user-stories, roadmap-and-sprints, ai-engineering-curriculum, mentor-engine-vision |
| Features | `docs/features/` | 4 | content-pool, direct-messaging, pwa, seo-and-marketing-site |
| Plans | `docs/plans/` | 7 | incl. e2e + mentor-engine + this file |
| Ops | `docs/ops/` | 7 (+ nginx/, cloudwatch/) | production-deployment, sre-playbook, ec2-inventory, migration, ci-cd-ghcr, cloudwatch, runbook |
| Postmortems | `docs/postmortems/` | 1 | 2026-07-21 v2 baseline migration |
| Content verification | `docs/content-verification/` | 1 | curriculum sample review |
| Root | `/` | 3 | README, CLAUDE, CHANGELOG |

**Total: 57 `.md` in `docs/` + 3 at root.**

### 2.2 What's already good (do not break)

By-kind folders with clear lifespans; disciplined numbered ADRs with a template; kebab-case naming;
the clean three-tracker split; a dense high-signal `CLAUDE.md`. **v2 is additive; nothing above is rewritten.**

---

## 3. The real problem

1. **No sequential reading path** — by-kind is a filing system, not a curriculum.
2. **No onboarding track** — no clone→first-PR route.
3. **Taxonomy-gated wayfinding** — you must know the *kind* to find the *topic*.
4. **Topic knowledge is scattered by design** — "AI" spans `architecture/ai-system.md` + ADRs
   0003/0004/0006/0007/0009 + features + plans, with no single "everything about AI" view.
5. **No way to *see* the whole** — no map/graph; the shape lives only in a reader's head.
6. **No visibility into gaps** — which subsystems are under-documented is invisible.
7. **Tracker roles are correct but not self-evident.**

All are **navigation/discovery** gaps — a *layer* problem, solved by adding a layer, not by moving content.

---

## 4. The key design decision

> **Build a navigation/discovery layer *over* the existing by-kind storage. Do NOT physically
> renumber the 57 files into `01-Getting-Started/ … 10-Future/` folders.** — *confirmed by the owner.*

| | **Navigation layer (chosen)** | **Physical `01-10/` reorg (rejected)** |
| --- | --- | --- |
| Reader gets the numbered book | ✅ via README/Handbook | ✅ |
| Cross-links across 57 files + CLAUDE.md + code | ✅ unaffected | ❌ nearly all break |
| By-kind logic (works today) | ✅ kept | ❌ discarded |
| "One topic spans kinds" (AI = arch+ADR+deploy+test+future) | ✅ a topic *hub* links across kinds | ❌ a file can live in only one folder |
| ADR numbering (referenced by number in code/commits) | ✅ untouched | ❌ collides with folder numbers |
| Scales to 120 → 250 docs | ✅ topics/graph absorb growth | ❌ overlap worsens; files fight for a slot |
| Effort / reversibility | Low, additive, reversible | High, destructive, painful to undo |

**Owner's reasoning, recorded:** *"57 docs today, 120 tomorrow, 250 after. Topics overlap — AI is
architecture + ADR + deployment + testing + future. You can't put one file in four folders. The
navigation layer is the only scalable solution."* This blueprint is built on exactly that principle.

---

## 5. The Knowledge System — components overview

The umbrella and its parts. Each has its own design section below.

| # | Component | What it answers | Section | New? |
| --- | --- | --- | --- | --- |
| 📖 | **Guided reading book** (10 sections) | "Take me start→finish" | §6 | rebuild README |
| 🏠 | **Single entry point** (`docs/README.md` v2) | "Where do I begin?" | §6 | rewrite (additive) |
| 🔍 | **Topic Search Index** (knowledge hubs) | "Everything about *X* in one page" | §7.1 | **NEW** |
| 🌳 | **Decision tree** | "Where should I *look* for *my* task?" | §7.2 | **NEW** |
| 🗺️ | **Visual Knowledge Graph** | "Show me the whole knowledge space" | §7.3 | **NEW** |
| 🏗️ | **Living System Map** | "Show me the running system in 2 min" | §7.4 | **NEW** |
| 📊 | **Coverage Matrix** | "What's under-documented?" | §7.5 | **NEW** |
| 🧾 | **Per-doc front-matter** | "Is this current? How long? What first?" | §8 | NEW standard |
| 👨‍💻 | **Developer Handbook** | "Clone → first PR" | §9 | **NEW** |
| 🌐 | **Knowledge Portal readiness** | "Future docs website" | §10 | NEW (design) |
| 📝 | **Templates & standards** | "Write consistent docs by default" | §16 | NEW |
| 🔗 | **Cross-linking web** | "Traverse from any node" | §14 | formalize |
| 👥 | **Maintenance & ownership** | "Keep it from rotting" | §17 | NEW contract |
| 📚 | **Frozen Design Library** | "The blueprints we froze" | §5.1 | **NEW** (index) |

### 5.1 The Frozen Design Library

A named home (section 10 of the book) for **design-complete, implementation-not-started** blueprints,
so they are discoverable rather than buried in `plans/`:

- [Mentor OS / Learner-Intelligence Engine](learner-intelligence-mentor-engine-design.md) 🧊
- [E2E Automation Testing System](e2e-automation-testing-system.md) 🧊
- **Knowledge System** (this document) 🧊
- *future blueprints land here*

Each entry shows: what it is, why it's frozen, and the trigger that would unfreeze it. This is the
antidote to "we designed it once and forgot where."

---

## 6. Core: the 10-section book + single entry point

The 10-section book you drew, realized as **navigation** — each section is a curated reading list
pointing into the existing by-kind files (full mapping in Appendix A).

`docs/README.md` v2 becomes the **book index**: guided reading path first, by-kind reference second
(kept), "where are we now" tracker callout third.

```markdown
# Praxis924 — Documentation
> New here? → **[Developer Handbook](getting-started/handbook.md)** (clone → first PR).
> Whole project on one page? → **[project-plan.md](project-plan.md)**.
> Lost? → **[Where should I look?](where-to-look.md)** · **[Topic index](topics/README.md)** · **[System map](system-map.md)**

## 📖 Read it as a book (01 → 10)
01 Getting Started · 02 Product · 03 Architecture · 04 Development · 05 Testing
06 Deployment · 07 Operations · 08 AI · 09 Curriculum · 10 Future
## 🧭 Or jump by kind        architecture/ · decisions/ · features/ · plans/ · ops/ …
## 🔍 Or find a topic         → Topic Search Index
## 🗺️ Or see the whole        → Knowledge Graph · Living System Map
## 📍 Where we are right now   project-plan · project-status · backlog · CHANGELOG
```

The 10 sections and their reading lists are unchanged from the confirmed design — see **Appendix A**.
**Every file stays where it is; the book is the *route*, not a relocation.**

---

## 7. Discovery artifacts

The five additions that turn "guided reading" into "find, see, and audit." These are the heart of the
Knowledge System — the layer that makes 57 (→250) docs navigable.

### 7.1 Topic Search Index

**The knowledge-hub layer.** For every major topic, **one page** that gathers every doc-kind touching
it. This is the *inverse* of by-kind storage: by-kind answers "where do docs of type X live"; the hub
answers "where is **everything about topic Y**." Home: `docs/topics/` (one file per topic) with a
`docs/topics/README.md` index.

**Example — `docs/topics/authentication.md` (design):**

| Lens | Points to |
| --- | --- |
| 🏗️ Architecture | `architecture/system-architecture.md` (auth flow), `CLAUDE.md` (auth conventions) |
| 🧩 Backend | `app/api/v1/auth.py`, `core/security.py`, `core/passwords.py`, `services/login_guard.py`, `api/deps.py` |
| 🎨 Frontend | `app/login`, `app/register`, `store/` (auth store), `domains/identity/api/auth-service.ts` |
| 🗄️ Database | `architecture/database-design.md` → `users` (`password_changed_at`, `token_version`) |
| 🔌 API | `architecture/api-design.md` → `/auth/*` |
| 🧪 Tests | `test_auth.py`, `test_auth_hardening.py`, e2e `journeys/auth/*` |
| 📐 ADR | *(none yet — a gap the Coverage Matrix flags, §7.5)* |
| 🚀 Deployment | `.env` auth vars, `docker-compose.yml`, nginx CSP |
| 🐞 Known issues | [project-plan §5.4](project-plan.md), enumeration/timing notes in §4 tracker |
| 🔮 Future | HttpOnly-cookie tokens, granular roles (project-plan) |

**Topic set for Praxis924 (initial):** Authentication · Learning/Lessons · Lucy/AI-Chat ·
LLM-Providers · RAG/Embeddings · Generation/DBOS · Curriculum/Content · Content-Pool · Messaging ·
Notifications · Progress · Admin/Authoring · PWA/Push · Deployment/Infra · Observability · Backups/DR.

**Maintenance:** each hub is *pure links* → cheap to keep current; a hub is updated in the same PR that
adds a doc/route for its topic (§18 checklist). The hub is the horizontal index; front-matter `Related:`
lines are the local links (§14) — together they make the whole space traversable.

### 7.2 The "Where should I look?" decision tree

**One page, `docs/where-to-look.md`** — answers a newcomer's constant question by *task*, not by *kind*.

```mermaid
flowchart TD
  Q{"What do you need<br/>to do?"} --> A["Change/read an **API**"]
  Q --> B["Change the **DB schema**"]
  Q --> C["Work on **AI / Lucy / RAG**"]
  Q --> D["**Deploy** or fix a deploy"]
  Q --> E["**Debug prod** / an incident"]
  Q --> F["Add a **feature**"]
  Q --> G["Understand **why** something is the way it is"]
  Q --> H["Find a **known issue** / what's left"]

  A --> A1["architecture/api-design.md<br/>+ app/api/v1/*"]
  B --> B1["architecture/database-design.md<br/>+ models/* + Alembic (ops/migration.md)"]
  C --> C1["architecture/ai-system.md<br/>+ ADR 0003/0004/0009 + topics/lucy"]
  D --> D1["ops/production-deployment.md<br/>+ plans/aws-ec2-deployment-plan.md"]
  E --> E1["ops/sre-troubleshooting-playbook.md<br/>+ postmortems/*"]
  F --> F1["openspec-guide.md → features/*<br/>+ database/api design docs"]
  G --> G1["decisions/ (ADRs)"]
  H --> H1["project-plan.md + backlog.md"]
```

Paired with a **lookup table** for the same routes (text form, searchable). Design rule: it maps
**intent → destination**, never re-explains the destination.

### 7.3 Visual Knowledge Graph

**One page, `docs/knowledge-graph.md`** — the whole knowledge space as a graph, so the *shape* is
visible, not assembled in the head. Mermaid `graph`; in the future portal (§10) nodes become clickable
links; on GitHub it renders as the visual map (with a link table beneath for click-through).

```mermaid
graph TD
  P(("Praxis924"))
  P --> PR["Product"] --> PR1["Features · PRD · Roadmap"]
  P --> AR["Architecture"] --> AR1["Frontend · Backend · DB · API"]
  P --> AI["AI"] --> AI1["Lucy · RAG · Providers · Generation"]
  P --> CU["Curriculum"] --> CU1["Content-v2 · Pool · Taxonomy · Review"]
  P --> DV["Development"] --> DV1["Conventions · OpenSpec · ADRs"]
  P --> TS["Testing"] --> TS1["Pyramid · Playwright · CI"]
  P --> DP["Deployment"] --> DP1["Docker · EC2 · CI/CD"]
  P --> OP["Operations"] --> OP1["Monitoring · Backups · Runbooks"]
  P --> FU["Future"] --> FU1["Mentor OS · Automation · Billing"]

  classDef root fill:#10e0a0,stroke:#04261b,color:#04261b;
  class P root;
```

Each leaf carries (in an accompanying table) the canonical doc(s) it opens. The graph is the
"10,000-ft view"; the topic hubs (§7.1) are the "on-the-ground" pages it points to.

### 7.4 Living System Map

**One page, `docs/system-map.md`** — the *running system* in one diagram, each box annotated with the
doc that describes it, so anyone understands the architecture in ~2 minutes and can click through.

```mermaid
flowchart LR
  U["👤 Learner / Admin"] --> FE["Next.js frontend :3000<br/>📄 architecture/system-architecture"]
  FE -->|"REST · AG-UI SSE · WS"| BE["FastAPI backend :8000<br/>📄 architecture/api-design"]
  BE --> DB[("Postgres + pgvector<br/>📄 database-design")]
  BE --> RD[("Redis<br/>LLM cache · login_guard · Lucy usage")]
  BE --> LLM["LLM providers<br/>Groq→NVIDIA→Gemini→HF (+OpenAI/OR)<br/>📄 ai-system · ADR 0003"]
  BE --> DBOS["DBOS durable workflows<br/>generation · 📄 ADR 0004"]
  BE --> WS["WebSocket + Redis pub/sub<br/>messaging · 📄 features/direct-messaging"]
  BE --> PWA["Push / PWA<br/>📄 features/pwa"]
  BE --> ADM["Admin authoring · curriculum planner"]

  classDef store fill:#10e0a0,stroke:#04261b,color:#04261b;
  class DB,RD store;
```

Distinct from the Knowledge Graph: the graph maps **documentation topics**; the system map maps
**runtime components**. Together: "what's written" and "what runs."

### 7.5 Documentation Coverage Matrix

**One page, `docs/coverage.md`** — a self-audit: for every subsystem, which doc-kinds exist. Surfaces
gaps that are otherwise invisible. Seeded with **real** current state (illustrative subset — ✅ solid,
⚠️ partial, ❌ missing/n-a):

| Subsystem | Design | ADR | API | Tests | Deploy | Runbook | Known-issues |
| --- | :-: | :-: | :-: | :-: | :-: | :-: | :-: |
| Authentication | ✅ | ❌ | ✅ | ✅ | ✅ | ⚠️ | ✅ |
| Lucy / AI chat | ✅ | ✅ | ✅ | ✅ | ✅ | ⚠️ | ✅ |
| LLM providers/failover | ✅ | ✅ | – | ✅ | ✅ | ⚠️ | ✅ |
| RAG / embeddings | ✅ | ✅ | ⚠️ | ⚠️ | ✅ | ❌ | ✅ |
| Generation / DBOS | ✅ | ✅ | ✅ | ✅ | ✅ | ⚠️ | ✅ |
| Curriculum / content-v2 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Content pool | ✅ | ✅ | ✅ | ✅ | ⚠️ | ❌ | ✅ |
| Messaging / DM | ✅ | ❌ | ✅ | ✅ | ⚠️ | ⚠️ | ✅ |
| Notifications | ⚠️ | ❌ | ✅ | ✅ | ✅ | ❌ | ⚠️ |
| Progress | ⚠️ | ❌ | ✅ | ✅ | ✅ | ❌ | ⚠️ |
| PWA / Push | ✅ | ❌ | ✅ | ⚠️ | ⚠️ | ❌ | ✅ |
| Admin / authoring | ✅ | ❌ | ✅ | ✅ | ✅ | ❌ | ⚠️ |
| Deployment / infra | ✅ | ✅ | – | – | ✅ | ✅ | ✅ |
| Observability | ⚠️ | ❌ | – | ❌ | ❌ | ⚠️ | ✅ |
| Backups / DR | ⚠️ | ❌ | – | ❌ | ❌ | ⚠️ | ✅ |
| E2E testing | ✅ | ❌ | – | ❌ | ❌ | ❌ | ✅ |

**What it immediately reveals:** runbooks are the weakest column (most ❌); several core subsystems
(auth, messaging, notifications, progress) have **no ADR**; observability/backups are documented only
as *known gaps* because they aren't built. This matrix turns "our docs feel incomplete" into a
prioritized, trackable list. **Maintenance:** reviewed each release; a new subsystem adds a row; the
matrix is the docs-equivalent of a test-coverage report.

---

## 8. Per-document front-matter standard

Every substantial doc opens with a 5-line wayfinding block (your "READ THIS FIRST"):

```markdown
> **📖 Read first** · ⏱️ ~15 min · 🧩 Prereqs: [Architecture overview](../architecture/system-architecture.md)
> **Status:** ✅ Stable (living) — last verified 2026-07-24
> **Related:** [Database design](../architecture/database-design.md) · [ADR 0011](../decisions/0011-content-v2-domain-hierarchy.md) · [Topic: Curriculum](../topics/curriculum.md)
```

Fields: ⏱️ time · 🧩 prereqs · **Status** (✅ Stable(living) · 🧊 Frozen · 🗓️ Point-in-time · ⚠️ Outdated
· 🚧 Draft) · last-verified date · **Related** (2–5 links, incl. the doc's **topic hub**). Status maps
to the existing folder lifespans, making per-file currency visible.

---

## 9. The Developer Handbook

`docs/getting-started/handbook.md` — sequential onboarding, clone → first PR in 1–2 days.

```mermaid
flowchart LR
  D1["Day 1 · Orient"] --> D2["Day 1–2 · Run & Explore"] --> D3["Day 2 · Contribute"]
  D1 -.-> a["01 Getting Started →<br/>system-map → CLAUDE.md"]
  D2 -.-> b["docker compose up · walk golden path ·<br/>read ADR index · uv run pytest"]
  D3 -.-> c["pick backlog item · OpenSpec guide ·<br/>branch · PR · CI green"]
```

Outline: *Before you start* (tools, `.env`) → *Day 1 Orient* → *Day 1–2 Run & Explore* → *Day 2 Make a
change* → **The 10 gotchas that will bite you** (curated from CLAUDE.md: nginx trailing slash,
create_all-vs-migration race, `NEXT_PUBLIC` build-arg trap, `min-h-0` scroll, hydration #418,
token/quota failures, CD-on-branch redeploys prod, …) → *Where to go deeper* (links to all 10 sections).
**Links only, never duplicates** — the Handbook is the thread, the docs are the beads, so it barely rots.

---

## 10. Knowledge Portal

*Design only, future.* Everything above is authored so a future **documentation website** is a
config exercise, not a rewrite.

- **Tooling (decide later):** **MkDocs Material** (simplest — pure markdown, YAML nav, great search
  out of the box, minimal build) or **Docusaurus** (React, versioning, heavier). Recommendation:
  **MkDocs Material first** — the repo's markdown + front-matter maps to it almost directly.
- **Why the current design is portal-ready:**
  - The **10-section book** → the site's **left-nav / sidebar** (a `mkdocs.yml nav:` tree).
  - **Front-matter** (status, related, time) → page metadata / admonitions.
  - **Topic hubs & graph** → landing pages and the site's built-in **search** makes §7.1 partly
    automatic (full-text search over all docs).
  - **Mermaid diagrams** → rendered natively by both tools.
  - **By-kind folders** → URL structure, unchanged.
- **Hosting (future):** GitHub Pages via a docs-build workflow, or a `/docs` subpath. Read-only,
  public or private.
- **Explicitly deferred:** no site is built now. This section only guarantees that the Knowledge
  System's shape is the *same shape* a site would need — so adopting one later costs a `mkdocs.yml`,
  not a reorganization.

---

## 11. Naming & folder conventions

Storage stays by kind; **no physical `01-10/` folders** (§4). kebab-case, no numeric filename prefixes
(ADRs excepted — numbered by design). **Numbering lives in navigation, not filenames.** New navigation
artifacts live at `docs/` root or thin sub-indexes (`topics/`, `getting-started/`). **One canonical home
per fact**; navigation/hubs hold *links, not facts*.

---

## 12. Writing style guide

Lead with the answer; state the *why* (especially for gotchas — the thing that makes CLAUDE.md stick);
second person, active, present tense; concrete over abstract; tables for comparison, prose for
reasoning, diagrams for structure; absolute dates; ⚠️ for traps; as long as needed, no longer.

---

## 13. Diagram standards

Mermaid always (renders on GitHub + Artifacts + MkDocs/Docusaurus, diffable). One diagram per
structural concept (`flowchart`/`sequenceDiagram`/`erDiagram`/`stateDiagram`). Diagram + legend + prose.
Keep small (>~15 nodes → split). Brand accent (`#10e0a0`) on the load-bearing node.

---

## 14. Cross-linking strategy

Front-matter `Related:` line on every doc (2–5 links, **including its topic hub**). Bidirectional where
it matters. Link to the canonical home, never re-explain. Anchor into big docs (`project-plan.md#gate-3`).
**A CI link-checker** (design, §19) fails on broken relative links so the web can't silently rot. Three
link layers together make the whole space traversable: **book** (sequence) + **topic hubs** (horizontal)
+ **Related** (local) + **graph/map** (spatial).

---

## 15. Document roles & de-duplication

Put this table verbatim in the README so tracker roles never read as overlapping:

| Doc | Answers | Lifespan | Never contains |
| --- | --- | --- | --- |
| **project-plan.md** | "The whole arc — done/next/left" | Living | week detail; deep design |
| **project-status.md** | "This week's snapshot — %, matrix, issues" | Point-in-time | the durable roadmap |
| **backlog.md** | "Every deferred item w/ risk/sequence" | Living list | narrative |
| **CHANGELOG.md** | "What *shipped* and when" | Append-only | plans/intentions |
| **CLAUDE.md** | "How to work here — conventions/traps" | Living | product/why |
| **ADRs** | "Why we chose X" | Frozen | current state |
| **architecture/** | "How it's built now" | Living | the *why* (ADR) |
| **plans/** | "Plan for a specific piece of work" | Point-in-time | current state after execution |

**One canonical home per fact; everything else links.** The audit found no bad duplication — the fix is
making the split *legible*, not removing duplication.

---

## 16. Templates

`docs/_templates/`: **Standard page**, **ADR** (exists — `decisions/README.md`), **Feature doc**,
**Ops runbook**, and **NEW** **Topic hub** + **Coverage row**. Each encodes front-matter + cross-link
discipline so consistency is the default. (Full template bodies as in the confirmed v1 blueprint §14,
plus a topic-hub template mirroring §7.1's table.)

---

## 17. Maintenance rules & ownership

- **Docs-change-with-code:** a behavior PR updates the canonical doc **and its topic hub + coverage
  cell** in the *same PR* (§18). The single most important anti-rot rule.
- **Ownership by folder** (one name each, even solo — future-proofing).
- **Staleness surfacing:** `Last verified` date + quarterly sweep flags ⚠️; CI link-checker weekly.
- **Point-in-time docs are never "updated to current"** — superseded, not edited.
- **Navigation artifacts (book/hubs/graph/map/handbook) hold links, not facts** → minimal rot; the
  link-checker guards them.
- **Coverage Matrix reviewed each release** — the docs' own "test coverage" report.

---

## 18. Review checklist

For any new/changed doc (add to PR template):

- [ ] Front-matter present (time, prereqs, status, last-verified, related **incl. topic hub**).
- [ ] Correct **by-kind** folder (not a journey folder).
- [ ] Added to the relevant **section reading list** + **topic hub** if substantial.
- [ ] **Coverage Matrix cell** updated if it changes a subsystem's doc state.
- [ ] Canonical home respected (links, doesn't restate).
- [ ] Links resolve (link-checker green); `Related:` bidirectional where meaningful.
- [ ] Diagrams mermaid, small, with legend/prose.
- [ ] Absolute dates; active voice; leads with the answer.
- [ ] If it documents a code change, shipped **in the same PR**.

---

## 19. Migration plan

Additive-first; nothing existing breaks at any step.

1. **Write this blueprint** ✅ (done).
2. **README v2** — book index (§6), additive; by-kind table stays → **zero broken links**.
3. **Developer Handbook** (§9) — pure navigation.
4. **`where-to-look.md`** (decision tree, §7.2) + **`system-map.md`** (§7.4) — two high-value single
   pages, quick wins.
5. **`topics/` hubs** (§7.1) — start with the 5 most-asked (Authentication, Lucy/AI, Curriculum,
   Deployment, Messaging); backfill the rest opportunistically.
6. **`knowledge-graph.md`** (§7.3) + **`coverage.md`** (§7.5).
7. **Front-matter pass** — top ~15 docs first, then the rest.
8. **`CONTRIBUTING-DOCS.md`** (§11–18 distilled) + PR-template checklist + **CI link-checker**.
9. **Portal readiness** (§10) — add a `mkdocs.yml` skeleton only when/if a site is wanted; no site now.

No file is moved or renamed in any step. If physical `01-10/` folders are ever wanted anyway, §4's
rejected variant would be a separate, link-audited migration — not part of this plan.

---

## 20. Roadmap / phases

| Phase | Scope | Exit criterion |
| --- | --- | --- |
| **Phase 1 — Entry & onboarding** | README v2 book index · Developer Handbook · `getting-started.md` · **decision tree** · **system map** | Newcomer reaches any topic in ≤2 clicks; Handbook = clone→first-PR; "where do I look?" answered on one page |
| **Phase 2 — Discovery depth** | **Topic hubs** (top 5 → all) · **Knowledge Graph** · front-matter pass · tracker-roles table | Every topic has a one-page hub; the whole space is visible as a graph |
| **Phase 3 — Self-audit & discipline** | **Coverage Matrix** · `CONTRIBUTING-DOCS.md` · templates · PR checklist · CI link-checker | Doc gaps are visible & tracked; new docs consistent by default; broken links fail CI |
| **Phase 4 — Portal** | MkDocs Material `mkdocs.yml` from the existing structure · GitHub Pages build | A searchable docs website, generated — not rewritten — from the repo |

Phase 1 alone closes the headline gap. Each phase is independently valuable and pausable — freeze here,
implement whenever.

---

## 21. Risks & tradeoffs

| Risk / tradeoff | Stance |
| --- | --- |
| Multiple ways to find things (book / kind / topic / graph) | Intentional — different readers, different entry styles; README frames them. |
| Navigation artifacts rot | They hold *links, not facts*; CI link-checker + same-PR update rule guard them. |
| Topic hubs duplicate the by-kind index | They *invert* it (topic→kinds) — genuinely different lens, the one newcomers need. |
| Coverage Matrix goes stale | Reviewed each release; one cell per subsystem — cheap. |
| Front-matter maintenance friction | 5 lines, templated, rolled out top-15 first. |
| Portal never gets built | Fine — §10 is *readiness*, not a commitment; the repo works as-is. |
| Solo project — ownership/coverage overkill? | Future-proofing (collaborators / future-you); trivial cost. |
| Over-documentation sprawl | "As long as needed, no longer" + one-canonical-home rule. |

---

## 22. Pre-implementation checklist

**Decisions to confirm**
- [x] Navigation layer vs physical `01-10/` reorg → **navigation layer** (owner-confirmed).
- [ ] Topic-hub home: `docs/topics/*.md` (one per topic) vs one big `topic-index.md`.
- [ ] Section-landings: headings-in-README vs thin `NN-section.md`.
- [ ] Adopt CI link-checker? (recommended)
- [ ] Portal tool if/when built: **MkDocs Material** (rec) vs Docusaurus.

**Ready to build (once confirmed)**
- [ ] README v2 outline (§6) · Handbook outline (§9) · front-matter fields (§8) approved.
- [ ] Topic set (§7.1) + initial 5 hubs chosen.
- [ ] Decision tree routes (§7.2) + system-map annotations (§7.4) validated against the code.
- [ ] Coverage Matrix seeded & agreed (§7.5).
- [ ] Templates (§16) + doc-roles table (§15) + review checklist (§18) approved.
- [ ] Migration sequenced additive-first (§19).

**Guardrails**
- [ ] No file moved/renamed in Phase 1 (additive only).
- [ ] Every navigation doc links, never duplicates.
- [ ] Point-in-time docs superseded, never "updated to current."

---

## Appendix A

**The 57 existing docs mapped to the 10-section book** (storage unchanged — this *is* the reading-list
content). Condensed:

| Section | Primary files (folder unchanged) |
| --- | --- |
| 01 Getting Started | `../README.md`, `../.github/CONTRIBUTING.md`, `architecture/system-architecture.md`, `architecture/folder-structure-and-strategy.md`, **NEW** getting-started + handbook |
| 02 Product | `product/{prd-and-vision,srs,user-stories,roadmap-and-sprints}.md`, `features/{content-pool,direct-messaging,pwa,seo-and-marketing-site}.md` |
| 03 Architecture | `architecture/{system-architecture,architecture-design,database-design,api-design,content-v2,content-vocabulary,domain-design-rules,codebase-report}.md` |
| 04 Development | `../.github/CONTRIBUTING.md`, `openspec-guide.md`, `decisions/` (all ADRs + README), `ops/migration.md`, **NEW** development-guide |
| 05 Testing | `plans/e2e-automation-testing-system.md`, **NEW** testing-overview |
| 06 Deployment | `ops/{production-deployment,ci-cd-ghcr-offloading,migration}.md`, `plans/aws-ec2-deployment-plan.md`, `ops/nginx/` |
| 07 Operations | `ops/{sre-troubleshooting-playbook,cloudwatch-monitoring,ec2-server-inventory,python-fundamentals-production-migration-runbook}.md`, `postmortems/*` |
| 08 AI | `architecture/ai-system.md`, `decisions/000{3,4,6,7}`, `decisions/0009-langgraph-over-a-runnable-never-native-providers.md` |
| 09 Curriculum | `architecture/{content-v2,content-vocabulary,domain-design-rules}.md`, `product/ai-engineering-curriculum.md`, `features/content-pool.md`, `decisions/001{0..5}`, `content-verification/*`, `plans/{v2-curriculum-taxonomy-brief,ai-content-qa-and-taxonomy-check}.md` |
| 10 Future | `product/mentor-engine-vision.md`, `plans/{learner-intelligence-mentor-engine-design,aws-scaling-and-cost-model,e2e-automation-testing-system,knowledge-system}.md`, `backlog.md` |
| Trackers (beside the book) | `project-plan.md`, `project-status.md`, `backlog.md`, `../CHANGELOG.md` |

## Appendix B

**Knowledge System component index** (the full scope, one place):

| 📖 Documentation System v2 (core) | §6 | 🗺️ Knowledge Graph | §7.3 |
| --- | --- | --- | --- |
| 👨‍💻 Developer Handbook | §9 | 🏗️ Living System Map | §7.4 |
| 🧭 Guided Reading Path (10-section book) | §6 | 📊 Coverage Matrix | §7.5 |
| 🔍 Topic Search Index (hubs) | §7.1 | 📝 Templates & Standards | §16 |
| 🌳 "Where should I look?" decision tree | §7.2 | 🔗 Cross-linking web | §14 |
| 👥 Onboarding + Maintenance/Ownership | §9,§17 | 📚 Frozen Design Library | §5.1 |
| 🌐 Future documentation-website readiness | §10 | | |

**Every existing file stays where it is. The Knowledge System is the *route, the search, the map, and
the audit* — not a relocation.**
