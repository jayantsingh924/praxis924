# 0014. Local generates and reviews; production receives only frozen layers, via one-time migration

**Status:** Accepted
**Date:** 2026-07-23
**Origin:** Sections milestone — deciding whether to generate sections directly against the
production database to "avoid paying for the LLM work twice"

## Context

Mid-way through generating the Sections layer, the question arose: point the local backend at
the **production** database and generate sections directly there, so the work never has to be
migrated. The stated goal was to avoid paying for the same LLM output twice.

Two facts made this the wrong trade:

1. **Generating against production saves no LLM cost.** A section costs the same tokens whether
   it is written to the local or the production database. Pointing local at production saves only
   a *data copy* — which is free — while importing real danger: a local dev bug writing straight
   into the crown-jewels database (which has **no backups**, see CLAUDE.md), DBOS's system
   database mismatching across environments, a mid-batch failure leaving production half-generated,
   and the whole change bypassing the git → CI → CD discipline.

2. **Most of the "curriculum" is free to reproduce.** The 62 lesson drafts regenerate
   deterministically from the frozen plan in `content_pool/` ([ADR 0015](0015-content-pool-is-the-canonical-faithful-curriculum-store.md)) via
   `apply-lesson-plan` at zero LLM cost (ADR 0012: the file is the record, the DB is a
   projection). Learning Paths, domains and frameworks are structural. The only LLM-expensive
   bytes are the generated **sections** and **exercises**.

## Decision

**Local is the generation and review environment. Production receives only finished, reviewed,
frozen layers — through a single controlled migration per layer. The local backend is never
pointed at the production database.**

The lifecycle for every content layer (Lessons, Sections, Exercises) is:

    generate (local) → review (local) → freeze (local) → one-time migration → production

Corollaries:

- **Never dev against prod.** No local process — generation, backfill, experiment — connects to
  the production database. This is not a performance choice; it is a blast-radius choice.
- **Migrate once per layer, backed up.** A migration to production is a deliberate, reviewed
  operation preceded by a `pg_dump` of production (there is no other backup). It is not a
  standing connection.
- **A layer is migrated only after it is frozen.** Shipping an unreviewed layer to production
  forfeits the review gate that every other decision in this project depends on.

## The real asset is the machinery, not the rows

The generated text is the *cheapest* thing here. The durable asset — the moat — is the system
that produces correct, reviewable, extensible content on demand: the frozen artifacts, the ADRs
(0010–0013), the deterministic validators, the coverage and exclusion checkers, and the
propose → validate → review → apply → freeze workflow. If the database were lost, that machinery
reconstructs the curriculum. If the machinery were lost, the rows are just text no one can trust
or extend. Optimise to protect and grow the machinery; treat any single database as replaceable.

## Consequences

- The Sections milestone completes **locally** (incrementally: 1 → 5 → 10 → rest, reviewing at
  each step), then freezes, before any production migration is considered.
- A production migration is its own future task with its own plan: back up prod, delete the old
  Python subtree, import the frozen curriculum, verify against the artifact — one operation, not
  a development workflow.
- This does not preclude a read-only production copy for debugging a prod issue; it precludes
  *writing* to production from a dev process, and *depending* on production as the working store.
