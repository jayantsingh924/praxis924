# Folder Structure and Implementation Strategy - Praxis924

This document records the current repository layout and near-term implementation strategy.

## Repository Layout

```text
Praxis924/
|-- backend/
|   |-- app/
|   |   |-- api/
|   |   |   |-- deps.py            # shared FastAPI auth/entitlement dependencies
|   |   |   `-- v1/__init__.py     # versioned router composition; preserves public prefixes/tags
|   |   |-- core/                  # configuration, DB, security, logging, middleware, exceptions
|   |   |-- domains/
|   |   |   |-- identity/         # auth, users, login protection, user administration
|   |   |   |-- curriculum/       # catalog, authoring, RAG, research, generation, content pool
|   |   |   |-- learning/         # practice, progress, journey, mastery, goals, diagnostics
|   |   |   |-- mentor/           # Lucy, chat, Mentor OS capabilities and audit
|   |   |   |-- community/        # messaging, social, engagement, contributions, notifications
|   |   |   `-- administration/   # analytics, subscriptions, payments, contact, platform settings
|   |   |       # Each domain owns its api/, models/, repositories/, schemas/, and services/.
|   |   |       # Curriculum and learning also own their DBOS workflows under workflows/.
|   |   |-- integrations/         # reusable external-provider adapters (AI, embeddings, email, payments)
|   |   |-- models/__init__.py    # explicit registry of every domain model for Alembic/create_all
|   |   |-- prompts/              # shared prompt templates not assigned to a single domain
|   |   |-- scripts/              # backend CLI utilities
|   |   |-- seed_data/            # bundled seed datasets
|   |   |-- tests/                # pytest (+ live-stack integration, marker: integration)
|   |   `-- main.py               # application composition root and workflow registration
|   |-- migrations/               # Alembic env + versions (0001_baseline, 0002_onboarding_fields)
|   |-- alembic.ini
|   |-- Dockerfile
|   |-- pyproject.toml
|   `-- uv.lock
|-- frontend/
|   |-- public/
|   |-- src/
|   |   |-- app/
|   |   |   |-- (dashboard)/                # learner shell (auth layout)
|   |   |   |   |-- dashboard/page.tsx
|   |   |   |   |-- learn/                  # library + technology/framework/lesson viewers + per-fw interview
|   |   |   |   |   |-- page.tsx
|   |   |   |   |   |-- technologies/[techSlug]/page.tsx
|   |   |   |   |   |-- frameworks/[fwId]/page.tsx
|   |   |   |   |   |-- frameworks/[fwId]/interview/page.tsx
|   |   |   |   |   `-- lessons/[lessonId]/page.tsx
|   |   |   |   |-- roadmap/page.tsx
|   |   |   |   |-- chat/page.tsx           # AI Teacher
|   |   |   |   |-- progress/page.tsx
|   |   |   |   |-- review/page.tsx         # spaced-repetition review queue
|   |   |   |   |-- search/page.tsx
|   |   |   |   |-- mock-interview/page.tsx
|   |   |   |   |-- contribute/page.tsx
|   |   |   |   `-- layout.tsx
|   |   |   |-- admin/                      # admin console
|   |   |   |   |-- page.tsx
|   |   |   |   |-- technologies/[techId]/page.tsx
|   |   |   |   |-- frameworks/[fwId]/page.tsx
|   |   |   |   |-- content/[contentId]/page.tsx
|   |   |   |   `-- contributions/page.tsx
|   |   |   |-- login/page.tsx
|   |   |   |-- register/page.tsx
|   |   |   |-- onboarding/page.tsx
|   |   |   |-- globals.css
|   |   |   |-- layout.tsx
|   |   |   `-- page.tsx
|   |   |-- domains/                        # mirrors backend/app/domains (see Frontend Strategy)
|   |   |   |-- identity/                   # auth-service, admin-users-service, guest-wall, language-toggle
|   |   |   |-- curriculum/                 # types.ts (domain models), admin + content API, badges, domain tree UI
|   |   |   |-- learning/                   # journey, progress, practice, goals, roadmap; exercise/journey UI
|   |   |   |-- mentor/                     # Lucy: mentor + chat API, lucy-* components, voice, presence, store
|   |   |   |-- community/                  # messaging, social, engagement, notifications, push, chat-dock store
|   |   |   |-- administration/             # analytics, subscriptions, payments, contact, paywall
|   |   |   `-- marketing/                  # frontend-only: blog, public-site content
|   |   |       # Each domain owns api/, components/, hooks/, store/, lib/ as needed.
|   |   `-- shared/                         # mirrors backend core/: no domain knowledge
|   |       |-- api/                        # api-client (axios + auth/refresh), stream (SSE), errors
|   |       |-- session/                    # use-auth-store (token + profile), onAuthCleared
|   |       |-- store/                      # app-wide UI state: use-ui-store, use-paywall-store
|   |       |-- ui/                         # modal, side-panel, focus-layer, markdown, code-editor, brand-logo
|   |       |-- motion/  pwa/  layout/      # animation primitives, PWA, public site chrome
|   |       `-- lib/                        # i18n, site config, date helpers
|   |-- Dockerfile
|   |-- package.json
|   |-- tailwind.config.js
|   `-- tsconfig.json
|-- content_pool/                 # curriculum data; rights review pending, exclude from public release
|-- docs/
|-- docker-compose.yml
|-- .env.example
`-- README.md
```

## Backend Strategy

The backend is a modular monolith organized by business capability:

- `api/deps.py` holds dependencies shared across routers; `api/v1/__init__.py` is the single
  versioned composition point and assigns the existing URL prefixes and OpenAPI tags.
- `domains/<domain>/` colocates each capability's routers, SQLAlchemy models, repositories,
  Pydantic schemas, services, and (where needed) durable workflows.
- `integrations/` contains reusable external-provider adapters. Database-backed orchestration and
  product policy stay in their owning domains.
- `core/` contains cross-cutting runtime concerns; `prompts/` retains templates not yet assigned to
  a single domain.
- `models/__init__.py` is a compatibility registry that imports every domain model so Alembic and
  startup `create_all()` see the same metadata.
- `main.py` composes the application, loads the model registry, and explicitly registers DBOS
  workflows before launch.
- `scripts/`, `seed_data/`, `migrations/`, and `tests/` remain application-wide support packages.

New tables are created at application startup with `Base.metadata.create_all(bind=engine)`.
Alembic **is** configured (`backend/alembic.ini`, `backend/migrations/`) with two migrations
(`0001_baseline`, `0002_onboarding_fields`); existing DBs are stamped at `0001_baseline`.
*Altering* existing tables (add/drop column, change an enum) goes through Alembic, while new
tables still come from `create_all` on startup. See `CLAUDE.md`.

## Frontend Strategy

The frontend uses Next.js App Router with route groups for authenticated dashboard screens, and
follows the **same domain architecture as the backend**:

- `src/app/` is the route tree only (Next.js requires it). Pages and layouts compose domain
  components; they do not own reusable logic. A component used by a single route may stay
  colocated in that route's `_components/`; once a second route needs it, it moves into a domain.
- `src/domains/<domain>/` uses the backend's domain names: `identity`, `curriculum`, `learning`,
  `mentor`, `community` and `administration`. A frontend API client lives in the domain that owns its
  backend router. For example, `adminService` calls `curriculum/api/admin.py`, so it lives in
  `domains/curriculum/api/`, and `admin-users-service` lives in `identity`. Each domain uses
  `api/` (typed endpoint clients), `components/`, `hooks/`, `store/` (Zustand) and `lib/` (pure logic)
  as needed. Shared domain models live in `types.ts` (e.g. `domains/curriculum/types.ts`).
  `marketing/` is the one frontend-only domain (public site, blog).
- `src/shared/` is the equivalent of backend `core/`: the API client and session, UI primitives,
  motion, PWA, site chrome, i18n. **It must never import a domain or `src/app`.** When shared code
  needs a domain behaviour, invert the dependency. For example, `clearAuth()` runs listeners that
  domain stores register with `onAuthCleared()`.
- Domains may import `shared/` and other domains, but never `src/app`.

**Import style:** use relative imports inside one domain (or one `shared/` folder) and the `@/`
alias for anything else (`@/domains/learning/api/progress-service`, `@/shared/ui/modal`). Domain
folders have no `index.ts` barrels, because barrels across domains create runtime import cycles
(identity ↔ community) and weaken tree-shaking in client bundles.

**Enforcement:** `frontend/eslint.config.mjs` fails `npm run lint` if a file in `shared/` imports a domain
or `src/app`, or if a file in a domain imports `src/app`. `tailwind.config.js` scans `src/app`,
`src/domains` and `src/shared`. If you add a new source root, add it there too, or its classes are
purged from production CSS.

Important frontend routes:

- `/` (landing), `/login`, `/register`, `/onboarding`
- `/dashboard`
- `/learn` (+ `/learn/technologies/[techSlug]`, `/learn/frameworks/[fwId]`, `/learn/frameworks/[fwId]/interview`, `/learn/lessons/[lessonId]`)
- `/roadmap`
- `/chat` (AI Teacher)
- `/progress`
- `/review` (spaced-repetition queue)
- `/search`
- `/mock-interview`
- `/contribute`
- `/admin` (+ `/admin/technologies/[techId]`, `/admin/frameworks/[fwId]`, `/admin/content/[contentId]`, `/admin/contributions`)

The frontend API base URL comes from `process.env.NEXT_PUBLIC_API_URL` in
`src/shared/api/api-client.ts`, defaulting to `http://localhost:8000/api/v1` when unset.

