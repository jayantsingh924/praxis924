# Architecture Decision Records (ADRs)

An ADR captures a significant technical decision, the alternatives considered, and why we picked
what we picked — so six months later nobody has to reverse-engineer the reasoning from a diff.

## When to write one

Write an ADR when a decision is: hard to reverse, affects multiple parts of the system, or picks
one option over a plausible alternative for non-obvious reasons (cost, prior incident, team
constraint). Don't write one for routine implementation choices that follow naturally from
existing conventions — those belong in code comments or PR descriptions, not here.

## Format

One file per decision: `NNNN-short-kebab-title.md`, numbered sequentially, never renumbered or
deleted. Each file:

```markdown
# NNNN. Title

**Status:** Accepted | Superseded by [NNNN](NNNN-....md) | Deprecated
**Date:** YYYY-MM-DD

## Context
What problem/forces led to needing a decision. What was true at the time.

## Decision
What we chose, stated plainly.

## Alternatives considered
What else was on the table and why it lost.

## Consequences
What this makes easier, what it makes harder, what it forecloses.
```

## Rule: ADRs are frozen

Once accepted, don't edit an ADR to change its decision — reality moves on, the record shouldn't.
If a decision is reversed or replaced, write a **new** ADR and mark the old one's status as
"Superseded by [new ADR]". This is what makes the log trustworthy: every file reflects what was
actually decided and known at that date, not a retroactively updated belief.

## Index

| # | Title | Status |
| --- | --- | --- |
| [0001](0001-postgres-pgvector-for-rag.md) | Use Postgres + pgvector for RAG storage, not a separate vector DB | Accepted |
| [0002](0002-hybrid-schema-migrations.md) | Hybrid schema evolution: `create_all` for new tables, Alembic for alterations | Accepted |
| [0003](0003-llm-provider-priority-and-failover.md) | LLM provider priority (Groq → NVIDIA → Gemini → HF) with runtime failover in `LLMService` | Accepted |
| [0004](0004-dbos-durable-generation-workflow.md) | DBOS for durable per-lesson generation workflows | Accepted (corrected 2026-07-11 — see note) |
| [0005](0005-content-pool-portable-export.md) | Content pool as a portable Markdown+YAML export/import, decoupled from the live DB | Accepted |
| [0006](0006-tutor-bypasses-llmservice.md) | Lesson tutor uses its own LangChain provider (no runtime failover), separate from `LLMService` | **Superseded by [0009](0009-langgraph-over-a-runnable-never-native-providers.md)** |
| [0007](0007-redis-llm-response-cache.md) | Redis-backed LLM response cache — corrects 0004's wrong "DBOS uses Postgres + Redis" claim (DBOS is Postgres-only) | Accepted |
| [0008](0008-terraform-unapplied-skeleton-for-account-migration.md) | Terraform is an unapplied skeleton for standing up fresh AWS accounts; it never imports or manages the live box — corrects the repo-wide "there is no IaC" and "the DB lives on a separate data EBS volume" claims | Accepted |
| [0009](0009-langgraph-over-a-runnable-never-native-providers.md) | LangChain/LangGraph reach the LLM only via a Runnable over `LLMService`; native provider classes are banned and CI enforces it — replaces 0006's non-failover carve-out, and explains why Lucy's tools are marker+JSON rather than native tool-calls | Accepted |
| [0010](0010-exercise-identity-slot-key-vs-uuid.md) | An exercise has two identities: `Exercise.id` is the row, `slot_key` is the exercise — regeneration upserts by `(lesson_id, slot_key)` so learner attempt history survives it, and plan shape (`target_count`, capability order) becomes a pinned contract | Accepted |
| [0011](0011-content-v2-domain-hierarchy.md) | The catalog is Technology → **Domain** → Framework; Domain is a self-nesting tree; `Framework.technology_id` is dropped (technology derived via `framework.domain.technology`) and a CI guard keeps it out — closes "why not bring `technology_id` back?" permanently | Accepted |
| [0012](0012-approved-curriculum-is-source-of-truth-regeneration-is-exploratory.md) | An approved lesson plan is the source of truth; re-running the planner is a fresh sample, not an edit. Review regenerated proposals on `topic`/`objective`, never on titles — a title-only diff hid the silent loss of `*args`, `nonlocal`, `lambda` and DRY from an approved plan. Small additions are spliced, not regenerated | Accepted |
| [0013](0013-coverage-principle-four-section-rubric-is-a-pinned-contract.md) | **Coverage Principle** — every lesson objective must be demonstrably covered by the four fixed sections, and every section must contribute to it. `SectionType`'s four values are a pinned contract (the content-pool Markdown format encodes them); sections are instructional roles, not topic buckets. A lesson the rubric cannot carry is recorded as strain evidence, not a reason to widen the rubric | Accepted |
| [0014](0014-local-generates-production-receives-frozen-layers.md) | Local is the generation/review environment; production receives only frozen, reviewed layers via a single backed-up migration per layer. Never point local dev at the production DB — generating against prod saves no LLM cost (same tokens either way) and risks the no-backup crown-jewels DB. The durable asset is the machinery (frozen JSON, ADRs, validators, workflow), not the rows | Accepted |
| [0015](0015-content-pool-is-the-canonical-faithful-curriculum-store.md) | `content_pool/` holds the canonical curriculum as faithful, lossless, slug-keyed JSON (`export_content_pool`); the DB is a projection imported from it. `pool_service`'s Markdown/DevPedia export is a SEPARATE lossy "share externally" feature, never the canonical round-trip — it drops slot_key (0010), solution, exclusions (0013) and scores. No second copy of the content anywhere (drift hazard) | Accepted |

> ⚠️ **This index is stale: ADRs 0016–0032 exist on disk but were never added to the table
> above.** Read the directory listing, not this index, for a complete picture. (Noted
> 2026-08-24 while adding 0033; a backfill is doc-hygiene work, deliberately not bundled into
> an unrelated change.)

| [0033](0033-mentor-os-is-the-common-intelligence-layer.md) | **Mentor OS is the common intelligence/decision layer** — new intelligence features must make Mentor OS more capable rather than spawn an independent mini-brain; specialised components (e.g. JD extraction) are capabilities it *uses*, not rival decision systems. Phase 2 (extractable service/API/SDK) is direction only — **do not build the external abstraction now**. Explicitly NOT a rewrite mandate: shipped Goal Engine / Journey Authority / Diagnostic / Content Coverage contracts stand | Accepted (direction) |
