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
python -m app.scripts.validate_pool content_pool
```

Checks lesson front-matter (required keys, valid level, presence of `## ` sections) and quiz
schema (valid `type`, non-empty questions, MCQ has options). Exits non-zero on any error —
suitable for a pre-PR / CI check.

---

## Contributing curriculum (the workflow)

The pool is the source of truth. Its materials are not cleared for public reuse yet; check
[`content_pool/LICENSE`](../../content_pool/LICENSE) before sharing or redistributing them. To add
or improve content **without touching the app**:

1. Fork the repo; add/edit files under `content_pool/` following the format above
   (a lesson `.md` + its `quizzes/*.yaml`).
2. Run `python -m app.scripts.validate_pool content_pool`.
3. Open a PR. Once merged, any Praxis924 instance can **Import pool** to ingest it.

This makes the corpus grow independently of LLM quotas: anyone can drop curated files in →
import → live. (Authoring is also how thin lessons were filled when provider quota ran out.)

## Optional: AI enrichment

Hand-authored lessons can later be enriched by the LLM via per-lesson **Fill gaps**
(`POST /admin/content/{id}/fill-gaps`), which generates **only** missing/empty sections and
missing exercise kinds (0 LLM calls when already complete), then re-export to refresh the pool.
