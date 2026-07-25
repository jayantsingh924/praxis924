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

> ⚠️ **SUPERSEDED IN PART by [Amendment 1](#amendment-1--canonical-vs-framework-skills-two-level-model) (2026-07-25).**
> The **framework-scoping** of `skill_nodes` (item 1) and its `(framework_id, slug)` identity (item 5)
> are replaced by a **two-level canonical/framework model**: a skill is a *transferable competency*, not a
> framework. Read Amendment 1 for the current schema. Everything else in this ADR still stands.

New tables (all **additive** — created by `create_all` on startup, no migration for the tables themselves;
see Consequences for the one ALTER):

1. **`skill_nodes`** — framework-scoped concept-skills (the graph's vertices). *(Scope amended → Amendment 1: now canonical (global) or framework-specific.)*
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
   convention (ADR 0010, ADR 0011). Cross-run stability keys on `(framework_id, slug)`. *(Amended →
   Amendment 1: canonical skills key on `slug` alone (global); framework-specific skills keep
   `(framework_id, slug)`.)*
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

---

## Amendment 1 — Canonical vs Framework Skills (two-level model)

**Status:** ACCEPTED · **Skill-graph schema v1.1** (a breaking change to the scope decision above,
recorded as a versioned amendment per the subsystem-versioning rule — not a silent patch).
**Date:** 2026-07-25 · **Authorized by:** product owner (redline on the first path's taxonomy).
**Supersedes:** the framework-scoping of `skill_nodes` (Decision items 1 & 5).

### Why
The original schema scoped every skill to a `Framework` (`framework_id NOT NULL`, identity
`(framework_id, slug)`). That is a **real limitation, not a naming detail**: the subsystem exists to
transfer competency *across* frameworks (its moat is cross-framework learning intelligence), and a
framework-scoped node structurally **cannot** be shared. Model the first FastAPI path that way and the
day a second framework (Django, ASP.NET Core, Express, …) arrives you get a **duplicate**
`http-request-handling` node whose mastery does not transfer — the exact duplication we must avoid.

The governing **invariant** (a conceptual truth, so it belongs in the model, not an implementation choice):

> **A skill is a transferable competency, not a framework.** Frameworks provide *evidence* for the same
> underlying skill whenever appropriate. Framework-scoping was an ADR-0018 implementation choice; it is
> the wrong one for this invariant.

Doing this now is correct precisely because Mentor OS is **dormant**: zero skill rows in prod, no learner
state — migration cost is ~0. It is far cheaper to fix the shape at one framework than after N.

### The two levels
1. **Canonical Skill** — a **global, framework-independent** competency. `framework_id IS NULL`.
   Identity = `slug` alone (globally unique). It accumulates evidence from **any** framework's lessons
   and exercises, so **mastery transfers across frameworks by construction**.
   *e.g.* `input-modeling`, `http-api-design`, `response-modeling`, `error-handling`,
   `rest-resource-design`, `dependency-injection`.
2. **Framework Skill** — a competency that is **genuinely framework-specific** and does **not** transfer.
   `framework_id` set; identity = `(framework_id, slug)` (unchanged from the original).
   *e.g.* `fastapi-depends`, `aspnet-middleware-pipeline`, `express-middleware`, `laravel-service-container`.
   It **may** point at the canonical concept it specialises via `canonical_skill_id` — **for grouping /
   navigation only** (the user's "canonical DI, with each framework's mechanism under it" view).

### Schema changes (ALTER `skill_nodes`; the other three tables are unchanged)
- `framework_id` → **nullable**. `NULL` = canonical; set = framework-specific. `kind` is **derived** from
  this, never stored (one source of truth — no driftable duplicate column).
- Identity constraints:
  - canonical → **partial unique index** on `slug` `WHERE framework_id IS NULL` (Postgres treats `NULL`
    as distinct, so the existing composite would *not* dedupe canonical slugs — this index does).
  - framework-specific → the existing `UNIQUE (framework_id, slug)` still applies.
- Add `canonical_skill_id UUID FK → skill_nodes(id) ON DELETE SET NULL, nullable`. Constraint (app-level +
  test): a **canonical** skill has `canonical_skill_id IS NULL` (a canonical never specialises another).

### Invariants (load-bearing — the model is inconsistent if any is violated)

- **INV-SK1 — Canonical skills are extremely stable.** The canonical set changes *rarely*, by deliberate
  design. When a new framework (Django, ASP.NET Core, Express, Laravel, Spring, …) is authored, the
  default is **contribute evidence to an existing canonical skill, never mint a new one.** A new canonical
  skill is added **only** when the framework introduces a *genuinely new transferable competency* that no
  existing canonical skill expresses — a high, explicit bar. This is what stops the graph drifting to
  hundreds of near-duplicate nodes as frameworks accumulate; canonical instability would silently destroy
  cross-framework transfer (the subsystem's whole purpose). Authoring workflow MUST first ask "is this
  evidence for a canonical skill we already have?" before proposing any new node.
- **INV-SK2 — A capstone is EVIDENCE, never a skill.** A capstone/review lesson (e.g. "Complete CRUD API")
  is integrative evidence for the deepest canonical competency it consolidates (`rest-resource-design`),
  not its own node. Review/capstone lessons tag the canonical skill they consolidate. "CRUD API Design" is
  therefore *not* a node.
- **INV-SK3 — Mastery transfers ONLY through canonical skills.** A canonical node's `learner_skill_state`
  is fed by evidence from every framework; a framework node's state is fed only by its own framework and
  **never rolls up** through `canonical_skill_id` (that link is organizational, not a mastery conduit).
- **INV-SK4 — The prerequisite DAG (`skill_edges`) is canonical→canonical** — the transferable structure
  the planner walks (Spec 4/5 topological unlocking). Framework skills attach to a canonical parent via
  `canonical_skill_id`, **not** via prerequisite edges (kept out of the planner's walk for now; extensible
  when the first framework-specific skill is authored — not in the first path).

### First application (the un-dormant path, taxonomy recorded with the seed, not here)
`Building REST APIs with FastAPI` → **5 canonical skills, 0 framework-specific** (product-owner-locked):

```
input-modeling → http-api-design → response-modeling → error-handling → rest-resource-design (frontier)
```

- `input-modeling` — model & validate an incoming request payload into typed, checked data (merges the
  former `request-parsing` + `data-validation`; in the real world they co-evolve). FastAPI evidence:
  Pydantic bodies + field validation. Future evidence: ASP.NET Model Binding, Express+Zod/Joi, Laravel
  Form Requests.
- `http-api-design` — HTTP semantics: methods, status codes, idempotency, resource semantics (the
  transferable competency; individual POST/PUT/PATCH/DELETE lessons are *evidence*, not the skill).
- `response-modeling` — shape & control the response representation.
- `error-handling` — signal failure with correct semantics.
- `rest-resource-design` *(frontier)* — design coherent REST resources end to end; the CRUD-review lesson
  is its **capstone evidence** (INV-SK2), not a node.

The path's POST/PUT/PATCH/DELETE lessons + 60 exercises are FastAPI **evidence** for these canonical
skills. (Seed + per-exercise evidence mapping live in the un-dormant seed script, kept out of this
schema-only ADR — see Decision's "schema only" scoping, still in force.)

### Traceability / compliance
D4/D26 (skill graph is Truth substrate) ✓ · P3 (no rigid enums; `kind` derived, taxonomy extensible) ✓ ·
[[invariants-vs-implementation-choices]] (a conceptual invariant replaces an implementation choice) ✓ ·
[[architecture-changes-need-a-real-limitation]] (the change answers a real limitation — cross-framework
transfer — while cost is ~0) ✓ · dormant-safe (no learner-facing change ships).

### Still deferred (unchanged)
The **general automated extraction pipeline** across all content stays frozen to post-beta (uniform
extraction). This amendment authorises only the *model*; the first path's canonical skills are authored
by hand (drafted → product-owner-approved), same draft→human-owns-correctness pattern as the curriculum.
