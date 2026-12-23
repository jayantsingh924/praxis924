# The Content Pool

Praxis924's curriculum lives in PostgreSQL, but it is also stored as a **portable,
git-friendly folder** — the *content pool* — so curriculum can be exported, reviewed,
and grown across instances, independent of any LLM. The canonical pool is **lossless,
slug-keyed JSON** ([ADR 0015](../decisions/0015-content-pool-is-the-canonical-faithful-curriculum-store.md)).

The application stays the producer/consumer: it **exports** curriculum to the pool and
**imports / syncs** pool files back into the DB (publishing them for learners).

---

## Layout

```
<pool root>/                         # mounted in the backend at /app/content_pool
  <technology-slug>/
    <domain-slug>/
      manifest.json                  # schema version, technology/domain identity
      learning-paths.json            # frameworks (paths) in the domain
      lessons.json                   # lessons, keyed by path slug
      sections.json                  # the four sections per lesson
      exercises.json                 # exercises (with slot_key + solution)
    skills.json                      # optional: the technology's skills and edges
```

**Skills (`skills.json`, optional).** Each technology folder can carry its skill taxonomy:
`schema_version` 1, `skills` (slug, name, description, status `active`|`planned`) and
`edges`. Lessons then list `"skills": [slug]` and exercises `"skill": slug|null`. Import
creates missing skill nodes and edges by slug and tags lessons and exercises. It never
renames a node, removes a tag or clears an exercise skill. A slug that no taxonomy defines
is reported as `unknown_skills`, and the import continues. Tags are not part of the
content hash, so tagging never shows up as drift. Pools without `skills.json` import
unchanged. The CI content gate then runs the approved taxonomy seed
(`app/curriculum_data/skills/*.yaml`) and fails on an untagged published lesson in an
onboarding track, or on an active skill with no published lesson
(fix-first-learner-onboarding, groups 2–3).

See [`content_pool_sample/`](../../content_pool_sample/README.md) for a real example. Business
identity is the **slug** at every level (and `slot_key` for exercises), never the UUID, so the
same pool imports cleanly into any database.

**Where the pool lives:** `docker-compose.yml` bind-mounts `${CONTENT_POOL_DIR:-./praxis924-core/content}`
at `/app/content_pool`. For maintainers that is the private `praxis924-core` checkout; contributors set
`CONTENT_POOL_DIR=./content_pool_sample` in `.env`. Because it is a **read-write bind mount**, anything
written to `/app/content_pool` inside the container lands directly in that checkout on the host.

### Legacy DevPedia export (lossy)

`app.scripts.export_pool` / `import_pool` / `validate_pool` (and startup `SEED_POOL_DIR` seeding)
still speak an older, human-readable Markdown + quiz-YAML format via `pool_service.py`. It drops
fields a rebuild needs (exercise `slot_key`, `solution`, lesson `exclusions`, section `score`), so
it is **not** the canonical pool — use it only to produce a readable DevPedia-style copy:

```
<legacy pool>/
  README.md                          # auto-generated format + contribution guide
  <technology-slug>/
    technology.json                  # { name, slug, description }
    <framework-slug>/
      framework.json                 # { name, slug, description }
      README.md                      # lesson index table
      01-<lesson-slug>.md            # reading: front-matter + ## sections
      quizzes/
        01-<lesson-slug>.yaml        # practice exercises for lesson 01
```

The leading `NN-` is just ordering; on import the slug is the filename minus that prefix, and
`order` comes from the front-matter.

#### Lesson Markdown

```markdown
---
title: Decorators
technology: Python
framework: Python Core
level: advanced          # basic | intermediate | advanced
topic: Metaprogramming
order: 18
summary: One-line summary.
---

# Decorators

## Main Explanation
...

## Practical Example
...

## Key Principles
...

## Summary
...
```

Section headings map to the DB `section_type`s:

| Heading | section_type |
|---|---|
| Main Explanation | `main_explanation` |
| Practical Example | `practical_explanation` | 
| Key Principles | `key_principles` |
| Summary | `summary` |

