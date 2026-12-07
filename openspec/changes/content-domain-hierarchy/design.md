# Design — Content Domain Hierarchy

Architecture design for inserting a `Domain` entity between `Technology` and `Framework`. This is
the document to review and approve before any code is written. Every claim below is grounded in a
codebase blast-radius analysis (2026-07-21); the affected `file:line` references are in the
appendix.

---

## 1. Target model

```
Technology
  └── Domain                 ← NEW
        └── Framework  (UI: "Learning Path")
              └── ContentItem (Lesson)
                    └── LessonSection ×4
                    └── Exercise ×N
```

**Example (Python):**

```
Python (Technology)
├── Core Language (Domain)
│     ├── Python Fundamentals (Path)
│     ├── Object-Oriented Programming (Path)
│     └── Advanced Python (Path)
├── Web Development (Domain)
│     ├── Flask Essentials (Path)
│     ├── Django Professional (Path)
│     └── FastAPI Bootcamp (Path)
├── Data Science (Domain)
│     ├── NumPy & Pandas (Path)
│     └── Machine Learning (Path)
└── Deployment (Domain)
      └── Docker & CI/CD (Path)
```

### ER diagram (catalog subtree)

```mermaid
erDiagram
    Technology  ||--o{ Domain       : "has top-level"
    Domain      ||--o{ Domain       : "has sub-domains (self-ref, nullable parent)"
    Domain      ||--o{ Framework    : "leaf domains have (was: Technology--Framework)"
    Framework   ||--o{ ContentItem  : "has"
    ContentItem ||--o{ LessonSection: "has"
    ContentItem ||--o{ Exercise     : "has"
    Framework   ||--o{ DataSource   : "has (unchanged)"
    Framework   ||--o{ GenerationRun: "has (unchanged)"

    Technology { uuid id  string slug  string name  timestamptz deleted_at }
    Domain     { uuid id  uuid technology_id  uuid parent_domain_id  string kind  string slug  string name  int order_index  timestamptz deleted_at }
    Framework  { uuid id  uuid domain_id  string slug  string name  string learning_level  int order_index  timestamptz deleted_at }
    ContentItem{ uuid id  uuid framework_id  string title  string slug }
    Exercise   { uuid id  uuid lesson_id  string slot_key }
```

The structural edits: (1) the **`Domain--Framework`** edge replaces **`Technology--Framework`**, and
(2) Domain is a **self-referencing tree** (`parent_domain_id` nullable) so specialization can nest to
any depth without a future migration. Everything below Framework is untouched because Framework keeps
its own primary key. Per D9, a domain is a *branch* (has sub-domains) or a *leaf* (has frameworks),
never both.

---

## 2. Data model

### 2.1 New `Domain` model (`models/content.py`) — a self-referencing tree

Mirrors the existing `Technology`/`Framework` contract (soft-delete, timestamps, slug/order), **plus
a nullable self-reference so domains can nest arbitrarily deep** (review decision D10, §11.1). This is
the key future-proofing: `Python → Web → Backend → FastAPI` is a chain of domains, and adding depth
later is data, not a migration.

| Column | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `technology_id` | UUID FK → `technologies.id` | `ON DELETE CASCADE`, indexed. **Denormalized on every node** — see §2.4 (D1) for why this is safe here but not on Framework. |
| `parent_domain_id` | UUID FK → `domains.id`, **nullable** | `ON DELETE CASCADE`. NULL = top-level domain under the technology; set = a sub-domain. Indexed. |
| `kind` | String(20), validated | `core` / `specialization` / `framework` / `library` / `tool`. Validated in Pydantic/service, **not a native PG enum** — aligns with the DB-standardization direction (backlog 1a moves enums→strings). Helps AI planning + UI iconography. |
| `name` | String(120) | |
| `slug` | String(120) | **unique among siblings** — `UniqueConstraint(technology_id, parent_domain_id, slug)`. Same slug can exist under different parents. |
| `description` | Text, nullable | |
| `icon` | String, nullable | |
| `order_index` | Integer, default 0 | display order among siblings |
| `is_active` | Boolean, default true | |
| `deleted_at` | timestamptz, nullable, indexed | soft-delete, matching Technology/Framework |
| `created_at` / `updated_at` | timestamptz | `server_default=func.now()`, `onupdate` |

Relationships:
- `technology = relationship("Technology", back_populates="domains")`
- `parent = relationship("Domain", remote_side=[id], back_populates="children")`
- `children = relationship("Domain", back_populates="parent", cascade="all, delete-orphan", order_by="order_index")`
- `frameworks = relationship("Framework", back_populates="domain", cascade="all, delete-orphan", order_by="Framework.order_index")`

### 2.1a Decision D9 — a domain contains sub-domains **XOR** learning paths, not both

The self-referencing tree introduces a question the flat design didn't have: **can one domain hold
both child domains AND learning paths?** (e.g. "Web" with a "FastAPI" sub-domain *and* a loose
"Flask Basics" path hanging directly off it.)

**Rule: a domain's children are either sub-domains or learning paths, never a mix.** A domain is
either a *branch* (has sub-domains, no direct frameworks) or a *leaf* (has frameworks, no
sub-domains). Enforced in the service layer on create (adding a framework to a domain that has
children is rejected, and vice-versa).

