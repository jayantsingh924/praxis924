## Context

CCSS (ADR 0015/0016) is the live content pipeline: `content_pool/<tech>/<domain>/{manifest,
learning-paths,lessons,sections,exercises}.json`, `schema_version: 2`, 31 git-tracked files across
6 scopes and 152 lessons. It upserts by business key (`slug`, and `slot_key` for exercises), so an
import is idempotent and learner attempt history survives. Hashes are derived on demand, never
stored. Push is gated on `CONTENT_AUTHORING_ENV`; production can only pull. Deployment
(`deploy.yml`) moves **no content at all** — every content movement is a deliberate admin action.

That machinery is sound. What it does not carry is research provenance, and the audit measured the
consequence: a rebuilt lesson reports `mode = standard` for content that was research-grounded.

Two constraints shape everything below.

- **`canonical_lesson_hash` is load-bearing for the whole diff engine.** It covers exactly
  `_LESSON_FIELDS` + `_SECTION_FIELDS` + `_EXERCISE_FIELDS`, and its equality drives `in_sync /
  pool_ahead / db_ahead / diverged`, the drift badge, the preview, and both directions' verification.
  Anything added to it changes the meaning of "in sync" for all 152 lessons at once.
- **Research provenance is a FACT ABOUT HISTORY, not part of the content.** Two lessons with
  byte-identical prose can legitimately differ in how they were grounded, and re-running research
  over unchanged prose changes provenance without changing the lesson. The data model already
  reflects this: `LessonCitation.source_name` and `.snippet` are denormalized precisely so a
  citation outlives the chunk it came from.

## Goals / Non-Goals

**Goals:**
- A research-grounded lesson stays research-grounded through export → fresh database → import: mode,
  citations, pack identity, version, licence and trust tier all survive.
- Provenance divergence is *detectable* and *reported* — never silently dropped.
- No existing lesson changes sync state because of this change.
- "No provenance recorded" is never reported as "generated without research".
- The publish→push rule is visible where a push is chosen.
- The obsolete Markdown pool stops being a footgun.
- One stated rule for production-authored content, with drift visible rather than silent.

**Non-Goals:**
- Exporting the research pack's chunk corpus. A lesson needs its evidence *references*; shipping a
  vector store per scope would bloat git for data that is rebuildable.
- Making provenance part of content equality (D2).
- Re-running research anywhere in this change — zero provider spend.
- Reconciling the 5 diverged `javascript/javascript-fundamentals` lessons.
- Redesigning the Markdown pool. It gets quarantined, not improved.
- Any change to generation, retrieval, ranking, the anchoring gate or the research resolver.

## Decisions

### D1 — Shape: a per-lesson `research` block, self-contained

In `lessons.json`, alongside each lesson object:

```json
"research": {
  "mode": "research",
  "pack": {
    "name": "research:Building REST APIs with FastAPI@0.115",
    "kind": "research",
    "pinned_version": "0.115",
    "license": "MIT",
    "trust_tier": 100,
    "source_url": "https://fastapi.tiangolo.com/",
    "chunk_count": 51
  },
  "citations": [
    {
      "order_index": 0,
      "source_name": "research:Building REST APIs with FastAPI@0.115",
      "snippet": "Now modify the file `main.py` to receive a body from a `PUT` request…",
      "score": 0.598,
      "composite_rank": 0.898,
      "method": "research"
    }
  ]
}
```

**Self-contained on purpose.** `chunk_id` and `data_source_id` are NOT exported: they are UUIDs of
rows that will not exist in the target database, and inventing a mapping would produce citations
pointing at unrelated chunks. On import they stay NULL — which is exactly what
`LessonCitation`'s `ON DELETE SET NULL` and its denormalized `source_name` / `snippet` were designed
for. The Sources UI already renders from the denormalized fields.

`score` stays raw cosine similarity and `composite_rank` stays the trust-weighted blend, as two
separate fields. Collapsing them on export would destroy the interpretability the Phase 1 citation
contract exists to protect.

