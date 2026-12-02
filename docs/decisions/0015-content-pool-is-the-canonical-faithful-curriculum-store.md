# 0015. content_pool is the canonical, faithful curriculum store; the Markdown pool is a lossy export

**Status:** Accepted
**Date:** 2026-07-23
**Origin:** Activating `content_pool` for its original purpose once the generation pipeline matured
**Supersedes the role, not the mechanics, of:** [ADR 0005](0005-content-pool-portable-export.md)

## Context

`content_pool/` was created early ([ADR 0005](0005-content-pool-portable-export.md)) as a
portable, git-friendly export of the curriculum — a folder of DevPedia-compatible Markdown
(reading) + quiz YAML (practice), produced by `pool_service`. During the build it was never
populated: the pipeline generated straight into the database because building the pipeline was the
priority. The folder held only a README.

With Python Fundamentals now generated, reviewed, and frozen across all four layers, the intended
architecture — **LLM → review → freeze → content_pool → import → database** — is finally worth
completing so the pool is the canonical, versioned, portable source and the database is a
projection of it (consistent with [ADR 0012](0012-approved-curriculum-is-source-of-truth-regeneration-is-exploratory.md)
and [ADR 0014](0014-local-generates-production-receives-frozen-layers.md)).

But the existing pool format **cannot be the canonical store**: `pool_service`'s Markdown/YAML is
**lossy**. Its quiz YAML captures only `type / question / options / answer` and it exports
`published` lessons only. It drops exactly the fields this project spent effort to preserve:

| Dropped by the Markdown/YAML pool | Consequence |
| --- | --- |
| exercise `slot_key` | re-breaks attempt-history preservation ([ADR 0010](0010-exercise-identity-slot-key-vs-uuid.md)) |
| exercise `solution` | learners lose every explanation |
| lesson `exclusions` | loses reserved-topic boundaries ([ADR 0013](0013-coverage-principle-four-section-rubric-is-a-pinned-contract.md)) |
| section `score` | loses the quality signal |
| lesson/exercise `objective` | loses coverage metadata |

Making a lossy format the source of truth would silently discard curriculum meaning on the first
round-trip.

## Decision

**1. `content_pool/` holds the canonical curriculum as FAITHFUL, lossless JSON — one directory
per `technology-slug/domain-slug`.** Files: `manifest.json`, `learning-paths.json`, `lessons.json`,
`sections.json`, `exercises.json`. Business identity is the **slug** at every level (never the
UUID), so a pool imports cleanly into any database. Written by
`app.scripts.export_content_pool`.

**2. The database is a projection of the pool.** The pool is the source of truth; the DB is
rebuilt from it. This is [ADR 0012/0014](0014-local-generates-production-receives-frozen-layers.md)
made physical — the artifact, not the database, is the record.

**3. `pool_service`'s Markdown/DevPedia export is a SEPARATE, explicitly-lossy, on-demand
"share externally" feature — never the canonical round-trip.** It remains valuable for DevPedia
interop and human reading, but it is a derivative, not the source. Nothing imports *canonical*
data back from it.

**4. No duplication.** The interim per-layer artifacts under `docs/curriculum/` are removed; the
pool is the single home for curriculum content. `docs/curriculum/` (if used) holds only design
notes, never a second copy of the content. Two copies of the same content in different files is
the drift hazard this decision exists to avoid.

## Consequences

- The one-time capture direction is DB → pool (the content was generated in the DB). Henceforth
  the pool is authoritative and the DB is imported from it; a re-generation updates the DB and is
  re-captured into the pool.
- A faithful `content_pool → DB` importer is required and is the mechanism the production
  migration will use (preserving slot_key/exclusions/solution). It is the natural next step
  ([project-plan](../project-plan.md) Gate 2) and must be validated by a from-scratch rebuild
  before it is trusted against production.
- Every future technology (C, FastAPI, React, …) exports to `content_pool/<tech>/<domain>/` in
  the same shape, so the pipeline and the migration mechanism are reused unchanged.
- `content_pool/README.md` documents the canonical JSON shape and points at
  `pool_service` for the lossy Markdown export.
