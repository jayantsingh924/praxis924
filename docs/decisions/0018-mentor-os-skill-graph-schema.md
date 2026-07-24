# 0018. Mentor OS Skill Graph Schema (Phase 0)

**Status:** ACCEPTED · **Mentor OS Phase A — R&D stream** (product-owner authorized 2026-07-24, parallel with Lucy).
**Date:** 2026-07-24
**Builds on:** [Mentor OS Constitution v1.0](../plans/mentor-os-discovery/01-decisions-ledger.md) (D4, D9, D10, D11, D22, D26, P3),
[Spec 1 — Learner Model](../plans/mentor-os-specs/01-learner-model.md),
[ADR 0010](0010-exercise-identity-slot-key-vs-uuid.md) (exercise identity),
[ADR 0011](0011-content-v2-domain-hierarchy.md) (domain hierarchy — the `framework_id` anchor).

## Context

Mentor OS Phase A begins with the **skill graph** — the Truth-layer structure that content is measured
against (Constitution D4/D26). Spec 1 defines it; this ADR turns that spec into the concrete schema and
the migration decision. The one previously-provisional bit — the graph's scope — is **verified**:
backend Content Hierarchy V2 is frozen (`v2-content-architecture`, live in prod) and `Framework` is the
content-owning leaf (`ContentItem` → `Framework`), so `framework_id` is the correct anchor. Zero rework risk.

This ADR is **schema only.** It does NOT include `learner_skill_state`/mastery (ADR-B / Spec 2), skill
*population* (a later task), or the mastery algorithm.

## Decision

New tables (all **additive** — created by `create_all` on startup, no migration for the tables themselves;
see Consequences for the one ALTER):

1. **`skill_nodes`** — framework-scoped concept-skills (the graph's vertices).
   ```
   id            UUID PK
   framework_id  UUID FK → frameworks.id ON DELETE CASCADE, indexed   -- verified anchor (ADR 0011)
   name          String(120)
   slug          String(120)              -- business identity within the framework
   description   Text null
   order_index   Integer default 0
   source        String(20) default 'ai'  -- 'ai' | 'admin'  (admin-authored is regeneration-protected)
   created_at / updated_at
   UNIQUE (framework_id, slug)
   ```
2. **`skill_edges`** — the prerequisite **DAG**.
   ```
   id, skill_id FK→skill_nodes CASCADE, prerequisite_id FK→skill_nodes CASCADE
   UNIQUE (skill_id, prerequisite_id)      -- app-level cycle rejection: the graph must stay a DAG
   ```
3. **`content_item_skills`** — lesson → skills it teaches (many-to-many).
   ```
   content_item_id UUID FK→content_items CASCADE, skill_id UUID FK→skill_nodes CASCADE
   PRIMARY KEY (content_item_id, skill_id)
   ```
4. **`exercises.skill_id`** — the assessed unit points at the skill it measures (the load-bearing edge).
   ```
   exercises.skill_id  UUID FK→skill_nodes ON DELETE SET NULL, nullable, indexed
   ```

**Identity & provenance decisions (Constitution-traced):**
5. **`slug` is the business identity** of a skill node (UUID is relational only) — mirrors the catalog
   convention (ADR 0010, ADR 0011). Cross-run stability keys on `(framework_id, slug)`.
6. **`source='admin'` nodes are never overwritten by regeneration** — the same guarantee as `slot_key IS NULL`
   admin-authored exercises (ADR 0010). Regeneration may add/update `source='ai'` nodes only.
7. **`exercises.skill_id` is `SET NULL`, not CASCADE** — a skill node can be re-derived without destroying
   the exercise or its attempt history (same reasoning as `exercise_attempts.exercise_id`, ADR 0010).
   **Any query over `exercises` for skill purposes must tolerate `skill_id IS NULL`** (Constitution D22
   spirit — never guess a skill onto an untagged exercise).
8. **`skill_edges` must stay a DAG** — cycle-creating inserts are rejected in the repository layer + a
   contract test (the planner does topological prerequisite unlocking, Spec 4/5).

**Explicitly NOT in this schema (a deliberate Constitution-alignment call):**
9. **`skill_nodes` do NOT carry assertion-versioning (`engine_version`/`rule_version`).** D10/D11 govern
   **learner assertions** (a rebuildable, versioned projection of the attempt stream) — that lives on
   `learner_skill_state` (ADR-B). Skill nodes are **content-catalog data**, versioned like content
   (slug identity + `source` provenance + regeneration protection), not like learner state. Do not
   over-apply D11 here.

**Population is out of scope and uses the corrected source:** when skills are populated (a later Phase-0
task), they come from a real extraction over the lesson's `title`/`topic`/`objective`, or the syllabus-level
graph generation (design §4.1) — **NOT** `LessonMetadata.skills`, which is a fixed pedagogical-category
classifier (`["conceptual","procedural","coding","mathematical","analytical"]`, `llm_service.py:1152`),
not concept-skills. (Corrects design doc §1.1/§4.2; see memory `lessonmetadata-skills-are-pedagogical`.)

## Consequences

- **`exercises.skill_id` is an ALTER on an existing table → needs an Alembic migration** (per the CLAUDE.md
  hybrid rule). It is a nullable FK, so no `server_default` is required; the model + migration stay in sync.
  The four new *tables* are created by `create_all` (define models, import in `main.py`) — but see the
  guard below.
- **⚠️ create_all/migration race (CLAUDE.md):** CD starts the backend (create_all wins) before migrations.
  The migration must therefore be an **ALTER only** (`exercises.skill_id`); it must **not** `op.create_table`
  the new tables (create_all already made them) — or guard with `if inspect(bind).has_table(...)`.
- **Empty tables land in prod on next deploy.** Acceptable: this is an authorized R&D stream, the tables are
  empty, and there is **no learner-facing surface** until Phase 2 (Spec 5/9). No behavioral change ships.
- Compliance: D4/D26 (skill graph is Truth substrate, not learner state) ✓ · P3 (no rigid enums — kinds and
  the diagnosis taxonomy stay extensible) ✓ · ADR 0010 identity model reused ✓.

## Out of scope (later ADRs)

- **`learner_skill_state` + assertion versioning + stored predictions** → ADR-B (Spec 1/2/5, D10/D11/D17/D35).
- Skill **population/tagging** pipeline (extraction + admin review) → a Phase-0 implementation task.
- The **mastery algorithm** (BKT × decay) → Spec 2.
