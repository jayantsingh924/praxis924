# Sample content pool

A small curriculum that ships with the open-source repo, so the app, the admin
content sync and CI all run without the production curriculum.

- **Licence:** MIT, like the rest of the repository. This content was written for
  the sample and can be reused freely.
- **What it holds:** one technology (`python`), one domain (`starter-sample`),
  one path with two lessons. Each lesson has the four required sections and
  five multiple-choice exercises.
- **Production curriculum:** kept in a separate private repository. Maintainers
  clone it into `./praxis924-core`, which this repo ignores.

## Use it

`.env.example` already sets `CONTENT_POOL_DIR=./content_pool_sample`, which
`docker-compose.yml` mounts at `/app/content_pool`. Load it into your database
from the admin console (the **Canonical Content Sync** panel, pull direction), or run this from `backend/`:

```sh
python -m app.scripts.import_content_pool ../content_pool_sample/python/starter-sample --status draft
```

## Check it

CI runs the same content gate as the production pool:

```sh
cd backend
DATABASE_URL=sqlite:///./ci_gate.db python -m app.scripts.ci_content_gate ../content_pool_sample
```

The layout is the canonical JSON format (schema v2):
`<technology>/<domain>/{manifest,learning-paths,lessons,sections,exercises}.json`.

## Skills

The pool carries the skill graph, so an instance built from it can map goals to lessons:

- `<technology>/skills.json` lists the skills the technology's lessons use, with their
  prerequisites (`{"schema_version": 1, "skills": [...], "edges": [...]}`).
- Each lesson in `lessons.json` has `"skills": ["slug", ...]`, and each exercise in
  `exercises.json` has `"skill": "slug"` (or `null` when it measures more than one skill).

Import creates the skills an instance lacks and adds the tags. It never renames an existing
skill, removes a tag or clears an exercise's skill. A slug that `skills.json` does not define is
reported as `unknown_skills` and skipped; the import still succeeds. `validate_pool` and the
content gate fail on an undefined slug or a prerequisite cycle.

The sample's two lessons and their exercises are tagged `python` (core Python).
