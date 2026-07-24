# Tasks — Content Domain Hierarchy

Phased. **Nothing in Phase 2+ starts until Phase 1 (design) is approved.** Each phase is its own
set of small, logical commits on `feat/content-domain-hierarchy`. The production data migration
(Phase 5) needs its own explicit go-ahead, like the v2 reset did.

**Locked implementation rules (design §12), binding on every task below:** R1 slug = business
identity, UUID never exposed; R2 AI generation stops at one domain level; R3 "Core" is a deletable
migration artifact, not permanent; R4 domains are evergreen (no trend/brand names); R5 move-subtree
preserves all learner data (acceptance test); R6 small independently-buildable commits, in order
(model → migration → repo → API → schemas → tests → frontend).

## ✅ Current state — 2026-07-24 (backend V2 FROZEN + merged to `main` + LIVE in prod; **Phase 2 100% verified**; remaining = Phase 3 frontend / Phase 4 AI-gen / Phase 5 pool)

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
- [x] 2.8 Analytics/roadmap: three-table joins via Domain. **Verified 2026-07-24** —
      `progress_repository.py:235–237` and `roadmap.py:162–165` both join
      `ContentItem → Framework → Domain → Technology`.
- [x] 2.9 Tests. **Verified 2026-07-24** — `test_domain_repository.py` + `test_domain_api.py` cover:
      domain-tree create + sibling-slug uniqueness, D9 branch-XOR-leaf, framework-under-domain,
      **R5 move-framework preserves learner data (ExerciseAttempt survives)**, move-domain cycle-reject +
      reparent, soft-delete/restore subtree, admin-only API. Thin edges (explicit 3-deep *purge*,
      recursive slug-path resolution) are polish, **not blocking**.
- [x] 2.10 `reset_content.py`: add `domains` to the deletion set (leaf-to-root order). **Verified 2026-07-24** (`reset_content.py:88–95`).

## Phase 3 — Frontend

> **Reconciled 2026-07-24 (code-verified):** the **admin side is DONE** — `DomainTree` + `DomainTreeRow`
> + drag-drop (`use-domain-dnd`, `use-domain-tree-state`), `DomainBreadcrumb` + `useDomainTrail`,
> `DomainPicker`, and `admin-service.ts` (53 domain refs). The **learner side is OPEN** — `content-service.ts`
> and `app/(dashboard)/learn` have **zero** domain refs and there are **no `/domains/` routes** (3.4).
> **3.4 only matters with multiple domains** — not a blocker while Python sits under one `Core` domain.

- [x] 3.1 `admin-service.ts`: Domain type + CRUD + domain-scoped create/reorder — **DONE (verified, 53 domain refs).** Learner `content-service.ts` domain support — ❌ not done (→ 3.4).
- [x] 3.2 Admin technology page → **Domains as an expandable tree** — **DONE** (`DomainTree` + `DomainTreeRow` + `use-domain-dnd` drag-drop + `use-domain-tree-state`).
- [x] 3.3 Admin `FrameworkHeader` Domain breadcrumb — **DONE** (`DomainBreadcrumb` + `useDomainTrail`).
- [ ] 3.4 **Learner:** `/learn/technologies/[techSlug]` → Domains; `/domains/[domainSlug]` → paths — ❌ **NOT DONE** (zero domain refs in `app/(dashboard)/learn` + `content-service.ts`; no `/domains/` routes). **Deferrable while single-domain** (Python under one `Core`); needed once content spans multiple domains.
- [x] 3.5 Contribute page: Technology → **Domain** → Framework cascade — **DONE** (`DomainPicker`).
- [~] 3.6 Trash page: domain kind — **likely done** (admin trash page + `reset_content` handle domains); not separately re-verified this pass.
- [ ] 3.7 `next build` + `tsc` clean + 375px/desktop nav check — **not re-verified this pass.**

## Phase 4 — AI curriculum generation

> **⚠️ RESHAPED — this section's original design is OBSOLETE (reconciled 2026-07-24).** The auto
> `generate_domains` approach below was **replaced** by a **propose-not-write curriculum planner** (aligns
> with "Claude builds, human designs"): `prompts/curriculum_planner.py` + `prompts/vocabulary.py` (six
> Python domains + Technology Independence Rule) → service + `admin.py` API + `curriculum_validators.py` →
> frontend `CurriculumPlannerModal.tsx`. The caller-switch (4.3) is done (`content_generation.py:406,463`).
> **The 4.1–4.4 checkboxes below describe an approach that no longer exists — rewrite, don't flip.** The
> real open item is curriculum-generation **stability across technologies** (Python done, FastAPI next —
> the flagship milestone), which is also the last Mentor OS freeze condition.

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