*Alternative rejected — a separate `provenance.json` per scope:* it would double the number of files
a push must keep consistent, and nothing else in the pool is split by concern. Lessons already live
in `lessons.json`; their provenance belongs beside them.

### D2 — Provenance is verified, but NOT in the content hash

`canonical_lesson_hash` is unchanged. A second function hashes the provenance block, and
`verify_scope` compares it separately and reports its own pass/fail.

Two reasons, both concrete:

1. **Blast radius.** Adding provenance to the content hash changes every lesson's hash at once. All
   152 would read `diverged` until each scope is pushed — a fleet-wide false alarm produced by a
   change that altered no content.
2. **Meaning.** `diverged` currently means "the content differs on the two sides", and admins act on
   it by reviewing prose. Re-running research over unchanged text would start raising it, and a
   signal that fires for two unrelated reasons stops being actionable.

The cost is that a provenance mismatch does not block a content-level sync. That is handled by
reporting it explicitly (D5) rather than by overloading one hash.

*Alternative rejected — hash everything and accept a one-time mass re-push:* it needs all 6 scopes
pushed and committed in lockstep before the drift badge is trustworthy again, and it permanently
couples "content changed" to "grounding changed".

### D3 — Record the research mode EXPLICITLY; absence means unknown

`GET /admin/content/{id}/provenance` currently derives `mode` from "does this lesson have citations
with `method = research`". That inference is safe today because citations only ever come from a real
run. It stops being safe the moment a lesson can arrive from a v2 pool file: no citations then means
*we were not told*, not *it was generated without research*.

So the exported block carries `mode` explicitly, and the importer records it. Where to put it in the
DB is the open question (see Open Questions): a nullable `ContentItem.research_mode` is the obvious
home, and `NULL` = unknown.

**The provenance endpoint gains a third state.** `research` / `standard` / `unknown`, and the
Grounding panel needs a third branch. An `unknown` lesson must say "not recorded" — not "generated
from the lesson seed", which is a claim about how it was made.

### D4 — Import is an idempotent upsert by business key, like the rest of CCSS

Citations key on `(lesson_id, order_index)`. Re-importing the same scope twice must produce the same
rows, and importing a lesson whose citations changed must converge on the file's version — the same
contract every other level of `import_content_pool` already meets (`slug`, `section_type`,
`slot_key`).

Deleting and re-inserting a lesson's citations inside one transaction is acceptable here, and
differs from the exercise case for a stated reason: nothing references a `LessonCitation` row (no
learner history hangs off it), whereas `exercise_attempts.exercise_id` is exactly why exercises must
never be delete-then-insert.

### D5 — Verification reports provenance separately, and a mismatch is visible

`verify_scope` returns provenance alongside content:

```
verification: {
  verified: true,               # content — unchanged meaning
  provenance_verified: false,   # new
  provenance_mismatches: ["building-rest-apis…/request-bodies-with-pydantic"],
  ...
}
```

A pull or push whose **content** verifies but whose **provenance** does not still returns 200 — it
did what it claimed — but the result names the mismatch, and the UI shows it. Silence here would
reproduce the original bug in a new place: the whole point is that losing provenance must be
impossible to miss.

### D6 — Production-authored content: promote, don't forbid

Two options for "what is the source of truth for a lesson edited in production":

- **(a) Disable authoring in production.** Simple and unambiguous. Rejected as the primary: it
  removes the ability to fix a bad lesson in front of learners without a full code-deploy cycle,
  which is a real operational need and would push people toward editing the database by hand.
- **(b) Keep authoring, make the drift visible, and add an explicit promote path.** Recommended.
  Production already computes the same diff as authoring; a prod-authored lesson simply shows as
  `db_ahead`. What is missing is (i) a visible, standing warning that `db_ahead` in production means
  **"this exists only here and a Pull will overwrite it"**, and (ii) a way to get it out — export the
  scope's serialized JSON as a downloadable artefact an author commits in the authoring environment.