*Why:* without this rule the learner navigation is ambiguous — a domain page would have to render a
mixed list of "folders" and "courses," and the admin faces a fresh "sub-domain or path?" decision at
every node. The XOR rule keeps every level unambiguous: you are either drilling down or you have
arrived at courses. This is the rule that actually resolves the "is FastAPI a domain or a path?"
tension — FastAPI is a **branch domain** if it needs sub-topics (Auth, Background Tasks, …), or a
**leaf domain holding learning paths** if those sub-topics are just ordered courses. The admin picks
per node; the model stays clean either way.

### 2.2 `Framework` changes (`models/content.py`)

- **`technology_id` → `domain_id`** (FK → `domains.id`, `ON DELETE CASCADE`, `nullable=False`, indexed).
- `relationship("Technology", back_populates="frameworks")` → `relationship("Domain", back_populates="frameworks")`.
- Unique constraint `uq_framework_tech_slug (technology_id, slug)` → `uq_framework_domain_slug (domain_id, slug)` — **slug uniqueness is now per-domain**.

### 2.3 `Technology` changes

- `frameworks` relationship (`cascade="all, delete-orphan"`) → **`domains`** relationship. Technology
  no longer directly owns Frameworks; the cascade flows Technology → Domain → Framework → Lesson.

### 2.4 Decision D1 — no denormalized `technology_id` on Framework, but YES on Domain

`Framework` reaches its technology through `framework.domain.technology` — we do **not** keep a
`technology_id` column on Framework. But **every Domain node DOES carry `technology_id`**, even
nested ones. These look contradictory; the distinction is the whole point and worth stating clearly:

- **Framework.technology_id (removed):** a framework's parent *can change* — an admin can move a
  learning path from one domain to another. If a denormalized `technology_id` rode along, it could
  drift out of sync with the new domain's technology. That is the two-sources-of-truth trap this
  cycle paid for twice (the `hash_version` default; `slot_key`/`order_index`). So Framework derives
  its technology.
- **Domain.technology_id (kept on every node):** a domain's technology is **immutable** — a domain
  is never moved to a different technology (you would delete and recreate). And deriving a nested
  domain's technology by walking `parent → parent → root` on every "all domains for technology X"
  query is a recursive cost paid constantly. Because the value cannot drift (immutable) and the
  query is hot, this is a *justified, safe* denormalization. A service-layer check enforces that a
  child's `technology_id` always equals its parent's on create.

This is the difference between denormalizing a *mutable* relationship (dangerous) and an *immutable*
one (fine). The rule isn't "never denormalize" — it's "never denormalize something that can drift."

*The UI still needs the technology for breadcrumbs* — solved at the DTO layer (§4.3).

### 2.5 Unchanged, but now one level deeper

`ContentItem.framework_id`, `GenerationRun.framework_id`, `DataSource.framework_id`,
`ContentChunk.framework_id`, `ExerciseAttempt.exercise_id`/`lesson_id` — all keep their FKs and
behavior. Inserting Domain above Framework does not touch them. This is what makes the change
tractable: **the learner-data layer (attempts, revisions, progress) is completely unaffected.**

---

## 3. Migration strategy (the riskiest part — expand/contract, zero data loss)

The repo uses **Alembic for table alterations** (hybrid model, `CLAUDE.md`; current head
`c9f6a3b5d8e2`). `Framework.technology_id` is `nullable=False`, so this is a real alteration, not a
new-table `create_all`.

### 3.1 TWO Alembic migrations — expand then contract, guarded (revised per Phase-2 review)

The re-parent runs as a classic **expand → migrate code → contract** in **two** Alembic migrations,
not one. This is a deliberate revision of the original single-migration plan: a single migration that
renames `technology_id → domain_id` breaks every caller the instant it lands, so the intermediate
commits (repo, API, schema) would not build. Splitting expand from contract keeps **every commit
runnable**, which is locked rule R6 and the whole reason for the branch's commit discipline.

The `domains` table is created **inside the expand migration**, not via `create_all` — with an
`if not inspect(bind).has_table("domains"): ...` guard. *Why the guard:* Stage 3 this cycle failed in
production precisely because a new table (`exercise_revisions`) was `create_all`-created at startup
and the migration's unconditional `create_table` then hit `DuplicateTable`, failing the deploy
mid-flight. CD starts the backend before migrations run, so `create_all` always wins the race. The
`has_table` guard avoids it. (See `docs/postmortems/2026-07-21-v2-baseline-migration.md`.)

### 3.2 The phases, and why each is safe

| Phase | `frameworks` schema | Old code (`technology_id`) | New code (`domain_id`) | Safe? |
|---|---|---|---|---|
| **Before** | `technology_id` (NOT NULL) | ✅ works | — not written yet | ✅ |
| **Expand** (migration 1) | `technology_id` (now **nullable**) **+ `domain_id`** (backfilled, NOT NULL) | ✅ still works | ✅ works | ✅ |
| **Switch** (commits 3–6) | both columns | ❌ removed from code | ✅ works | ✅ |
| **Contract** (migration 2) | `domain_id` only | ❌ gone | ✅ works | ✅ |