## Environment Variables

Root `.env.example` is the source of truth for Docker Compose:

```bash
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgrespassword_change_me
POSTGRES_DB=praxis924
DATABASE_URL=postgresql+psycopg://postgres:postgrespassword_change_me@db:5432/praxis924
REDIS_URL=redis://redis:6379/0
ENV=development
SECRET_KEY=generate_a_secure_random_key_here
# Generation provider, chosen by priority Groq -> NVIDIA -> Gemini -> HF (embeddings always use HF)
GROQ_API_KEY=your_groq_api_key_here
GEMINI_API_KEY=your_gemini_api_key_here
HF_TOKEN=your_hugging_face_token_here
# Seeded admin (auto-created on startup) + optional content-pool seed dir
ADMIN_EMAIL=admin@example.com
ADMIN_PASSWORD=change_me_strong_password
SEED_POOL_DIR=
# Frontend
NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
```

See the root `.env.example` for the full list (model names, `ADMIN_FULL_NAME`, etc.).

## Dependencies

Backend dependencies are managed in `backend/pyproject.toml` and locked in `backend/uv.lock`.

Frontend dependencies are managed in `frontend/package.json`.

## Near-Term Implementation Priorities

Done since the original draft:

- ~~Move frontend API base URL to `NEXT_PUBLIC_API_URL`.~~ Done (`api-client.ts` reads `process.env.NEXT_PUBLIC_API_URL`).
- ~~Add Alembic migration setup.~~ Done — Alembic is configured with `0001_baseline` + `0002_onboarding_fields`; *altering* tables now goes through migrations (new tables still use `create_all`).

Remaining:

1. Add `/api/v1/auth/refresh` or remove frontend refresh retry logic until it exists.
2. Split roadmap JSON storage into normalized roadmap and task tables.
3. Add dedicated services/repositories for roadmap persistence and chat orchestration.
4. Add frontend tests or end-to-end smoke tests for auth, chat, and roadmap workflows.