`can_push` stays `false` in production: the box's checkout is `git reset --hard` on every deploy, so
writing pool files there would be destroyed by the next deploy and would give a false sense of
having saved the work. Promotion therefore produces an artefact, not a file write.

The rule, stated once: **Git/CCSS is the deployable source of truth. Production edits are temporary
until promoted.**

### D7 — Quarantine the Markdown pool; prove it is unused first

Order matters: **prove, then remove.** `pool_service` is imported by `content_sync` for
`default_pool_dir()`, so it cannot simply be deleted — the quarantine is of the *lossy
export/import path*, not the module.

- Confirm no caller depends on `import_pool` / `export_pool` other than the admin buttons and
  `SEED_POOL_DIR`.
- Remove the admin Export/Import-pool buttons and their endpoints, or gate them behind an explicit
  "legacy" flag that is off by default.
- Point `SEED_POOL_DIR` at `import_content_pool` (the faithful one) or remove the wiring. As it
  stands it would import 0 lessons from a v2 pool while *looking* like it seeded — the worst of both
  outcomes.
- Keep `openspec/specs/content-pool/` accurate: the Markdown format becomes historical.

## Risks / Trade-offs

- **A provenance mismatch will not block a content sync (D2).** → Reported explicitly by D5, shown
  in the UI, and asserted in tests. Accepted deliberately: the alternative is a fleet-wide false
  `diverged`.
- **Adding a `research` block to `lessons.json` changes files for every scope on first push.** → The
  content hash is untouched, so sync state must not move; task 6.1 asserts exactly that before
  anything else is trusted.
- **A v2 → v3 asymmetry could silently downgrade provenance.** An older environment importing a v3
  file must not crash, and a v3 environment reading a v2 file must record `unknown` rather than
  `standard`. → Both directions asserted (task 2.5).
- **`snippet` text in git.** Citation snippets are quotations from licensed documentation, already
  stored in the DB and shown to learners. Export puts them in a git repo — acceptable for
  permissively-licensed sources, and the licence is carried alongside precisely so this stays
  auditable. Worth an explicit check that no snippet from a non-permitted licence can be exported.
- **Removing the admin Export/Import buttons is user-visible.** → They export a format nothing
  reads and import one that silently freezes exercises against regeneration; leaving them is the
  larger risk.

## Migration Plan

1. Serializer + provenance hash + export, behind no flag (additive to the JSON; nothing reads it
   yet). Assert no lesson's content hash moves.
2. Importer support + the explicit mode field + the `unknown` state in the provenance API and UI.
3. Bump `manifest.schema_version` to 3 on write; keep v2 read support.
4. Push each scope once, in the authoring environment, and commit — the pool gains provenance
   incrementally, per scope, reviewable as a normal `git diff`.
5. Verification surfacing, then the publish→push UI marker.
6. Markdown-pool quarantine (D7), last, since it is independent.

**Rollback:** the `research` block is additive and ignorable. Reverting the code leaves v3 files
readable by a v2 reader for content purposes — the extra key is skipped, not fatal. No data is
destroyed at any step, and nothing here re-runs research.

## Open Questions

- **Where does the explicit mode live?** A nullable `ContentItem.research_mode`, or infer from a
  new `LessonCitation`-adjacent marker? A column is simpler and survives having zero citations,
  which a research run with no retrieved evidence would produce. Leaning column.
- **Should `chunk_count` be exported on the pack?** It describes the origin corpus, not the lesson,
  and will be wrong the moment the pack is rebuilt. Useful for "how much evidence existed"; possibly
  misleading later. Leaning include, clearly labelled as origin-time.
- **Does the learner-facing Sources list need the licence and trust tier?** Currently admin-only.
  Out of scope here, but the data will be present once this lands.
- **Should promotion (D6) be a scope-level artefact or per-lesson?** Scope-level matches how sync
  already works; per-lesson matches how an admin thinks about a hotfix.