At no phase is a running app reading a column that does not exist, and at no phase is the schema
mid-way through a rename. Rollback is one Alembic step in either direction.

**Expand migration (migration 1) — additive + backfill, nothing dropped:**
```
1. CREATE domains (guarded: skip if create_all already made it).
2. ADD frameworks.domain_id  (nullable at first, no constraint yet).
3. BACKFILL:
     for each technology:
         create Domain(technology_id=tech.id, parent_domain_id=NULL, kind='core',
                       name='Core', slug='core', order_index=0)   # top-level leaf domain
     update every framework: domain_id = (default Domain of its technology_id)
4. VERIFY: no framework has NULL domain_id, and every (domain_id, slug) is unique.
     Raise and roll back if either fails — never constrain bad data.
5. SET frameworks.domain_id NOT NULL; add FK ondelete=CASCADE; add uq_framework_domain_slug.
6. ALTER frameworks.technology_id  ->  NULLABLE  (NOT dropped). Old code keeps working;
     new code stops writing it. This is what makes both code paths valid during Switch.
```

**Contract migration (migration 2) — runs only after code is switched:**
```
7. DROP frameworks.technology_id  (and the old unique constraint uq_framework_tech_slug).
```

Step 4 self-verifies before any constraint lands, exactly like the `slot_key` backfill migration
(`f6c3d0e2b4a5`) — it raises on any NULL or duplicate, naming the rows, so a constraint never fails
opaquely on bad data.

### 3.2a Deprecation marker + contract precondition (locked per review)

- **`technology_id` is marked deprecated the moment expand lands.** The Framework model column carries
  a `# DEPRECATED — being removed by the contract migration; use framework.domain.technology` comment
  through the Switch phase, so no one wires it into new code by reflex.
- **The contract migration is gated on a zero-caller proof.** Before migration 2 is allowed to run,
  CI must prove **no source references `Framework.technology_id` / `technology_id=` on a framework**
  remain (a grep/AST check in the migration-drift job, same family as `test_llm_runnable.py`'s AST
  ban). Precondition → no callers left → contract permitted. This stops a contract from dropping a
  column that some un-migrated code still reads. Until that check is green, migration 2 does not land.

### 3.3 Default domain name — decision D2 (refined per review)

Two distinct cases, not one:
- **Migration backfill** (existing frameworks → a home domain): a single generic default per
  technology is fine, because an admin will reorganize afterward. Use **"Core"** (`kind=core`).
- **AI-generated defaults** (when the domain planner runs for a technology): the name should be
  **technology-appropriate**, not a fixed string — "Core Language" for Python, "Foundations" for AI,
  "Core .NET" for .NET. The domain planner already generates per-technology, so it produces natural
  names by construction; we just do not hard-code "Core" into the generator.

Backfill row: `Domain(technology_id=tech.id, parent_domain_id=NULL, kind='core', name='Core', slug='core', order_index=0)`.

**"Core" is a migration artifact, not a permanent product concept (locked rule R3).** The backfill
"Core" domain exists only to give pre-existing frameworks a home so the NOT-NULL constraint can land
without data loss. It is a *transitional* container, expected to disappear: when an admin opens the
technology and regenerates the curriculum, the AI proposes real domains (Core Language, Web
Development, Data Science, …), the admin moves/merges each framework into its true domain, and the
now-empty "Core" is deleted. The migration therefore **must not** treat "Core" as special or
permanent — it is an ordinary deletable domain, and nothing auto-recreates it. This is documented so
"Core" is never mistaken for a fixed top-level concept every technology must carry. (The migration
never auto-deletes it either — that would orphan the frameworks still under it; it goes away only
once an admin has moved everything out.)

### 3.4 Production reality check

Production today: **1 Technology (Python), 6 Frameworks** (5 empty, 1 with 12 lessons), post-reset.
The backfill creates **1 Domain ("Core") under Python** and repoints all 6 frameworks to it. Tiny
data, low risk — but the migration is written to handle N technologies generically.

### 3.5 Rollback

Each migration has a real `downgrade()`:
- **Contract `downgrade()`** re-adds `frameworks.technology_id` (nullable) and backfills it from
  `domain.technology_id`, restoring the Switch-phase schema — so a bad contract is one `alembic
  downgrade -1` away without data loss.
- **Expand `downgrade()`** re-tightens `technology_id` to NOT NULL, drops `domain_id`, its FK and
  unique constraint, and drops the `domains` table (guarded).

Plus the standing rule: a **verified backup** is taken before the production migration runs (the
pre-flight from the v2 reset is the template). Restoring the dump is the rollback of last resort.
Because the split keeps `technology_id` populated through Switch, a rollback at any point before
Contract needs no backfill at all — the old column never left.

---

## 4. Backend API & schema changes

### 4.1 New Domain CRUD (mirrors the Technology block in `admin.py`)

