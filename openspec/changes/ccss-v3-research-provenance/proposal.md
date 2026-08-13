## Why

Research-Augmented Generation works, and the admin console now exposes it end to end. But the
2026-08-13 pipeline audit found the deployment path is **not research-safe**, so the feature is
locally correct and not yet production-ready.

**The concrete failure.** `Research → Generate → Publish → Push → Git → Deploy → Pull` turns
`🧠 RESEARCH GROUNDED` into `STANDARD GENERATION`, because `LessonCitation` is not serialized:

- `content_serialization.serialize_db_lesson` emits `slug/title/topic/level/objective/exclusions/
  order_index`, sections (`content/score/rounds`) and exercises (`slot_key/exercise_type/
  order_index/question/options/answer/solution`).
- **Citations appear nowhere** in `content_sync.py`, `content_serialization.py`, `content_hash.py`
  or `import_content_pool.py`.
- So a lesson rebuilt from the pool has zero citations, and `GET /admin/content/{id}/provenance`
  derives `mode` from citations — it will report `standard` for a lesson that was in fact
  research-grounded. The pack, its pinned version, its licence and its trust tier are lost with it.

That is worse than not having the badge: it asserts something false about production content.

**Three further findings from the same audit, in the owner's priority order.**

2. **The draft/publish rule is implicit.** 15 lessons are research-grounded and their output sits
   in **16 open `LessonRevision` drafts**, while the serializer reads *live* `LessonSection` rows.
   Sync therefore reports `147 in_sync, 0 db_ahead` — correct, and it means **none of the research
   work is deployable until those drafts are published**. The safety model is right; it is
   invisible. An admin can push a scope believing research is included when it is not.
3. **The obsolete Markdown pool is still wired up.** `pool_service` (ADR 0005) is create-only, and
   its importer builds exercises with **`slot_key = NULL`** — which the exercise-identity contract
   treats as admin-authored and **permanently exempt from regeneration** — and drops section
   scores. Zero `.md` lesson files exist on disk, yet `/admin` still exposes Export/Import buttons
   for it and `SEED_POOL_DIR` still calls it at startup. Latent, not active: `SEED_POOL_DIR` is
   empty in the running container and would import 0 lessons from a v2 JSON pool anyway.
4. **Production-authored content is trapped.** Push is hard-blocked in production
   (`CONTENT_AUTHORING_ENV=false` ⇒ `can_push: false`), so content created or edited in the prod
   admin console has **no path back into git** — and a later Pull can silently overwrite it. There
   is today no answer to "what is the source of truth for a lesson edited in production".

## What Changes

**CCSS schema v2 → v3, adding a per-lesson research provenance snapshot**, plus the workflow and
debt items that make the round trip trustworthy.

1. **Provenance travels with the lesson.** Each lesson gains a `research` block carrying enough to
   reconstruct the badge and the Sources list without the origin database: mode, the pack's
   identity (name, kind, pinned version, licence, trust tier, source URL) and its citations
   (`source_name`, `snippet`, `score`, `composite_rank`, `method`, `order_index`). The pack's
   *chunk corpus* is deliberately **not** exported — a lesson needs its evidence references, not a
   vector store.
2. **Provenance is verified but NOT part of the content hash.** `canonical_lesson_hash` keeps
   covering exactly the faithful content fields. A separate provenance comparison runs in
   `verify_scope` and reports its own result. (Rationale in design D2 — folding provenance into the
   content hash would mark all 152 existing lessons `diverged` on first contact and would conflate
   "the prose changed" with "research re-ran".)
3. **"No provenance recorded" is distinguishable from "generated without research."** A v2 file has
   no `research` block; that means *unknown*, not *standard*. Reporting it as standard would be the
   same false assertion this change exists to remove.
4. **The publish→push rule becomes explicit in the UI.** A lesson with an open AI draft is marked
   as such wherever a push is chosen, so nobody pushes expecting research to be included.
5. **The Markdown pool path is quarantined** after proving nothing depends on it — admin buttons and
   the `SEED_POOL_DIR` wiring — rather than redesigned.
6. **Production-authored content gets one stated rule**, with the drift made visible instead of
   silent. Design D6 recommends an explicit promote path over disabling prod editing, and says why.

**Acceptance is the owner's round-trip test**, not a passing unit suite: a research-grounded lesson
exported, imported into a **fresh database**, still reports `mode = research`, still has its
citations, and still shows the badge.

**Explicitly out of scope:** the research workflow, providers, licence policy, retrieval, ranking,
prompt assembly, the MCQ anchoring gate, the resolver and the admin research toggle. This change
moves existing data through an existing pipeline; it does not change how that data is produced. The
5 diverged `javascript/javascript-fundamentals` lessons are also out of scope — cleanup after the
format is settled, per the owner's ordering.

## Capabilities

### New Capabilities
- `content-provenance-sync`: how research provenance is serialized into the canonical pool,
  hashed (and deliberately not hashed), verified, imported into a fresh database, and reported
  when absent — plus the publish→push workflow rule and the production-authoring policy that make
  the round trip trustworthy.

### Modified Capabilities
None as a delta spec, and this needs saying because it looks like an omission. CCSS is specified by
**ADR 0015 and ADR 0016**, not by a capability spec under `openspec/specs/` — there is no
`content-sync` or `content-pool` spec to write a delta against (`openspec/specs/content-pool/`
covers the ADR-0005 Markdown pool, which this change *quarantines* rather than modifies). The
schema, hashing and verification requirements therefore live in `content-provenance-sync` as ADDED
requirements, and task 8.4 records that the two ADRs must be amended so they do not keep describing
v2 as current.

## Impact

**Backend**
- `services/content_serialization.py` — emit the `research` block; must stay the single source of
  truth for "what a lesson is".
- `services/content_hash.py` — unchanged for content; gains a separate provenance hash.
- `services/content_sync.py` — `_pool_hashes` / `_db_hashes` / `verify_scope` / `_merge_into_pool`
  carry and compare provenance; `manifest.schema_version` becomes 3 with v2 read support.
- `scripts/import_content_pool.py` — import citations by business key, idempotently, with
  `chunk_id` / `data_source_id` left NULL (the denormalized `source_name` + `snippet` exist on
  `LessonCitation` precisely so a citation outlives its chunk).
- `api/v1/admin.py` — provenance reporting distinguishes *unknown* from *standard*; sync surfaces
  expose "has an unpublished AI draft".
- Possible new column: an explicit per-lesson research mode, so absence of citations is not
  overloaded (design D3 decides).

**Frontend**
- The sync surface marks lessons with open AI drafts before a push.
- The Grounding panel and badge must render correctly from imported provenance, including the
  *unknown* state — the panel currently has two branches (research / standard) and needs a third.

**Data / migration**
- No destructive change. v2 pool files remain readable. The first push per scope rewrites its JSON
  with a `research` block; content hashes do not move, so no lesson should flip to `diverged` from
  this change alone — an assertion, not a hope (task 6.1).

**Not affected**
- Learner surfaces, generation behaviour, provider spend (no research runs), the `platform_settings`
  resolver, and the exercise-identity contract (`slot_key` handling is unchanged; imported
  citations do not touch exercises).
