# Praxis924 Content Pool

The **canonical, versioned, portable source of truth** for curriculum content — organised per
technology and domain. The database is a *projection* of this pool: it is rebuilt from here, not
the other way around ([ADR 0015](../docs/decisions/0015-content-pool-is-the-canonical-faithful-curriculum-store.md),
[ADR 0012](../docs/decisions/0012-approved-curriculum-is-source-of-truth-regeneration-is-exploratory.md)).

## Two formats — do not confuse them

| | Canonical (this pool) | DevPedia export (`pool_service`) |
| --- | --- | --- |
| Format | **faithful, lossless JSON** | Markdown + quiz YAML |
| Purpose | source of truth; rebuild the DB | human-readable; share after rights review |
| Fidelity | full — carries `slot_key`, `solution`, `exclusions`, section `score`, objectives | **lossy** — drops all of those; published-only |
| Round-trips into the DB? | yes, faithfully | no — never import *canonical* data from it |

The Markdown/YAML export is still available (admin **Export pool** / `python -m app.scripts.export_pool`)
for sharing and DevPedia interop, but it is a **derivative**, not the record. The lossy format was
the reason it cannot be canonical: it silently discards curriculum meaning (see ADR 0015).

## Canonical layout (faithful JSON)

```
content_pool/
  <technology-slug>/
    <domain-slug>/
      manifest.json         # technology + domain metadata, schema_version, counts
      learning-paths.json   # frameworks (paths) with full metadata, slug-keyed
      lessons.json          # { path-slug: [ {slug,title,topic,level,objective,exclusions,order} ] }
      sections.json         # { lesson-slug: [ {section_type,content,score,rounds,order} ] }
      exercises.json        # { lesson-slug: [ {slot_key,type,question,options,answer,solution,order} ] }
```

**Business identity is the slug at every level, never the UUID** — so a pool imports cleanly into
any database. `exercises[*].slot_key` is the exercise's business identity
([ADR 0010](../docs/decisions/0010-exercise-identity-slot-key-vs-uuid.md)); `lessons[*].exclusions`
are its reserved-topic boundaries ([ADR 0013](../docs/decisions/0013-coverage-principle-four-section-rubric-is-a-pinned-contract.md)).

## Tooling

- **Export (DB → pool):** `python -m app.scripts.export_content_pool <tech-slug> <domain-slug>`
  — one-time capture, and re-capture after any regeneration.
- **Import (pool → DB):** `import_content_pool` — rebuilds/updates the DB from the pool, upserting
  by slug / slot_key. This is the mechanism the production migration uses. *(In progress.)*

## Contributing

Content changes are reviewed as PRs against the JSON above. Once merged, import into any Praxis924
instance with `import_content_pool`.

## License and source review

The curriculum and exercises in this folder have not completed a source and
rights review and are excluded from the root [MIT License](../LICENSE). Do not
assume that repository visibility or the software license grants permission to
reuse or redistribute this material. Before accepting community curriculum,
verify its provenance and agree on a separate content license. See
[`LICENSE`](LICENSE) for this status.