| Method | Route | Purpose |
|---|---|---|
| `POST` | `/technologies/{tech_id}/domains` | create a domain |
| `GET` | `/technologies/{tech_id}/domains` | list domains under a technology |
| `GET` | `/domains/{domain_id}` | fetch one |
| `PATCH` | `/domains/{domain_id}` | update |
| `DELETE` | `/domains/{domain_id}` | soft-delete (cascade to its paths/lessons) |
| `PATCH` | `/technologies/{tech_id}/domains/reorder` | reorder domains |

### 4.2 Framework routes re-parent to Domain

| Was | Becomes |
|---|---|
| `POST /technologies/{tech_id}/frameworks` | `POST /domains/{domain_id}/frameworks` |
| `GET /technologies/{tech_id}/frameworks` | `GET /domains/{domain_id}/frameworks` |
| `PATCH /technologies/{tech_id}/frameworks/reorder` | `PATCH /domains/{domain_id}/frameworks/reorder` |

`GET /frameworks/{fw_id}`, `PATCH`, `DELETE`, and all `/frameworks/{fw_id}/…` child routes
(syllabus, generate-all, datasource, content, restructure) are **structurally unchanged** — they
key off `fw_id`. Only the code inside `generate-metadata` and the optimize path that reads
`fw.technology_id` changes to `fw.domain.technology`.

**Decision D3 — transitional tech-wide framework listing.** The learner and some admin views may
want "all frameworks under a technology" without iterating domains. Provide `GET
/technologies/{tech_id}/frameworks` as a **read-only convenience** that joins through domains (kept
alongside the domain-scoped create/reorder). This eases the frontend migration and the learner
hierarchy fetch. Flag: keep permanently, or remove after the UI fully adopts domains?

### 4.3 Schemas (`schemas/content.py`)

- **New:** `DomainBase`, `DomainCreate`, `DomainUpdate`, `DomainOut` (with `technology_id`), mirroring
  the Technology schemas.
- **`FrameworkOut`:** `technology_id` → `domain_id`. **Additionally expose read-only derived fields
  for the UI:** `domain_name`, `technology_id`, `technology_name`. These are DTO denormalization for
  breadcrumbs (§2.4) — computed on read from the joined `domain.technology`, never stored.
- **Learner hierarchy response:** `GET /technologies/{tech_slug}/domains` returns `DomainOut[]`; the
  learner then fetches `/domains/{domain_id}/frameworks`. (Alternative: a single nested
  `TechnologyWithDomains` response — decision D4, below.)

### 4.4 Repository changes (`content_repository.py`)

Every method that assumes `Framework.technology_id` gains a Domain hop:
- `list_frameworks`, `create_framework`, `reorder_frameworks` → domain-scoped (slug/`display_order`
  scoping moves to domain).
- `soft_delete_technology`, `restore_technology`, `purge_expired_trash` → grow a **Domain tier** in
  their cascade/restore/purge walks (else domains orphan).
- `has_generating_lesson`, `has_indexing_dataset` → their `technology_id` branch resolves frameworks
  via `Framework.domain_id IN (domains of technology)`.
- `list_trash` → add a `"domain"` kind so soft-deleted domains appear in trash.
- **New:** `list_domains`, `create_domain`, `get_domain`, `update_domain`, `soft_delete_domain`,
  `restore_domain`, `reorder_domains`.

### 4.5 Analytics / progress joins

- `progress_repository.framework_progress` — the join `Framework.technology_id == Technology.id`
  becomes `Framework → Domain → Technology`; optionally add `domain_name` to the output.
- `admin_analytics` — add a `domains` count next to `technologies`/`frameworks`.
- `roadmap._published_lessons_for_track` — same three-table join instead of two.

---

## 5. AI curriculum generation

Today: `generate_curriculum_roadmap(technology)` returns a **flat** list of learning paths, grouped
only by a `learning_level` string. There is no domain tier, which is *why production has 6 ungrouped
paths*.

### 5.1 New two-tier planning

The "Generate Curriculum" flow becomes:

```
1. generate_domains(technology)            ← NEW: "what specializations exist for Python?"
2. for each domain:
       generate_learning_paths(technology, domain)   ← paths within the domain
3. for each path:
       generate_syllabus(technology, domain, path)   ← lessons within the path (existing, +domain context)
4. for each lesson: generate sections + exercises    ← UNCHANGED (domain-agnostic)
```

**Core-before-specialization ordering** is enforced at the domain layer: the domain planner is
prompted to order domains foundational-first (Core Language → Web/Data/AI → Deployment), and paths
within a domain basics→advanced. This prevents the "FastAPI before Variables" failure the current
flat model allows.

**The planner emits exactly ONE level of domains (locked rule R2).** The schema supports arbitrary
depth (D10), but `generate_domains` returns a *flat* list of top-level domains per technology — no
recursive sub-domain planning. Recursive planning would cascade into recursive prompting, recursive
validation, and recursive UI: exponential complexity for content that does not yet need it. Schema
ready, behavior simple. Sub-domain generation, when a real technology needs it, is an additive prompt
change on the same schema — no migration.

