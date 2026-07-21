# Tasks — Content Domain Hierarchy

Phased. **Nothing in Phase 2+ starts until Phase 1 (design) is approved.** Each phase is its own
set of small, logical commits on `feat/content-domain-hierarchy`. The production data migration
(Phase 5) needs its own explicit go-ahead, like the v2 reset did.

**Locked implementation rules (design §12), binding on every task below:** R1 slug = business
identity, UUID never exposed; R2 AI generation stops at one domain level; R3 "Core" is a deletable
migration artifact, not permanent; R4 domains are evergreen (no trend/brand names); R5 move-subtree
preserves all learner data (acceptance test); R6 small independently-buildable commits, in order
(model → migration → repo → API → schemas → tests → frontend).

## ✅ Current state — 2026-07-21 (backend V2 FROZEN; zero technology_id refs; frontend = Phase 3)

Backend V2 is complete: the contract migration dropped `Framework.technology_id`, a CI guard
enforces zero references, and `docs/architecture/content-v2.md` records the frozen truth. Tagged
`v2-content-architecture`. Next: Phase 3 frontend, then Mentor Engine Phase 0 — both on this frozen
foundation. Full history below.



Phase 2 core backend is complete and green. Commits on `feat/content-domain-hierarchy`:
- Phase 1 design **approved** (`0f07c49`); expand/contract split refinement (`41bbded`).
- **Commit 1 — Domain model** (`fc54366`): self-nesting tree, `kind`, sibling-unique slug. Verified.
- **Commit 2 — EXPAND** (`e654710`): Framework re-parent (model) + expand migration `d1a2b3c4e5f6`.
  **Tested up→down→up on a scratch Postgres** simulating the real prod deploy sequence — ALL CHECKS
  PASSED (Core backfilled, frameworks repointed, `technology_id` nullable, lesson survived, downgrade
  clean, re-upgrade idempotent). Prod DB never touched.
- **Commit 3 — repository** (`6c42d94`): Domain CRUD, D9 branch-XOR-leaf guard, tree-correct
  soft-delete/restore, `move_domain`/`move_framework` (R5), domain-aware Technology cascade + trash.
  7 tests incl. the R5 move-subtree acceptance (learner ExerciseAttempt survives).
- **Commit 4 — schemas** (`514c341`): Domain{Base,Create,Update,Out}, move/reorder requests;
  `FrameworkOut` gains `domain_id` + derived `domain_name`/`technology_name` via `from_framework`.
- **Commit 5 — admin API** (`211d2b9`): Domain CRUD + reorder + move, `/domains/{id}/frameworks`
  create/list, `/frameworks/{id}/move`; delete-guards over the subtree. 4 HTTP tests (D9 → 422,
  R5 move, admin-only). Full domain+content+review suites green (36 passed).

### Remaining `Framework.technology_id` read-callers to switch before CONTRACT can drop the column

Enumerated 2026-07-21 (grep). The deprecated column is still populated, so all of these WORK today;
each must move to `framework.domain.technology` (or a Domain join) before the contract migration:
- **Phase 2 (next, commit 6):** `admin.py:175,396,954` (get_technology(fw.technology_id) → fw.domain.technology),
  `roadmap.py:163` (join Technology via Domain), `progress_repository.py:236` (analytics join via Domain),
  learner-facing domain browse in `content.py` (new).
- **Phase 4 (AI):** `content_generation.py:383,440` (`create_syllabus` resolves tech via framework.domain).
  Lucy grounding `lucy_service.py:318` (Framework.technology_id filter → via domain).
- **Phase 5 (pool):** `pool_service.py:329,367` (V1↔V2 import/export).
- NOTE `chat.py`/`chat_repository.py` `technology_id` is **ChatSession.technology_id**, a different
  column — NOT in scope.

**⇒ CONTRACT (commit 7) is correctly gated far downstream:** it cannot drop `frameworks.technology_id`
until the Phase 4 (AI) and Phase 5 (pool) callers above are also switched. Until then the column stays,
deprecated but functional. This is the expand/contract discipline working as intended.

