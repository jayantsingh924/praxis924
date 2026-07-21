# 0011. The catalog is Technology → Domain → Framework; `Framework.technology_id` is gone for good

**Status:** Accepted
**Date:** 2026-07-21
**Origin:** `content-domain-hierarchy` change (V2 Content Architecture). Supersedes the V1
Technology → Framework catalog shape for all catalog-structure questions.
**Canonical reference:** [`docs/architecture/content-v2.md`](../architecture/content-v2.md)

## Context

V1 modelled the catalog as **Technology → Framework ("Learning Path") → Lesson**. For an
ecosystem technology this conflated two different things into one entity:

- **Specialization** — Python is not one subject. It is Core Language, Web, Data Science, AI,
  Automation, Deployment. Distinct *knowledge domains*.
- **Progression** — within Web there is an ordered course: Flask → Django → FastAPI.

A "Learning Path" (Framework) was forced to carry both. The symptom showed in production: the
Python technology had **6 flat learning paths, 5 empty**, because the syllabus generator had no
level on which to express "these paths belong to Web, those to Data Science." It invented
parallel paths with nowhere to group them. This was a *structural* limit — no prompt could fix
it, because the model had no place to put a domain.

## Decision

**1. Insert `Domain` between Technology and Framework.** A Domain is a specialization inside one
technology. Frameworks re-parent from Technology onto Domain (`Framework.domain_id`). Lessons,
sections, exercises are untouched — they key off `framework_id`.

**2. `Domain` is a self-referencing tree** (`parent_domain_id`, nullable). Domains nest to any
depth. *Why now, when generation uses one level:* the alternative is a V3 migration the day a
technology needs sub-domains. The column is nearly free; the migration is not. (D10)

**3. A domain is a branch XOR a leaf** — sub-domains or learning paths, never both (D9).
Enforced in the service layer. Without it, every domain page is an ambiguous mix of "folders"
and "courses" and the admin faces a fresh "sub-domain or path?" choice at every node.

**4. `technology_id` is denormalized on every Domain node, but REMOVED from Framework.** These
look contradictory; the distinction is the whole point:
- A domain's technology is **immutable** — a domain never moves to another technology (you
  delete and recreate). Denormalizing an immutable value that a hot query needs is safe.
- A framework's parent **can change** — an admin moves a learning path between domains. A
  denormalized `technology_id` on Framework would drift out of sync with the new domain's
  technology. So Framework derives its technology: `framework.domain.technology`. (D1)

The rule is not "never denormalize" — it is **"never denormalize something that can drift."**

**5. The re-parent shipped expand → switch → contract** across two Alembic migrations
(`d1a2b3c4e5f6` expand, `e2b3c4d5f6a7` contract), never one. A single rename-migration breaks
every caller the instant it lands; splitting kept every commit runnable. The expand phase added
`domain_id` and relaxed `technology_id` to nullable+deprecated; all code moved to the domain
hop; the contract phase dropped `technology_id`. Both migrations are guarded (idempotent vs
`create_all`) with data-preserving downgrades, verified up→down→up on Postgres.

**6. "Core" is a migration artifact, not a product concept.** The backfill puts every existing
framework in a `Core` domain per technology so the NOT-NULL landed without data loss. It is an
ordinary deletable domain, expected to disappear once an admin regenerates real domains and
moves frameworks out. Nothing treats it as permanent or auto-recreates it (except the
transitional technology-scoped create shim, which lands new frameworks in Core until organized).

**7. Business identity is the slug path** `technology_slug → domain_slug → framework_slug`;
UUIDs are persistence + private-admin-console addressing only. Slug uniqueness is sibling-scoped.

## Why we will NOT bring `Framework.technology_id` back

This is the question this ADR exists to close permanently. "Just re-add `technology_id` to
Framework — it's convenient" recreates the exact two-sources-of-truth trap this cycle paid for
twice already (the `hash_version` DB-default divergence; `slot_key`/`order_index`). A framework
can be **moved** between domains; a denormalized technology column would then lie. The technology
of a framework is *derived data*, and derived data must be derived, not stored. If a query needs
"all frameworks of a technology," it joins through Domain (`Framework.domain_id →
Domain.technology_id`) — `content_repository.list_frameworks` already does. A CI guard
(`test_no_framework_technology_id_references.py`) fails the build if the column is reintroduced.

`Domain.technology_id` is **not** a counter-example — a domain's technology is immutable (§4).

## Consequences

- **Positive:** ecosystem technologies (Python, .NET, AI, React, Kubernetes…) organize naturally;
  the empty-parallel-paths symptom is structurally impossible; the schema supports arbitrary
  depth with no future migration; learner data (attempts, progress) is completely unaffected
  (it keys off `framework_id`/`exercise_id`, untouched by re-parenting).
- **Cost:** the self-referencing tree roughly doubles the Domain-layer engineering vs a flat
  level — recursive cascade/restore/purge, tree-correct queries, and (in Phase 3) an expandable
  admin tree instead of flat cards. Judged worth it for the no-V3-migration payoff.
- **Deferred, not precluded:** an AI domain planner (two-tier generation), deeper generated
  trees, and a first-class `Roadmap` entity (a curated *ordering over* the catalog — a different
  axis, D12) are all additive on this frozen schema. `Roadmap` belongs to the learner-journey /
  Mentor OS epic, not the catalog.

Full design, decisions D1–D12, and rules R1–R6:
`openspec/changes/content-domain-hierarchy/` (proposal, design, tasks, delta spec).
