# Migration plan — align the content hierarchy with the canonical architecture

**Why:** the live DB places framework-level domains **flat** directly under their technology
(`Python ▸ fastapi`, `.NET ▸ aspnet-core`), missing the *area* domain (Web Development) that
the canonical model requires. This is an **implementation gap**, not a model change — the
target is [`docs/architecture/canonical-product-decisions.md`](../architecture/canonical-product-decisions.md) §2.

**Nature of the change:** re-parenting `Domain` rows (and inserting area branch domains). **No
`ContentItem`/`LessonSection`/`Exercise` rows are touched, no regeneration.** Learner progress
(`LessonProgress`, `ExerciseAttempt`) keys off lesson/exercise identity, not domain, so it is
untouched. Business identity is the slug *path*, so URLs that embed a domain slug path change —
verify learner-facing routes and any stored deep links.

## Scope (each item is independent; do in any order)

| # | Current (flat) | Target (canonical) | Risk |
|---|----------------|--------------------|------|
| 1 | Python ▸ `fastapi` (leaf, 5 paths) | Python ▸ **Web Development** (branch) ▸ `fastapi`→**FastAPI** (leaf, 5 paths) | Frozen content — verify routes |
| 2 | .NET ▸ `aspnet-core` (leaf, 1 path) | .NET ▸ **Web Development** (branch) ▸ **ASP.NET Core** (leaf) | Preview track |
| 3 | JavaScript ▸ `javascript-fundamentals` (leaf, 2 paths) | **Acceptable as-is** (Fundamentals is an area, not a library). Optional: rename slug → `fundamentals` | Low |
| — | JavaScript ▸ Frontend Development ▸ React | **Done (2026-07-24)** | — |

## Procedure per item (branch-insert + re-parent)

Mirrors the proven React re-parent (`reparent_react.py`): idempotent, dry-run → assert →
`--commit`. For item 1 (FastAPI):

1. Create the **Web Development** branch domain under Python (`parent_domain_id=NULL`,
   `technology_id=<python>`, `kind="specialization"`), if absent.
2. Re-parent the existing `fastapi` leaf domain: set `parent_domain_id = <web-dev>.id`, rename
   `name="FastAPI"` (keep or update slug — a slug change alters the path identity, decide
   explicitly). Its `technology_id` already equals Python's, so the D9 denormalization invariant
   holds.
3. The 5 path-`Framework` rows move with the domain automatically (they reference `domain_id`,
   which is unchanged — only the domain's *parent* changed). Nothing to update on them.
4. Assert: the leaf still holds its 5 paths; the branch holds no paths directly (D9).

The empty `web-development` domains already present under some technologies (leftover, 0
frameworks) can be reused as the branch or deleted first — check before creating a duplicate.

## Guardrails

- **Do not** run on the flat domains until the owner approves items 1–2 (they touch frozen /
  learner-facing FastAPI and the ASP.NET preview).
- Re-parenting only. If a step wants to change a **slug**, call it out separately — slug is the
  business identity and changing it is a URL/deep-link migration of its own.
- One-off scripts live in scratchpad; keep the committed record here + in the ADR/CLAUDE notes.

## Status

- [x] React → JavaScript ▸ Frontend Development ▸ React (2026-07-24, **dev only** — probed prod
      2026-07-26: still flat there; prod runs `app.scripts.reparent_canonical_hierarchy`, which
      covers React + FastAPI in one idempotent pass)
- [x] Item 1 — FastAPI → Python ▸ Web Development ▸ FastAPI (**dev DB 2026-07-26**, owner-directed
      after the flat rendering was reported. Single re-parent + **undelete** of the leftover
      `web-development` branch (it was soft-deleted 2026-07-22 — a reused branch must have
      `deleted_at IS NULL` or the whole subtree vanishes from the projection; add that to the
      preconditions when running this on prod). Slug unchanged; 8 paths verified on the leaf,
      0 on the branch (D9).)
- [x] Item 2 — ASP.NET Core → .NET ▸ Web Development ▸ ASP.NET Core (owner-approved 2026-07-26)
- [x] **PRODUCTION migration — 2026-07-26.** All three re-parents (FastAPI, React, ASP.NET Core)
      applied on prod in one pass via `app.scripts.reparent_canonical_hierarchy` after a
      restore-verified backup (`~/backups/practiceai-20260725T203843Z.dump`). Learner-data
      invariance proven: before/after snapshot diff EMPTY across users/progress/attempts/
      bookmarks/notes/notifications/chat. Prod needed CREATE-branch on all three (no leftover
      rows there — the soft-deleted-branch case was dev-only). Verified by the prod acceptance
      walkthrough (`frontend/e2e/prod-acceptance.spec.ts`, 12/12 desktop+mobile).
      Dev re-run for Item 2 parity same day.
- [ ] Item 3 — optional `javascript-fundamentals` slug tidy (low priority)
