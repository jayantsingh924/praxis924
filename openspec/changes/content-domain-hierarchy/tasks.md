# Tasks — Content Domain Hierarchy

Phased. **Nothing in Phase 2+ starts until Phase 1 (design) is approved.** Each phase is its own
set of small, logical commits on `feat/content-domain-hierarchy`. The production data migration
(Phase 5) needs its own explicit go-ahead, like the v2 reset did.

**Locked implementation rules (design §12), binding on every task below:** R1 slug = business
identity, UUID never exposed; R2 AI generation stops at one domain level; R3 "Core" is a deletable
migration artifact, not permanent; R4 domains are evergreen (no trend/brand names); R5 move-subtree
preserves all learner data (acceptance test); R6 small independently-buildable commits, in order
(model → migration → repo → API → schemas → tests → frontend).

## Phase 1 — Design & approval

- [x] 1.1 Blast-radius analysis (backend data/API, AI generation + pool, frontend)
- [x] 1.2 `proposal.md`, `design.md` (ER, migration, API/UI/AI, risks, rollout), `tasks.md`
- [ ] 1.3 Reviewer resolves decisions D1–D8 (esp. **D2 default domain name**) and approves the design
- [x] 1.4 Write the delta spec for the catalog hierarchy (`specs/admin-content/spec.md` delta) with
      decisions locked — captures the self-referencing tree (D10), `kind` (D11), the branch-XOR-leaf
      rule (D9), technology-derivation on Framework (D1). `openspec validate` passes. `Roadmap` (D12)
      recorded out of scope in design §11.2 + tasks Out-of-scope.

## Phase 2 — Backend (expand/contract, every commit runnable — R6)

Migration runs as **expand → switch code → contract** in TWO Alembic migrations (design §3.1/§3.2),
so no intermediate commit leaves the app un-buildable. Commit order below.

- [x] 2.1 **(commit 1)** Add the `Domain` model (`models/content.py`) — self-referencing tree
      (`parent_domain_id` nullable self-FK `ON DELETE CASCADE`), `kind` validated String
      (core/specialization/framework/library/tool, NOT a PG enum), `technology_id` denormalized on
      every node (D1), sibling-scoped unique `(technology_id, parent_domain_id, slug)`, `parent`/
      `children` relationships; register it in `main.py`. Purely additive (new table).
- [ ] 2.2 **(commit 2 — EXPAND)** Framework model gains `domain_id` (NOT NULL, FK→domains CASCADE) +
      `domain` relationship + `uq_framework_domain_slug`; add `Domain.frameworks`; **keep**
      `technology_id` but relax it to **nullable** and mark it `# DEPRECATED — use
      framework.domain.technology` (contract drops it later). Expand Alembic migration: create
      `domains` (has_table-guarded) + add `domain_id` (nullable) + self-verifying backfill (Core
      domain per tech, raise on NULL/dup) + set `domain_id` NOT NULL + FK + uq + relax
      `technology_id` to nullable. App stays green (both columns).
- [ ] 2.3 Test the EXPAND migration up + downgrade on a scratch Postgres AND on a restored copy of
      prod; confirm zero framework/lesson/exercise/attempt loss and a clean drift check
- [ ] 2.10 **(commit 7 — CONTRACT, gated)** Only after 2.5–2.9 switch all code to `domain_id`:
      CI/grep proves **zero `Framework.technology_id` references** remain (contract precondition,
      design §3.2a); then contract Alembic migration drops `frameworks.technology_id` +
      `uq_framework_tech_slug`, remove the model column + `Technology.frameworks`. Test up+downgrade.
- [ ] 2.5 Repository: new Domain methods (incl. sub-domain create/list under a parent + the D9
      branch-XOR-leaf guard: a domain with children rejects frameworks and vice-versa); re-scope
      `list/create/reorder_frameworks` to domain; grow the Domain tier in `soft_delete_technology` /
      `restore_technology` / `purge_expired_trash` **recursively (tree-correct, not single-level)**;
      recursive slug-path resolution; fix `has_generating_lesson` / `has_indexing_dataset`; add the
      `domain` trash kind
- [ ] 2.6 Schemas: `DomainBase/Create/Update/Out`; `FrameworkOut` `technology_id`→`domain_id` + derived
      `domain_name`/`technology_id`/`technology_name`
- [ ] 2.7 API: Domain CRUD + reorder + **move** (re-parent a domain/framework, R5); re-parent
      framework create/list/reorder to `/domains/...`; keep the transitional tech-wide framework read
      (D3); fix `generate-metadata` / optimize to hop via `fw.domain.technology`. Learner-facing lookups
      resolve by **slug**, not UUID (R1)