**Domains must be evergreen, not trend-chasing (locked rule R4).** `generate_domains` is prompted to
propose only **stable, long-lived** knowledge domains ("Web Development", "Data Science",
"Automation"), never volatile product/brand names or hype ("Cursor AI", "GPT-7", "ChatGPT"). The
technology catalog is a durable taxonomy; a domain named after this month's tool is stale by next
quarter. The prompt states this explicitly and gives good/bad examples.

### 5.2 Prompts that change

- **`curriculum_designer.py`** (primary) — either becomes a domain designer, or gains a `domain`
  output field per path plus a grouping instruction.
- **`curriculum_gap_reviewer.py`, `curriculum_granularity_reviewer.py`** — become domain-aware or run
  per-domain.
- **`learning_path_designer.py`, `syllabus_designer.py`** — gain `domain` context (threaded through
  so a path/lesson outline reflects its domain). `create_syllabus` resolves technology via
  `framework.domain.technology`.
- **Lesson content generation is unchanged** — sections/exercises key off `framework_id` and never
  reference the level above.

### 5.3 Decision D5 — generation entry point

Keep "Generate Curriculum" initiated at the **technology** level (generate the whole tree:
domains → paths → lessons), AND allow **per-domain** path generation (add paths to one domain).
This matches how admins actually work: bootstrap a technology once, then extend a domain later.

### 5.4 Note — this is also where the exercise-duplication fix lands (separate but adjacent)

The verification sample showed 10 exercise slots collapsing to 3 distinct questions (round-robin
over 3 objectives, generator has no memory of prior questions). That is a **generation-quality** bug
independent of the domain hierarchy, but both live in the generation layer. It is tracked separately
(backlog) and should be scheduled around the same work, not folded into this migration.

---

## 6. Content pool (import/export) — V1↔V2 compatibility

The pool format is **not versioned** and assumes a fixed 2-level directory depth
(`<tech>/<framework>/…`). Adding Domain makes it 3-level (`<tech>/<domain>/<framework>/…`), which a
naive importer cannot distinguish from V1.

### 6.1 Versioning — decision D6

Add a `format_version` field to a top-level `pool.json` (and/or `technology.json`). Export always
writes **V2** (3-level, with `domain.json` per domain dir and a `domain` key in lesson front-matter).
Import branches:
- **V2** (`format_version >= 2` or a `domain.json` present) → read domains as-is.
- **V1** (no version / 2-level) → synthesize a default `"Core"` domain per technology and import
  frameworks under it. Front-matter `domain` is optional; missing → default domain.

`scan_pool_dir` (dry-run) and `validate_pool` (`REQUIRED_FM`) gain the same domain awareness; the
recursive globs already tolerate extra directory depth.

### 6.2 Files affected

`pool_service.py` (`serialize_pool`, `import_pool`, `scan_pool_dir`, `_front_matter`,
`_framework_by_slug`), `scripts/{export,import,validate}_pool.py`, `scripts/ingest_python_topics.py`
(must create/resolve a Domain), and `scripts/reset_content.py` (add `domains` to its deletion
list — the reset script we just built).

---

## 7. Frontend changes

### 7.1 New navigation level

```
/admin  (technologies)
  → /admin/technologies/[techId]              ← BECOMES: Domains list (cards)
      → /admin/technologies/[techId]/domains/[domainId]   ← NEW: Learning Paths list
          → /admin/frameworks/[fwId]          ← Lessons (unchanged screen)
```

The current `admin/technologies/[techId]/page.tsx` (1250 lines — framework CRUD + curriculum modal +
reorder) is the highest-impact file. Cleanest split: that page becomes a **Domains** listing; its
framework CRUD/curriculum/reorder move to a new **domain-scoped** route.

**Sub-domains and the UI (D10 consequence).** Because Domain is a tree, the admin Domains list is not
a flat card grid — it is an **expandable tree** (a domain row can disclose child domains). To keep
Phase 2/3 bounded, the *route* structure above only models **one** domain level in the URL; nested
domains render as an in-page expandable tree under the same route, not as deeper `/domains/.../domains/...`
paths. This gives us the data-model flexibility now (no V3 migration) without a combinatorial routing
build in Phase 3 — deeper URL nesting can be added later if a technology actually grows a 3rd level.
See §11 for how much tree to build now vs let grow.

### 7.2 Learner side

`/learn/technologies/[techSlug]` (lists frameworks today) becomes a **Domains** list; a new
`/learn/technologies/[techSlug]/domains/[domainSlug]` lists paths. Lesson timeline and viewer are
unchanged (keyed by `fwId`/`lessonId`).

### 7.3 Services & types (`admin-service.ts`, `content-service.ts`)

- New `Domain` type + `listDomains`/`getDomain`/`createDomain`/`updateDomain`/`deleteDomain`/
  `reorderDomains`.
- `Framework` type: `technology_id` → `domain_id` (+ derived `domain_name`/`technology_name` for
  breadcrumbs).
- `listFrameworks(techId)` → `listFrameworks(domainId)` (plus the transitional tech-wide variant, D3).
- `createFramework`/`reorderFrameworks` → domain-scoped.
- `TaxonomyClassifyResult.kind` and `TrashKind` gain `domain`.

### 7.4 Cross-cutting touchpoints

