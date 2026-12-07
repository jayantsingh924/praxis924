# The Content Pool

Praxis924's curriculum lives in PostgreSQL, but it can be serialized to a **portable,
git-friendly folder** — the *content pool* — so curriculum can be exported, reviewed,
and grown across instances, independent of any LLM. The format is intentionally
**DevPedia-compatible**: Markdown for reading + quiz YAML for practice.

The application stays the producer/consumer: it **exports** its published lessons to the pool
and **imports** pool files back into the DB (publishing them for learners).

---

## Layout

```
content_pool/
  README.md                          # auto-generated format + contribution guide
  <technology-slug>/
    technology.json                  # { name, slug, description }
    <framework-slug>/
      framework.json                 # { name, slug, description }
      README.md                      # lesson index table
      01-<lesson-slug>.md            # reading: front-matter + ## sections
      02-<lesson-slug>.md
      quizzes/
        01-<lesson-slug>.yaml        # practice exercises for lesson 01
        02-<lesson-slug>.yaml
```

The leading `NN-` is just ordering; on import the slug is the filename minus that prefix, and
`order` comes from the front-matter.

### Lesson Markdown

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

### Quiz YAML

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

- **Admin UI:** Admin console → **Export pool** → downloads `content_pool.zip`.
- **API:** `GET /api/v1/admin/pool/export` (admin JWT) → zip.
- **CLI (writes to disk):**
  ```bash
  docker compose exec backend python -m app.scripts.export_pool /app/content_pool
  docker compose cp backend:/app/content_pool ./content_pool   # copy out of the container
  ```

Only **published** lessons are exported. Empty frameworks/technologies are skipped.

## Import (pool → DB)

- **Admin UI:** Admin console → **Import pool** → upload a `content_pool.zip`.
- **API:** `POST /api/v1/admin/pool/import` (multipart `file=<zip>`).
- **CLI:**
  ```bash
  docker compose cp ./content_pool backend:/app/content_pool
  docker compose exec backend python -m app.scripts.import_pool /app/content_pool
  ```
- **Auto-seed on startup (opt-in):** set `SEED_POOL_DIR` to a mounted pool path and the backend
  imports it on boot.

Import is **idempotent**: existing technologies/frameworks are reused and lessons whose slug
already exists are **skipped** (never duplicated). Imported lessons are created **published +
generated**, so they appear in `/learn` immediately.

---

## Validate (before contributing)

```bash
cd backend
DATABASE_URL=sqlite:///./ci_gate.db uv run python -m app.scripts.ci_content_gate ../content_pool_sample
```

Runs the canonical JSON content gate against a fresh SQLite database and exits non-zero on any
validation or audit error. This is the same sample-pool gate used by public CI.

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