**Verified facts (so a resume doesn't re-investigate):**
- Migration chain is a **single clean linear head**: `d1a2b3c4e5f6 → c9f6a3b5d8e2 → … → 0001_baseline`.
- **Terminology:** exactly ONE new level, `Domain` (self-nesting tree). "Learning Path" is the UI
  label for the existing `Framework`, re-parented under `Domain` — there is **no** separate
  Learning-Path entity.

**⚠️ Working-tree hygiene — the tree also holds UNRELATED uncommitted work:** the Mentor-OS / Roadmap
docs (`docs/product/mentor-engine-vision.md`, `docs/plans/learner-intelligence-mentor-engine-design.md`,
and edits to `docs/backlog.md` / `docs/README.md`) are a **different axis** (design §11.2, D12 — out of
scope for this change) and must be committed **separately** — never folded into a domain-hierarchy commit.

**Next steps, in order (SWITCH phase — every commit stays runnable):**
1. Tasks **2.5 → 2.6 → 2.7 → 2.8 → 2.9** (repository → schemas → API → analytics → tests), moving all
   code to `domain_id` / `framework.domain.technology`; update Framework-constructing test fixtures.
2. Then the **gated CONTRACT** (2.10): once CI/grep proves zero `Framework.technology_id` callers
   remain, drop `technology_id` + set `domain_id` NOT NULL. Also: run EXPAND against a restored copy
   of prod + a formal drift check before the production data migration (Phase 5).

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
- [x] 2.2 **(commit 2 — EXPAND, `e654710`)** Framework model gains `domain_id` (nullable through
      expand/switch, FK→domains CASCADE) + `domain` relationship + `uq_framework_domain_slug`; add
      `Domain.frameworks` (owner-side cascade); **keep** `technology_id` but relax it to **nullable**
      and mark it `# DEPRECATED — use framework.domain.technology`; `Technology.frameworks` /
      `Framework.technology` → `viewonly` (Domain is the owner). Expand Alembic migration
      `d1a2b3c4e5f6`: create `domains` (has_table-guarded) + add `domain_id` (guarded) +
      self-verifying backfill (Core domain per tech, raise on NULL) + `uq_framework_domain_slug` +
      relax `technology_id` to nullable. App stays green (both columns). NOTE: `domain_id` NOT NULL
      is deferred to the CONTRACT migration (2.10) so no existing `Framework(...)` fixture breaks
      during switch — a minor consistency refinement of §3.2, model+migration stay in sync.
- [x] 2.3 EXPAND migration tested on a **scratch Postgres** (up → down → up), simulating the real
      prod deploy sequence (create_all(new model) → revert to OLD prod shape → stamp c9f6a3b5d8e2 →
      seed 1 tech / 2 frameworks / 1 lesson → deploy-time create_all → upgrade → downgrade →
      re-upgrade). **ALL CHECKS PASSED**: Core backfilled, frameworks repointed, `technology_id`
      nullable, lesson survived, downgrade reversed cleanly, re-upgrade idempotent. Prod DB never
      touched. Remaining for later: a run against a **restored copy of prod** + a formal drift check.
- [x] 2.10 **(commits 7–10 — SWITCH callers + CONTRACT, done)** All callers switched off
      `Framework.technology_id` (commit 7 repository shims, 8 AI/Lucy, 9 pool), then the contract
      migration `e2b3c4d5f6a7` dropped `frameworks.technology_id` + `uq_framework_tech_slug`, set
      `domain_id` NOT NULL, removed the model column + `Technology.frameworks` + write-syncs.
      CI guard `test_no_framework_technology_id_references.py` enforces zero references. Verified
      up→down→up on scratch Postgres. **⇒ backend V2 architecture frozen.**
- [x] 2.5 **(commit 3, `6c42d94`)** Repository: Domain CRUD incl. sub-domain create/list + the D9
      branch-XOR-leaf guard; `create_framework_under_domain` / `list_frameworks_for_domain`;
      `move_domain` / `move_framework` (R5); tree-correct `soft_delete_domain`/`restore_domain` +
      domain-aware `soft_delete_technology`/`restore_technology`/`purge_expired_trash`; `has_generating_lesson`
      / `has_indexing_dataset` gain a `domain_id` scope (commit 5); `domain` trash kind. Old
      technology-scoped framework methods kept (removed at contract).
- [x] 2.6 **(commit 4, `514c341`)** Schemas: `DomainBase/Create/Update/Out` + move/reorder requests;
      `FrameworkOut` gains `domain_id` + derived `domain_name`/`technology_name` (via `from_framework`);
      `technology_id` now Optional (dropped at contract).
- [~] 2.7 API: **(commit 5, `211d2b9`, admin done)** Domain CRUD + reorder + **move** (domain + framework,
      R5); `/domains/{id}/frameworks` create/list; transitional tech-wide framework routes kept (D3).
      REMAINING: `generate-metadata` (`admin.py:396`) + `admin.py:175,954` hop via `fw.domain.technology`;
      learner-facing lookups by **slug** (R1) — commit 6.
- [ ] 2.8 Analytics/roadmap: three-table joins in `framework_progress` (`progress_repository.py:236`)
      and `roadmap` (`roadmap.py:163`) via Domain; `domains` count in analytics — commit 6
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
