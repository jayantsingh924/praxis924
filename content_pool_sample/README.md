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