Unrecognized `##` headings (e.g. a DevPedia "Concept" / "Sub-Concepts" / "Common Interview
Questions") are aliased where possible, otherwise folded into `main_explanation` so nothing is lost.

#### Quiz YAML

```yaml
topic: "Metaprogramming"
level: "advanced"
exercises:
  - type: mcq            # mcq | fill_blank | calculation
    question: "What does @wraps preserve?"
    options: ["Name & docstring", "Return type", "Args", "Nothing"]
    answer: "Name & docstring"
    solution: "functools.wraps copies __name__/__doc__ to the wrapper."
```

---

## Export (DB → pool)

- **CLI (canonical JSON, one technology/domain at a time):**
  ```bash
  docker compose exec backend python -m app.scripts.export_content_pool <technology_slug> <domain_slug> [out_root]
  ```
  `out_root` defaults to `/app/content_pool` — i.e. it writes **straight into the mounted pool
  checkout on the host** (the private `praxis924-core/content` unless you set `CONTENT_POOL_DIR`).
  Pass a scratch path (e.g. `/tmp/pool_export`) if you only want a copy.
- **Admin UI (authoring environments):** content sync — `GET /api/v1/admin/sync/status`, `POST /api/v1/admin/sync/push`
  (refused unless `CONTENT_AUTHORING_ENV` allows it).
- **Legacy DevPedia Markdown copy:** write it to a scratch directory, never to `/app/content_pool`:
  ```bash
  docker compose exec backend python -m app.scripts.export_pool /tmp/devpedia_pool
  docker compose cp backend:/tmp/devpedia_pool ./devpedia_pool   # copy out of the container
  ```

The old `GET /api/v1/admin/pool/export` zip endpoint (and its Admin console button) is deprecated
and always refuses.

## Import (pool → DB)

- **Admin UI / API:** content sync — `GET /api/v1/admin/sync/status` shows drift, `POST /api/v1/admin/sync/pull`
  loads the canonical pool into the DB.
- **CLI (canonical JSON):**
  ```bash
  docker compose exec backend python -m app.scripts.import_content_pool /app/content_pool/<technology_slug>/<domain_slug> [--status draft|published]
  ```
  The pool is already mounted at `/app/content_pool`; there is no need to copy it in. **Do not**
  `docker compose cp` a folder into `/app/content_pool` — that overwrites files in the host checkout
  behind the bind mount.
- **Auto-seed on startup (opt-in, legacy format only):** set `SEED_POOL_DIR` to a mounted
  **Markdown-shaped** pool path and the backend imports it on boot. It does not read the canonical JSON pool.

The old `POST /api/v1/admin/pool/import` zip upload is deprecated and always refuses.

Canonical import upserts by business key (slug, `slot_key`), so it is **idempotent** and the same
pool rebuilds any database, empty or existing.

---

## Validate (before contributing)

```bash
cd backend
DATABASE_URL=sqlite:///./ci_gate.db uv run python -m app.scripts.ci_content_gate ../content_pool_sample
```

Runs the canonical JSON content gate against a fresh SQLite database and exits non-zero on any
validation or audit error. This is the same sample-pool gate used by public CI, and `make check`
(and `make verify`) run it for you.

---

## Contributing curriculum (the workflow)

The production curriculum lives in a private repository (`praxis924-core`, folder `content/`)
that authorized maintainers clone into `./praxis924-core`; it is not part of this open-source repo. This
repo ships an MIT sample, [`content_pool_sample/`](../../content_pool_sample/README.md), for local
development and CI. Public curriculum contributions should update the sample only:

1. Fork the repo; add/edit canonical JSON files under
   `content_pool_sample/<technology>/<domain>/`.
2. Run the content gate shown above.
3. Open a PR. Production curriculum changes are maintained separately in the private repository.

This keeps the public sample useful for local development without publishing the production corpus.

## Optional: AI enrichment

Hand-authored lessons can later be enriched by the LLM via per-lesson **Fill gaps**
(`POST /admin/content/{id}/fill-gaps`), which generates **only** missing/empty sections and
missing exercise kinds (0 LLM calls when already complete), then re-export to refresh the pool.