- **Breadcrumbs** — `FrameworkHeader.tsx` (`Technologies / Learning Paths / {name}`) gains a Domain
  crumb; needs `domain_id`/`domain_name` on the framework.
- **Contribute page** — its Technology→Framework cascading dropdown gains a middle **Domain** select
  (Technology → Domain → Framework).
- **Trash page** — add a `domain` kind + copy.
- **Onboarding / track selection** — `learning_track` stays a **technology** slug (decision D7: do
  NOT scope tracks to domains; simpler and a "track" is reasonably a whole technology).

### 7.5 Auto-handled

Both layouts derive breadcrumbs from path segments, so new `/domains/` routes render automatically.
Sidebar/nav has no per-technology entries, so no new top-level nav item.

---

## 8. Design decisions summary (for the reviewer)

| # | Decision | Recommendation | Status |
|---|---|---|---|
| D1 | Denormalized `technology_id` on Framework? | **No** on Framework (mutable, can drift); **Yes** on every Domain (immutable, safe) — §2.4 | ✅ approved |
| D2 | Default domain name | Backfill: **"Core"**; AI-generated: technology-appropriate (not hard-coded) — §3.3 | ✅ refined per review |
| D3 | Keep tech-wide framework listing? | Yes, read-only convenience during/after transition | ✅ approved |
| D4 | Learner hierarchy: separate calls vs nested | Separate calls (`/domains`, then `/domains/{id}/frameworks`) | ✅ approved |
| D5 | Curriculum generation entry point | Technology-level (whole tree) **and** per-domain | ✅ approved |
| D6 | Pool format versioning | Add `format_version`; V1 imports into a default "Core" domain | ✅ approved |
| D7 | Scope `learning_track` to domain? | **No** — stays a technology (deferred) | ✅ approved |
| D8 | `ChatSession.domain_id`? | **No** — defer | ✅ approved |
| **D9** | Domain children: sub-domains XOR learning paths? | **XOR** — a domain is a branch or a leaf, never both (§2.1a). Resolves "is FastAPI a domain or a path?" | **NEW — confirm** |
| **D10** | Self-referencing Domain tree (`parent_domain_id`)? | **Yes** — nullable self-FK, arbitrary depth. The future-proofing you asked for; no V3 migration (§2.1, §11) | **NEW — approved per review** |
| **D11** | `Domain.kind` enum | **Yes** — validated String (not native PG enum), values core/specialization/framework/library/tool (§2.1) | **NEW — approved per review** |
| **D12** | Explicit `Roadmap` entity in THIS change? | **No — out of scope.** Additive, non-precluding; belongs in its own change (§11) | **NEW — pushback, see §11** |

---

## 9. Risks

| Risk | Severity | Mitigation |
|---|---|---|
| Data loss in the FK swap (`technology_id` NOT NULL) | **High** | Expand/contract with self-verifying backfill (raise on NULL/dup before the destructive step); verified backup before prod run; tested up+down on a scratch DB + a restored copy of prod. |
| `create_all` vs Alembic race on the new `domains` table | **High** (bit us in Stage 3) | Create `domains` **in the migration** with a `has_table` guard; do not rely on `create_all`. |
| Cascade/soft-delete/purge walks miss the new Domain tier → orphaned rows | Medium | Regression tests asserting Technology delete → domains → frameworks → lessons all soft-delete and restore; purge test with a Domain tier. |
| Public API contract change (framework create/list/reorder routes) breaks the frontend mid-migration | Medium | Ship backend first with the transitional tech-wide read (D3); frontend adopts domain routes in Phase 3; old routes 308-redirect or coexist until the UI is cut over. |
| Pool import mis-reads a V1 dir as a V2 domain dir | Medium | `format_version` discriminator + `domain.json`-presence detection; default-domain synthesis for V1. |
| Scope creep — folding the exercise-duplication fix or empty-path cleanup into this migration | Low | Explicitly out of scope (§5.4); separate backlog items. |
| **Recursive-tree complexity** — the self-referencing Domain tree (D10) makes queries, cascade/soft-delete/purge, and the admin UI materially harder than a fixed level | **Medium** | Cascade/soft-delete/purge must be tree-correct (recursive), not single-level — regression tests over a 3-deep tree. The admin UI is an expandable tree, not flat cards. See §11 for how much of the tree to build in Phase 2 vs let grow. Honest note: this roughly doubles the Domain-layer effort vs a flat level — it is worth it for the no-V3-migration payoff, but it is not free. |

---

## 10. Rollout — phased, on a dedicated branch, small commits

Matches the phasing you specified. Each phase is independently reviewable; nothing deploys until its
phase is green and, for the data migration, explicitly approved.

- **Phase 1 — Design (this document).** No code. → your approval.
- **Phase 2 — Backend.** `Domain` model; the expand/contract migration (tested up+down on scratch +
  a restored prod copy); repository methods; Domain CRUD + re-parented framework routes; schemas;
  analytics/roadmap joins. Full suite + drift check green. Not deployed to prod yet.
- **Phase 3 — Frontend.** Domains pages (admin + learner), re-parented framework CRUD, breadcrumbs,
  services/types, contribute dropdown, trash kind. Builds + type-checks clean.