- [ ] 2.8 Analytics/roadmap: three-table joins in `framework_progress` and `roadmap`; `domains` count
      in analytics
- [ ] 2.9 Tests: Domain CRUD; sub-domain create + the D9 XOR guard; **cascade/restore/purge over a
      3-deep tree** (not just one level); recursive slug-path resolution; framework re-parenting;
      sibling-scoped slug uniqueness; the migration self-verify; **R5 move-subtree acceptance test**
      (move a framework/sub-domain to another domain → lessons + exercises + learner attempts/progress
      survive, breadcrumb/slug-path updates, zero duplicated rows — a pointer UPDATE, not a rebuild).
      Full backend suite + drift check green
- [ ] 2.10 `reset_content.py`: add `domains` to the deletion set (leaf-to-root order)

## Phase 3 — Frontend

- [ ] 3.1 `admin-service.ts` / `content-service.ts`: `Domain` type + CRUD; `Framework.domain_id`;
      `listFrameworks(domainId)` (+ tech-wide variant); domain-scoped create/reorder; taxonomy/trash kinds
- [ ] 3.2 Admin: technology page → **Domains** as an **expandable tree** (row discloses child
      domains), NOT a flat card grid; new domain-scoped Learning-Paths route (move framework
      CRUD/curriculum/reorder there). Per §7.1: one domain level in the URL, deeper nesting renders
      in-page — do NOT build N-deep `/domains/.../domains/` routing speculatively
- [ ] 3.3 Admin: `FrameworkHeader` breadcrumb gains a Domain crumb
- [ ] 3.4 Learner: `/learn/technologies/[techSlug]` → Domains; new `/domains/[domainSlug]` → paths
- [ ] 3.5 Contribute page: Technology → **Domain** → Framework cascading dropdown
- [ ] 3.6 Trash page: domain kind + copy
- [ ] 3.7 `next build` + `tsc` clean; verify hierarchy nav end-to-end at 375px and desktop

## Phase 4 — AI curriculum generation

- [ ] 4.1 `generate_domains(technology)` step + prompt: foundational-first ordering; **one** domain
      level per technology (R2 — recursive sub-domain generation deferred, additive, no migration);
      technology-appropriate names, not hard-coded "Core" (D2); **evergreen domains only** — stable
      long-lived taxonomy, no trend/brand/hype names, with good/bad examples in the prompt (R4)
- [ ] 4.2 Two-tier flow: domains → paths-per-domain → lessons-per-path; wire into
      `generate-curriculum` (technology-level) and add per-domain path generation
- [ ] 4.3 Update prompts: `curriculum_designer`, gap/granularity reviewers, `learning_path_designer`,
      `syllabus_designer` (domain context); `create_syllabus` resolves tech via `framework.domain.technology`
- [ ] 4.4 Verify by generating a sample tree (e.g. Python) and reviewing domain→path→lesson structure
      and core-before-specialization ordering

## Phase 5 — Content pool, data migration, QA, docs

- [ ] 5.1 Pool V2 format: `format_version`, `domain.json`, `domain` front-matter key; export writes V2
- [ ] 5.2 Import branches V1 (synthesize default "Core" domain) vs V2; update `scan_pool_dir`,
      `validate_pool` (`REQUIRED_FM` + `domain`), `ingest_python_topics`
- [ ] 5.3 Pool round-trip test: export V2 → import → identical hierarchy; import a V1 pool → default domain
- [ ] 5.4 **Production data migration** (own approval): verified backup → run migration off-hours →
      verify every framework/lesson/exercise/attempt survived → smoke-test the full hierarchy
- [ ] 5.5 Docs: `CLAUDE.md` (new hierarchy + the create_all/Alembic guard reused here),
      `docs/architecture/database-design.md`, content-pool feature doc; archive this change

## Out of scope (tracked separately, do NOT fold in)

- Exercise-duplication generation fix (backlog) — adjacent, same layer, separate work
- Empty-path / curriculum cleanup on current prod content
- `learning_track` domain scoping (D7 = no), `ChatSession.domain_id` (D8 = no), taxonomy domain tier
- **Explicit `Roadmap` entity (D12 = no)** — additive and non-precluding; belongs in its own change
  against the learner-journey requirements (`users.roadmap_data`, `roadmap.py`, backlog item 0), not
  bundled into this structural migration. See design §11.2.
- **Deep-tree tooling beyond the data model** — N-deep URL routing, recursive AI sub-domain
  generation. The *schema* supports arbitrary depth now (no V3 migration); the *tooling* grows with
  real need. See design §11.1.
