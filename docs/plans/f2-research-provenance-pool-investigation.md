# F2 investigation — should research provenance survive the Content Pool round-trip?

Status: **investigation/design only — no code changed.** Scope per
[`docs/project-plan.md`](../project-plan.md) (F3→F2→F4 sequence) and
[`docs/architecture/content-lifecycle-audit.md`](../architecture/content-lifecycle-audit.md) F2
finding. Not touched: the 200 `javascript/core` duplicate lessons (separate cleanup item).

## 1. What research provenance exists in DB today

Four tables/columns, none of them reachable from the canonical serializer:

| Where | Fields | Portable across environments? |
|---|---|---|
| `content_items.use_research` | tri-state (`NULL`/`true`/`false`) — the lesson's own generate-mode choice | Yes, as a value — but it's a DB column on the lesson row, not part of `serialize_db_lesson`'s output |
| `lesson_citations` (one row per retrieved chunk that grounded a generation run) | `source_name`, `snippet` (denormalized, survive source deletion), `score` (raw cosine, 0..1), `composite_rank` (trust-weighted, research only), `method` (`vector`\|`keyword`\|`fallback`\|`research`), `order_index`; **and** `chunk_id`/`data_source_id`/`run_id` FKs | Descriptive fields yes; the three FK ids **no** — they're this DB's own UUIDs, meaningless in a different database |
| `data_sources` where `kind='research'` (the pack) | `name`, `license`, `license_url`, `source_url`, `pinned_version`, `trust_tier`, `is_disabled`, `is_stale` | The *values* are portable (business-identifying: name + pinned_version + license); the row itself is not (a pack is built per-environment against that environment's Tavily/Jina quota, ADR/CLAUDE.md "no LLM anywhere in research... zero generation quota" note) |
| `content_chunks` (`evidence_type`, `topic`/`skill`/`concept`) | per-chunk classification | Only reachable via `lesson_citations.chunk_id`, same FK problem |
| `research_runs` | counters (`sources_discovered`, `pre_gate_rejected`, `chunks_stored`, …) | Operational telemetry about a pack *build*, not about a specific lesson — out of scope for "does this lesson's provenance survive" |

`GET /admin/content/{id}/provenance` (`admin.py:2467`) is the only place all of this is already
assembled and read together — `mode` (`research`/`standard`) is derived purely from whether
`lesson_citations` for that lesson have `method="research"`, never from the framework owning a
pack or from the global toggle. That's the right design and the audit's finding stands on top of
it: it's a **live, DB-only** read.

## 2. Exactly what is lost during DB → JSON → fresh DB round-trip

`serialize_db_lesson` (`content_serialization.py:44`) is the **only** function that produces what
the pool stores, and its output is exactly:

```
lesson    : slug, title, topic, level, objective, exclusions, order_index
sections  : section_type, order_index, content, score, rounds   ← "score" here is the AI REVIEW
                                                                    score (0-10), unrelated to
                                                                    LessonCitation.score (cosine)
exercises : slot_key, exercise_type, order_index, question, options, answer, solution
```

None of the four provenance sources in §1 appear anywhere in that tuple. Confirmed empirically
(from the audit, re-verified by code reading, not re-run against prod in this pass):

```
grep -roE '"(citation|citations|use_research|composite_rank|trust_tier|pinned_version|method|data_source_id|evidence_type)"' content_pool/   →  0 matches
```

So the round-trip loses, in order of what a learner/admin would notice:
1. **Whether the lesson was research-grounded at all** (`use_research`, `mode`).
2. **Which sources it cited** (`lesson_citations` rows — what the learner-facing Sources panel
   shows today, per `ContentLearnerOut.citations`).
3. **How trustworthy/current those sources were** (`trust_tier`, `pinned_version`, `is_stale`).
4. **How the citation set was ranked** (`composite_rank` vs raw `score`).

Nothing here is a bug in the exporter — it's doing exactly its documented job (faithfully
round-trip *content*). The gap is that provenance was never in scope for what "content" means.

## 3. What would exporting provenance do to content hashes and sync status

**Nothing — if done correctly, and dangerously — if done carelessly. This is the crux of the design.**

`canonical_lesson_hash` (`content_hash.py`) does not hash arbitrary dict keys — it explicitly
projects onto three fixed whitelists before hashing:

```python
_LESSON_FIELDS    = ("slug", "title", "topic", "level", "objective", "exclusions", "order_index")
_SECTION_FIELDS   = ("section_type", "order_index", "content", "score", "rounds")
_EXERCISE_FIELDS  = ("slot_key", "exercise_type", "order_index", "question", "options", "answer", "solution")
```

`{k: lesson.get(k) for k in _LESSON_FIELDS}` — extra keys on the dict that aren't in the tuple are
silently ignored by the hash. So there are genuinely two different moves that read as "add
provenance to the pool" but have opposite consequences:

- **(a) Add provenance as sibling data the hash never looks at** — e.g. a new `provenance.json`
  file per scope, or extra keys on the lesson/section dicts that are *not* added to
  `_LESSON_FIELDS`/`_SECTION_FIELDS`. **Hashes are unaffected.** Sync status, `in_sync`/`diverged`
  classification, and the whole CCSS diff engine keep meaning exactly what they mean today.
- **(b) Add provenance fields into the whitelists themselves** (what the audit's "touching the
  serializer re-keys every lesson hash" line warns about). Every one of the 152 already-hashed
  lessons gets a new hash the instant the field list changes — a mass one-time `diverged` event
  across the whole catalogue with zero actual content change, and worse ongoing: citations are
  **"replaced wholesale on each generation run"** (`LessonCitation` docstring) and can legitimately
  differ between two runs that produce byte-identical prose (retrieval order, embedding
  non-determinism, a chunk re-indexed). If provenance were hash-covered, **regenerating a lesson
  with no visible change would still flip it to `diverged`** — directly undermining CCSS's stated
  purpose ("hash equality should mean content is equal").

**Conclusion: (a) is the only sound design.** Provenance must never become a hash input.

## 4. Runtime-only metadata vs serialized provenance — comparison

| | **Runtime-only** (status quo) | **Serialized, non-hashed** (§3a) | **Serialized, hashed** (§3b) |
|---|---|---|---|
| Survives DB → pool → fresh DB | No | Yes (as a snapshot) | Yes |
| Affects CCSS `in_sync`/`diverged` | N/A (nothing to diff) | No — by design | Yes — and spuriously, per §3 |
| Reconnects to a live pack on import | N/A | **No, and can't** — a pack is built per-environment; the target DB almost certainly has no row with that `data_source_id`. At best it's descriptive ("built from a pack named X, pinned to version Y, trust tier Z") | Same limitation |
| What it actually answers | "Is *this* database's copy grounded, right now?" | "Was the content *that crossed into this pool commit* grounded, historically?" | Same as non-hashed, plus false-positive diffs |
| Implementation cost | None (already works) | New serializer function + 1 new pool file + import-side "attach descriptively" logic; existing serializer/hash/CCSS untouched | Touches `content_hash.py` and every hash caller; needs a migration story for 152 already-hashed lessons |
| Consistent with "fail open, always" / provenance-is-enhancement philosophy already in this codebase | Yes | Yes | No — makes provenance load-bearing for sync correctness |

The environment-locality problem (2nd row) is real regardless of which serialized option is
chosen: **a research pack cannot be exported and re-built on another instance** — it was built
against that instance's Tavily/Jina quota (CLAUDE.md: "makes zero external provider calls" is
true only for *generation*; the pack *build* step is the one that spends quota, and it's
explicitly a manual per-instance action, "Building a pack is an explicit per-path action... the
only step that spends Tavily/Jina quota"). So even a fully "serialized" design cannot make
provenance *live* again after import — a `data_source_id` pointing at nothing on the importing
side is expected, not a bug. Any design here is inherently building a **historical record**, not
a portable live link.

## 5. Recommendation, with pros/cons

**Recommend: serialize provenance as a new, separate, non-hash-covered pool artifact — a
`provenance.json` per scope, written by a new function parallel to (not inside)
`serialize_db_lesson`, read back by import as descriptive/attached-but-inert metadata.**

Concretely (design sketch, not a task list):
- A new function, e.g. `serialize_lesson_provenance(db, lesson) -> dict | None`, returns `None`
  when a lesson has no research citations (the 24-of-25-paths case — keeps the file absent/empty
  for almost every scope) or a small dict: `{mode, use_research, citations: [{source_name,
  snippet, score, composite_rank, method, order_index}], packs: [{name, pinned_version, license,
  trust_tier}]}` — deliberately **no FK ids** (chunk_id/data_source_id/run_id never leave the DB
  they were generated in, for the reason in §1/§4).
- Written to `content_pool/<tech>/<domain>/provenance.json`, keyed the same way `sections.json`/
  `exercises.json` are (by `path_slug` → `lesson_slug`).
- **Never fed to `canonical_lesson_hash`.** `content_sync.diff_scope`/`status` compute sync state
  exactly as today; provenance travels alongside but plays no role in `in_sync`/`diverged`.
- Import (`import_content_pool.py`) reads it back **best-effort, informational-only**: it can set
  `content_items.use_research` and denormalize a *read-only historical* citations display (e.g. on
  the admin provenance panel, labelled "as recorded at export time" rather than the live
  `lesson_citations` table) — but it must NOT attempt to recreate `lesson_citations` rows with
  fabricated FKs, and must NOT claim `mode="research"` reconnects to a live, re-groundable pack on
  the new instance.
- `LessonProvenanceOut` / the admin Grounding panel would need a way to distinguish "live DB
  provenance" (current behaviour, this environment generated it) from "imported historical
  provenance" (arrived via the pool, sourced from a different environment) — otherwise production
  could show a `🧠 RESEARCH GROUNDED` badge implying its *own* pack grounded the lesson, when in
  fact only *authoring's* pack did, at a point in time. This distinction is exactly the kind of
  thing G7/G8 already fought to keep truthful — same bar applies here.

**Pros:**
- Answers the actual complaint (15 research-grounded lessons currently look identical to plain
  content once they reach the pool/production) without touching anything CCSS depends on for
  correctness.
- Zero risk to the 152-lesson hash baseline or the sync status badge — verified safe by
  construction (§3), not by testing after the fact.
- Additive and reversible: a scope with no research citations gets no `provenance.json` at all,
  so this is invisible to the 24-of-25 paths with no research.

**Cons / open questions to resolve before implementation, not now:**
- Needs a genuinely new schema-version bump or at least a documented pool-format addition (a 5th
  JSON file per scope) — touches `export_content_pool.py`, `import_content_pool.py`,
  `ci_content_gate.py` (decide whether the content gate validates `provenance.json`'s shape), and
  the admin provenance UI (to show "historical" vs "live" honestly).
- Decide the retention/staleness question: if a pack is later rebuilt or disabled in the
  authoring environment, does a previously-exported `provenance.json` get regenerated on the next
  push, or does it silently go stale? (Recommend: regenerate on every push, same as
  sections/exercises — it's cheap, no LLM calls, pure DB reads.)
- Decide whether `research-grounded fill-gaps` (currently proposal-only,
  `openspec/changes/research-grounding-in-fill-gaps`) should be sequenced before or after this —
  they're independent, but both touch "what does research grounding mean outside the authoring
  environment."

## 6. Smallest safe OpenSpec scope, if implementation is warranted

A single change, e.g. `openspec/changes/pool-research-provenance-snapshot/`, scoped to exactly:
1. `content_serialization.py`: add `serialize_lesson_provenance` (new function, does not modify
   `serialize_db_lesson`).
2. `export_content_pool.py` / `import_content_pool.py`: write/read `provenance.json`, best-effort,
   never raising on absence.
3. `content_hash.py`: **explicitly untouched** — add a test asserting `provenance.json` is not a
   parameter to `canonical_lesson_hash` and that adding/removing it doesn't change any existing
   lesson's hash (regression guard against the exact risk in §3b).
4. `LessonProvenanceOut` / admin Grounding panel: add a `source: "live" | "imported"` (or similar)
   field so an imported snapshot is never displayed as if it were this environment's own live
   grounding.
5. `ci_content_gate.py`: decide validate-or-ignore for the new file (recommend: ignore/optional in
   v1, don't block CI on a new file's shape).

Explicitly **out of scope** for that change: reconnecting imported provenance to a live,
re-groundable pack (§4 — not possible by construction); the 200 `javascript/core` duplicate
lessons; F4 (production authoring governance).

---

**Bottom line for the decision:** research provenance CAN survive the pool round-trip safely, but
only as a **separate, historical, non-hash-covered artifact** — never by adding fields to the
serializer/hash whitelist that CCSS's diff correctness depends on. Whether it's *worth* building
now is a product call (15 lessons today, one this-environment-only pack situation), not a
technical blocker — the technical path is now scoped and safe.