- **Phase 4 — AI generation.** Domain planner + two-tier curriculum flow; prompt updates; syllabus
  domain context. Verified by generating a sample tree and reviewing structure.
- **Phase 5 — Data migration + QA.** Backup → run migration on prod (off-hours, verified) → smoke
  test the full hierarchy end-to-end → pool V1↔V2 round-trip → regression. Update `CLAUDE.md`,
  `docs/architecture`, and the content-pool feature doc. Archive this change.

Branch: `feat/content-domain-hierarchy`. Commits: small and logical (model, migration, repo, API,
schemas as separate commits in Phase 2; etc.), per the established discipline.

---

## Appendix — blast-radius file references

Grounding for the above (from the 2026-07-21 analysis). Not exhaustive; the highest-impact anchors:

**Backend data/API:** `models/content.py:104-109` (Technology.frameworks), `:115` (unique
constraint), `:118-121` (Framework.technology_id FK), `:149` (Framework.technology rel);
`content_repository.py` `soft_delete_technology:92`, `restore_technology:116`, `list_frameworks:143`,
`create_framework:157`, `reorder_frameworks:213`, `has_generating_lesson:388`,
`has_indexing_dataset:405`, `purge_expired_trash:435`, `list_trash:423`; `admin.py` framework CRUD
`:335,:353,:415`, `generate-metadata:382-401`, delete guards `:272-282`; `content.py:58-63` (learner
framework fetch); `admin_analytics.py:50`; `roadmap.py:160-173`; `progress_repository.py:224-253`;
`schemas/content.py` FrameworkOut `:84-91` (`technology_id` at `:86`); `main.py:28-32` (model
registration).

**AI generation / pool:** `llm_service.py` `generate_curriculum_roadmap:1169`,
`generate_framework_metadata:1137`, `generate_syllabus:1114`, gap/granularity reviewers `:1271,:1297`;
prompts `curriculum_designer.py`, `learning_path_designer.py`, `syllabus_designer.py`,
`curriculum_gap_reviewer.py`, `curriculum_granularity_reviewer.py`; `content_generation.py`
`create_syllabus:380`, `propose_syllabus_restructure:432`; `admin.py` `generate-curriculum:284`,
`syllabus:488`, `generate-all:512`; `pool_service.py` layout `:8-18`, `serialize_pool:206`,
`import_pool:338`, `scan_pool_dir:450`, `_front_matter:147`, `_framework_by_slug:326`;
`scripts/{export,import,validate}_pool.py`, `scripts/ingest_python_topics.py:44-56`,
`scripts/reset_content.py`.

**Frontend:** `admin/technologies/[techId]/page.tsx` (framework CRUD + curriculum + reorder),
`admin/frameworks/[fwId]/_components/FrameworkHeader.tsx` (breadcrumb),
`(dashboard)/learn/technologies/[techSlug]/page.tsx` (learner two-level browse),
`domains/curriculum/api/admin-service.ts` + `domains/curriculum/api/content-service.ts` (types + `listFrameworks`/`createFramework`/
`reorderFrameworks` + new Domain CRUD), `(dashboard)/contribute/page.tsx` (cascading dropdown),
`admin/page.tsx` + `admin/trash/page.tsx` (taxonomy/trash kinds, pool scan display).

---

## 11. Deferred-but-not-precluded: the tree depth, and the Roadmap idea

Two review requests land here. One I'm folding in; one I'm pushing back on. Being explicit about
which is which is the point of this section.

### 11.1 Self-referencing tree — folded in, but scoped (D10)

You asked to verify the Domain entity can support child domains **in the future without a V3
migration**. It can, and the design now guarantees it: `parent_domain_id` (nullable self-FK,
`ON DELETE CASCADE`), sibling-scoped slug uniqueness, `kind`, and the branch-XOR-leaf rule (D9) are
all in the schema from day one. **The column exists; deep trees are supported by the data model
immediately.**

What I am deliberately **not** building in Phase 2/3 is the full deep-tree *experience*:

- **Data model:** full tree now — arbitrary depth, recursive cascade/soft-delete/purge, recursive
  slug-path resolution. This is where the flexibility must live, because *this* is what a later
  migration would be forced to add. It ships in Phase 2.
- **UI / routing:** **one** visible level in the URL; nested domains render as an in-page expandable
  tree (§7.1). Deeper `/domains/.../domains/` routing is added only when a real technology grows a
  third level. Building N-deep routing/breadcrumbs speculatively is the kind of "just in case" work
  that doesn't earn its complexity yet.
- **AI generation:** the planner emits **one** level of domains per technology in Phase 4 (core →
  specialization). Recursive sub-domain generation is a prompt change on top of the same schema —
  additive, no migration — so it waits until content actually needs it.

Net: the *schema* is future-proof now (your non-negotiable); the *depth of tooling* grows with real
need instead of all at once. Honest cost note — even scoped this way, the self-referencing tree
roughly **doubles the Domain-layer engineering** versus a flat level: recursive queries, tree-correct
cascade/restore/purge, and an expandable admin tree instead of a card grid. It's the right call for
the no-V3-migration goal, but it is not free, and I'd rather say so now than discover it in Phase 2.

### 11.2 Explicit `Roadmap` entity — pushed back, out of scope (D12)

You floated a separate `Roadmap` entity (Technology → Roadmap → Domain → Learning Path; "same
content, different roadmaps"). I recommend **keeping it out of this change**, for three reasons:

1. **It's a different axis.** Domain/Framework is the *catalog structure* — where content lives, one
   home per path. A "roadmap" is a *curated ordering/selection over* that catalog — a many-to-many
   view that references domains/paths that already exist. Folding a cross-cutting view into a
   structural migration mixes two concerns and enlarges the riskiest part of this change (the
   expand/contract data migration) for something that doesn't need to touch the hierarchy at all.
2. **It's purely additive and non-precluding.** A `Roadmap` is a new table plus a join to
   existing `domain`/`framework` rows. Nothing in this design blocks it later — no column has to be
   reshaped, no FK re-pointed. It sits cleanly *on top of* the finished hierarchy. So there is zero
   cost to deferring it and real cost to bundling it.
3. **It overlaps work already on the books.** Personalized/curated learning journeys already have a
   home: `users.roadmap_data`, the `roadmap.py` API, and backlog item 0 ("Learner Intelligence &
   Mentor Engine"). A first-class `Roadmap` entity should be designed *there*, against those
   requirements, not reverse-engineered into a catalog migration.

**Disposition:** `Roadmap` is explicitly out of scope for `content-domain-hierarchy`. This design
does not preclude it and, by finishing the Domain/Framework structure cleanly, makes it *easier* to
add later as its own change. When you want it, it deserves its own proposal against the
learner-journey requirements — I'd rather build it right than staple it on here.

---

## 12. Locked implementation rules (Phase 2 gate)

Non-negotiable rules from the Phase-2 sign-off. These are constraints on *how* the code is written,
not open decisions. Each has a home in the sections above; collected here so nothing is lost.

### R1 — Business identity is the slug chain, never the UUID

The public/business identity of any catalog node is its **slug path**:
`technology_slug → domain_slug → framework_slug` (and lesson slug). UUIDs are a **persistence-layer +
admin-console-addressing concern only** — they never appear in a URL, SEO surface, pool export/import,
bookmark, or AI prompt that represents identity.

- **Learner routes** are slug-based already in this design (`/learn/technologies/[techSlug]/domains/[domainSlug]`);
  Domain adds `slug` as a first-class, indexed, sibling-unique column from day one (§2.1).
- **Pool export/import** keys on slugs and directory names (`<tech>/<domain>/<framework>/…`), never UUIDs (§6).
- **AI prompts** that reference the hierarchy use names/slugs, never UUIDs.
- **Admin console** URLs (`/admin/.../[domainId]`) may address rows by id — that is private internal
  tooling, not a business-identity surface. This is the one deliberate internal use of the UUID.
- **Consequence:** a slug is stable identity, so renaming one breaks bookmarks/SEO. Slug edits are a
  deliberate admin action (with the sibling-uniqueness check), not a side effect of renaming a `name`.

### R2 — AI generation stops at one domain level

The schema is a recursive tree (D10); **generation is not**. `generate_domains` emits a flat list of
top-level domains per technology. No recursive sub-domain planning/prompting/validation. Schema ready,
behavior simple. (§5.1) Deeper generation is a later additive prompt change, no migration.

### R3 — "Core" is a migration artifact, not a permanent concept

The backfill "Core" domain is a transitional home for pre-existing frameworks. It is an ordinary
deletable domain that disappears once an admin regenerates real domains and moves frameworks out.
Nothing treats "Core" as special/permanent, and nothing auto-recreates it. (§3.3)

### R4 — Domains must be evergreen

`generate_domains` proposes only stable, long-lived knowledge domains (Web Development, Data Science,
Automation), never volatile product/brand/hype names (Cursor AI, GPT-7). The prompt states this with
good/bad examples. (§5.1)

### R5 — Move-subtree integrity is an acceptance test (Phase 2)

Moving a framework (or a whole sub-domain) from one domain to another MUST preserve all downstream
data and update only identity/derivation. Concretely, given `Python → Web → FastAPI`, moving
`FastAPI` to `Backend APIs`:

- lessons survive; exercises survive; **learner `ExerciseAttempt`/progress survive** (they key off
  `framework_id`/`exercise_id`, which do not change on a move);
- the framework's derived breadcrumb/URL updates (new `domain_id` → new `domain_name`/slug path);
- **no duplicated rows** — a move is an `UPDATE` of the parent FK, never a copy-then-delete.

This is the single test that proves the re-parenting is a pointer change, not a content rebuild. It
ships as a Phase 2 acceptance test (tasks 2.9).

### R6 — Small, independently-buildable commits

Phase 2 lands as small logical commits, each independently buildable and reviewable, in order:
(1) Domain model, (2) Alembic migration, (3) repository, (4) CRUD API, (5) schemas, (6) tests,
(7) frontend integration (Phase 3, later). If the migration or repository layer has an issue, both
rollback and review stay simple. (§10, tasks Phase 2)
