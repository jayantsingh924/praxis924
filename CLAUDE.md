# CLAUDE.md — Praxis924

Guidance for Claude Code (and developers) working in this repo. Read this first.

## 📍 Canonical work tracker — keep it current
**[`docs/project-plan.md`](docs/project-plan.md) is the single source of truth for what is done,
what is next, and what is left — from the start through beta and into the future.** It holds the
phase model, the ordered **Road to Beta** gates (Content Hierarchy V2 → AI quality gate + taxonomy →
v2 curriculum → **security & production hardening** → beta checklist), and a dedicated
**Security & Hardening tracker** (§4) for the big incomplete items (monitoring, backups, rate
limiting, secrets, auth-token storage). §5 is the **architecture & platform readiness matrix** —
one row per layer (frontend, API, DB/storage, auth, hosting, IaC, CI/CD, RLS, rate limiting,
caching/CDN, scaling, error tracking, availability/recovery, testing, cost, compliance) so a whole
layer can't go missing just because no gate happened to name it.

**Maintenance rule — do this, it is not optional:** whenever you **start** or **finish** a tracked
item, flip its checkbox (`[ ]`→`[~]`→`[x]`) and update its status in `docs/project-plan.md` **in the
same session, before ending**, and bump its "Last reconciled" date. If a gate's scope changes, edit
the gate. The plan links out to detail (`backlog.md`, `plans/`, OpenSpec changes) rather than
duplicating it — track *state and sequence* there, put deep design in the linked docs.

## What this is
**Praxis924** — an AI-powered skill-practice / learning platform. Admins build a structured
**syllabus** (Technology → Domain → Framework → Lessons) and the system **AI-generates** each lesson
(4 sections + a review loop + exercises), optionally **grounded** in an uploaded dataset via
RAG. Learners browse published lessons, practice interactive exercises, get an AI-graded
coding challenge, ask **Lucy** (an AI Teacher chat that grounds itself in a lesson when opened from
one), run **mock interviews**, and have their
**progress** tracked. The curriculum is also a portable **content pool** (export/import a
git-friendly folder of Markdown + quiz YAML) so it can be shared and grown across instances.

Proprietary software © 2026 Jayant Singh <jayantsingh924@gmail.com>. See [LICENSE](LICENSE).

## Stack
- **Backend:** FastAPI (Python ≥ 3.14), SQLAlchemy, Pydantic, PostgreSQL + **pgvector**,
  **DBOS** (durable workflows for generation, backed by Postgres — not Redis), Redis (LLM
  response cache, see `docs/decisions/0007-redis-llm-response-cache.md`). Package manager: **uv**.
- **Frontend:** Next.js 15 (App Router), React 19, TypeScript, Tailwind, Zustand, Axios, react-markdown.
- **AI:** generation via LLM provider (priority **Groq → NVIDIA → Gemini → Hugging Face**); embeddings via HF.
- **Infra:** Docker Compose (db / redis / backend / frontend).

## Run it (Docker is the source of truth)
```bash
cp .env.example .env        # then fill keys (see .env section below)
docker compose up -d --build
# Frontend  http://localhost:3000   |  API http://localhost:8000   |  Swagger /docs
docker compose logs -f backend      # live logs
docker compose down                 # stop (keep data)   |   down -v = reset DB
```
Backend deps changed (pyproject) → rebuild backend image picks them up (`up -d --build backend`).
Frontend dep/code changed → `up -d --build frontend` (runs `next build`, type-checks).

**Login creds** (seeded admin + a demo learner) live in `.env` / `CLAUDE.local.md`.
Admins are auto-seeded on startup from `ADMIN_EMAIL`/`ADMIN_PASSWORD` and redirect to `/admin`.

### Local dev iteration mode (native, no rebuild loop)
Docker is still the source of truth for anything shipped/tested end-to-end (see warning above),
but rebuilding the backend/frontend image on every code change is slow, so **day-to-day dev runs
backend/frontend natively on the host**, with only `db`+`redis` in Docker:
```bash
docker compose up -d db redis          # keep these two in Docker
docker compose stop backend frontend   # free ports 8000/3000 if their containers are running

cd backend && uv run uvicorn app.main:app --reload --port 8000    # hot-reloads on save
cd frontend && npm run dev                                        # next dev, port 3000
```
This requires `backend/.env` (git-ignored, not `.env.example`) with `DATABASE_URL` /
`DBOS_SYSTEM_DATABASE_URL` / `REDIS_URL` hostnames pointed at `localhost` instead of the
container names `db`/`redis` (root `.env` uses `db`/`redis` since that's what the compose network
resolves), and `frontend/.env.local` with `NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1`.
**If you're a Claude Code session in this repo:** before running `docker compose up -d --build
backend frontend` to "start the app", check `docker compose ps` — if backend/frontend containers
are already stopped and something's listening on 8000/3000 natively, native dev is in progress;
don't silently switch it back to Docker (bringing the containers up will port-conflict with the
native processes, or silently shadow them). Ask/confirm before changing which mode is active.
To go back to the full Docker stack: stop the native processes (Ctrl-C, or free the ports) then
`docker compose up -d --build`.

## Repo layout
```
backend/app/
  api/v1/        auth, users, chat (Lucy), messaging (DMs — REST + the /ws WebSocket),
                 notifications, social, roadmap, interview, progress, admin (content mgmt),
                 content (learner-facing: lessons, challenge, grade)
  core/          config, database, security, exceptions, seed, dbos_instance, utils
  models/        user, chat, chat_audit_log, content (Technology/Domain/Framework/ContentItem/LessonSection/
                 Exercise/DataSource/ContentChunk/GenerationRun + enums), progress
                 (LessonProgress, ExerciseAttempt), messaging (Conversation/
                 ConversationParticipant/Message), notification, follow, engagement, activity
  repositories/  user_repository, content_repository, progress_repository
  schemas/       pydantic IO models
  services/      llm_service (providers + stream_chat), lucy_service (AI Teacher chat),
                 embeddings (HF), datasource_service (RAG),
                 content_generation (syllabus + sections/exercises + fill_lesson_gaps),
                 generation_workflow (DBOS durable per-lesson pipeline), content_ingestion,
                 pool_service (content-pool export/import),
                 messaging_service + ws_manager (async WebSocket fan-out) + messaging_events
                 (sync Redis pub/sub backplane) — direct messaging
  scripts/       export_pool, import_pool, validate_pool, ingest_python_topics
  migrations/    Alembic env + versions (0001_baseline)
  tests/         pytest (+ live-stack integration, marker: integration)
frontend/src/
  app/(dashboard)/   learner shell: dashboard, learn/* (library + timeline + lesson viewer),
                     journey (the two-fold Journey page — story + explorer; `/roadmap`
                     redirects here, ADR 0031 Am.3 R1), chat (AI Teacher), messages (DM inbox; threads open in the
                     floating ChatDock mounted app-wide), progress
  app/admin/         admin console: technologies → domain tree (drag-drop) → frameworks →
                     content/[id] (generate, fill-gaps), Export/Import pool
  app/admin/_components/  DomainBreadcrumb, DomainPicker (shared across admin surfaces)
  services/          api-client, auth-service, admin-service, content-service, progress-service,
                     roadmap-service, chat-service, stream (SSE)
  components/         markdown renderer, badges
  store/             zustand auth store (token + role)
content_pool/        shareable curriculum (Markdown + quiz YAML) — see docs/features/content-pool.md
docs/                product/eng docs: architecture/ (incl. ai-system.md, codebase-report.md)
                     decisions/ product/ features/ plans/ ops/ + project-status.md, backlog.md
                     — see docs/README.md. Only README/CLAUDE/CHANGELOG stay at repo root.
.github/workflows/   ci.yml (backend tests + frontend build) + deploy.yml (SSH CD to EC2, CI-gated)
openspec/            OpenSpec spec-driven workflow (specs/ source-of-truth + changes/) — see below
```

## Deploy & infra (production)
Prod = one Ubuntu EC2 running the **same** Docker Compose stack behind host-level Nginx +
Let's Encrypt (`docs/plans/aws-ec2-deployment-plan.md`). Three layers — don't confuse them:
- **Infra** (EC2, Elastic IP, security group) is provisioned **manually via the AWS console**
  today, per `docs/plans/aws-ec2-deployment-plan.md`. `infra/terraform/` **does exist** but is an
  **unapplied skeleton** — it has never been run, holds no state, and does NOT manage the live
  box; it exists so a *fresh* AWS account can be stood up with `terraform apply` (e.g. when the
  free tier expires). So any change to the *running* box is still a manual, unassisted console
  operation with no `terraform plan` diff to review first. Don't `terraform import` the live box
  without reading `infra/terraform/README.md` — the module has known drift from prod and a bad
  post-import plan can destroy data.
- **App deploy (CD)** → `.github/workflows/deploy.yml`: after **CI** (`ci.yml`) is green on
  `main`, SSHes to the box, `git reset --hard origin/main`, `docker compose up -d --build`,
  health-checks. Needs repo secrets `DEPLOY_{HOST,USER,SSH_KEY,PATH}` (+ optional `DEPLOY_PORT`).
  Test once via **Actions → Deploy → Run workflow** before trusting auto-deploy.
  **CD is gated on the BRANCH, not on what changed** — `ci.yml` triggers on any
  `push: branches: [main]`, and Deploy runs on its `workflow_run`. So a **docs-only commit
  pushed to `main` redeploys production and recreates the containers**, exactly like a code
  change. This caught us on 2026-07-18: an ADR push during the Stage 2 observation window
  restarted prod and reset the window's baseline. If you are deliberately watching a release
  soak, hold *every* commit — including docs — and push them as a batch afterwards.
  **Tags are the exception:** `ci.yml` has no `tags:` trigger, so `git push origin <tag>` starts
  no workflow and ships nothing. Tagging a milestone mid-window is safe.
- **Host config** (Nginx, TLS) → NOT in containers. Canonical Nginx config is committed at
  `docs/ops/nginx/praxis924.conf`; certbot owns the TLS block on the box.
- **Nginx `/api` trailing-slash trap:** `proxy_pass http://127.0.0.1:8000;` — **no trailing
  slash**. A trailing slash rewrites `/api/v1/*` → `/v1/*` and every API call 404s (this caused
  the `/learn` "Not Found" outage). It lives on the host (`/etc/nginx/sites-available/praxis924`),
  so a server rebuild can silently reintroduce it — re-copy the committed file.

### ⚠️ Don't nuke prod / lose data (read before destructive ops)
The DB (learner progress + generated lessons) is the crown jewels. Stop and think before:
- **`docker compose down -v` and the `db-reset` skill DROP volumes = wipe the DB** — dev-only,
  NEVER on the server.
- **CD runs `git reset --hard origin/main` on the box** → the server dir must be a real git
  clone whose `origin` is the GitHub repo; **never hand-edit tracked files on the server**
  (they get blown away). `.env` and data volumes are git-ignored, so they survive.
- **No Terraform safety net protects prod.** `infra/terraform/` exists but was never applied, so
  its `prevent_destroy` guards protect nothing today — every console action is unguarded.
- **The DB is on the ROOT volume — there is NO separate data EBS.** (Audited 2026-07-15;
  `docs/ops/ec2-server-inventory.md` §4. An earlier version of this file claimed otherwise.)
  Postgres lives in the `praxis924_pgdata` Docker volume on the single 50 GiB root disk, so
  **losing the root volume or the instance = losing the database**, and there are **no scheduled
  backups** (inventory §10, issue #1 — the scripts exist, nothing runs them). Treat the instance
  itself as load-bearing and double-check every console action against it.
- **This local working dir is NOT a git repo.** Real changes ship via the GitHub repo → server;
  commit on the machine that holds the git checkout — edits here don't deploy by themselves.
- **Never commit** `.env`, `*.tfstate`, or real `*.tfvars` (all git-ignored). Rotate leaked keys.

### Moving to a new machine / fresh prod
1. Get the code into the GitHub repo on `main` (this folder isn't git-tracked — copy + commit there).
2. Set the `DEPLOY_*` repo secrets.
3. Make the server dir a git clone of that repo (`origin` set, pull access) with a real `.env` present.
4. Provision fresh infra by following `docs/plans/aws-ec2-deployment-plan.md` step by step
   (manual AWS console setup — no IaC exists yet to automate this).
5. Smoke-test with **Actions → Deploy → Run workflow** before relying on push-to-deploy.

## Core domain model
**`Technology → Domain → Framework → ContentItem (a "lesson")`** (V2, [ADR 0011](docs/decisions/0011-content-v2-domain-hierarchy.md)).

> 🧭 **Before placing/moving ANY content in the hierarchy (new framework, path, or reorg),
> read [`docs/architecture/canonical-product-decisions.md`](docs/architecture/canonical-product-decisions.md).**
> It is the FROZEN, top-down information architecture — do not derive or justify hierarchy from
> the current DB state; a flat/wrong layout is an *implementation gap* → migration plan, not a
> model change. Key frozen facts, so they are never re-pattern-matched: a **Technology is a
> language/platform only** (Python, JavaScript, .NET) — a **library/framework is NEVER a
> Technology**. React/Next.js/React Native are **Frameworks** under **JavaScript ▸ Frontend
> Development**; FastAPI/ASP.NET Core under **Web Development**. The current schema has only 4
> levels and cannot represent the 5-level model exactly — a **known gap, not a mapping to
> invent**: today a library is *stored* in a leaf `Domain` and a path in a `Framework` row as a
> temporary storage workaround (React is still conceptually a Framework), pending a future schema
> change. Never invent conceptual equivalences to bridge it. Gaps tracked in
> [`docs/plans/hierarchy-canonical-migration-plan.md`](docs/plans/hierarchy-canonical-migration-plan.md).

**A Technology does NOT own Frameworks — a Domain does.** `Framework.technology_id` was
dropped by the contract migration; a framework reaches its technology via
`framework.domain.technology`. `FrameworkOut` still exposes `technology_id` /
`technology_name` / `domain_name`, but they are **derived** fields populated by
`FrameworkOut.from_framework()` — use `domain_id` for anything structural.

**Domain** is a self-referencing tree (`parent_domain_id` NULL = top level), denormalizing
`technology_id` on every node (safe: a domain never changes technology). A domain is a
**branch or a leaf, never both** (design D9): one holding learning paths cannot take
sub-domains, and vice versa. That rule is enforced in the repository *and* mirrored in the
admin UI everywhere a path can be placed — tree buttons, drag targets, and the create
picker — so it is a system invariant, not a UI nicety. Business identity is the slug path,
never the UUID.

The only technology-scoped framework surface that remains is the **admin transitional read**
(`GET /admin/technologies/{id}/frameworks`), which resolves *through* Domain. The learner
`/content/technologies/{slug}/frameworks` flat list is **removed** (2026-07-26) — it skipped the
Domain tier and is exactly the shape that rendered FastAPI and Fundamentals as siblings; every
learner surface reads the Learner Projection endpoints. Creating a
learning path is domain-scoped only (`POST /admin/domains/{id}/frameworks`); the legacy
technology-scoped create route still exists server-side but **has no frontend callers** and
is slated for removal in the next backend window.

A lesson has:
- **LessonSection** ×4: `main_explanation`, `practical_explanation`, `key_principles`, `summary`
  (each carries an AI review `score` + improvement `rounds`).
- **Exercise** ×10, planned dynamically (`exercise_planner`), **`mcq` only** today — `fill_blank`
  and `calculation` stay in the enum for pre-existing rows but are never planned for new lessons.
  Each carries a **`slot_key`** (`<type>.<variant>.<ordinal>`, e.g. `mcq.std.03`) which is its
  **business identity** — see the exercise-identity note below and
  [ADR 0010](docs/decisions/0010-exercise-identity-slot-key-vs-uuid.md).
- **generation_status**: `pending → generating → generated | failed`; **status**: `draft → published`.
- **DataSource** + **ContentChunk** (per framework): uploaded dataset, chunked + embedded
  (pgvector) for RAG grounding. A `DataSource` is one of TWO kinds — `upload` (admin-uploaded
  JSON, the original and the default) or `research` (a licensed, version-pinned Research Pack built
  by `research_workflow.py`) — and both feed the same `content_chunks` table and the same
  retrieval path. **GenerationRun** tracks each DBOS generation attempt; **ResearchRun** tracks
  each pack build, and its counters are the two signals research rollout is gated on (gate
  effectiveness and storage footprint).
- **Progress** (per learner): **LessonProgress** (completion + challenge-passed) and
  **ExerciseAttempt** (per submission) drive the Dashboard/Progress stats and timeline checkmarks.

### ⚠️ Exercise identity — regeneration must never destroy learner history
Regeneration used to `DELETE` a lesson's exercises and re-insert them with fresh UUIDs, and
`exercise_attempts.exercise_id` was `ON DELETE CASCADE` — so **regenerating a lesson silently wiped
every learner's attempt history for it**. Two rules now prevent that, and both are load-bearing:

- **`exercise_attempts.exercise_id` is `nullable` + `ON DELETE SET NULL`.** An attempt is a
  historical record and outlives the content it was answered against. **Any query over
  `exercise_attempts` must tolerate `exercise_id IS NULL`** — an inner join silently drops orphans
  and understates accuracy. `/admin/analytics` exposes the orphan count so a jump is visible.
- **Persistence is an UPSERT on `(lesson_id, slot_key)`, never delete-then-insert.** Exercise rows
  keep their primary key across regeneration, so attempts stay attached. A slot that generates
  nothing valid keeps its existing exercise; `slot_key IS NULL` marks an admin-authored exercise
  that regeneration never touches.

**`Exercise.id` (UUID) is the *relational* identity; `slot_key` is the *business* identity.** New
code asking "is this the same exercise as before?" keys on `slot_key` — the UUID answers "which
row", never "which exercise". Because `slot_key` is derived from plan shape, **`target_count` (10)
and the capability list are a contract, not tuning knobs**: changing either re-keys every existing
exercise and needs a migration strategy. `test_exercise_identity_contract.py` fails the build if
they move. Full reasoning: [ADR 0010](docs/decisions/0010-exercise-identity-slot-key-vs-uuid.md).

## 🧠 Mentor OS is the COMMON intelligence layer — read before building any decision feature
**Owner direction, 2026-08-24 ([ADR 0033](docs/decisions/0033-mentor-os-is-the-common-intelligence-layer.md)).**
Mentor OS is progressively the central brain with access to the learner's relevant context
(goal, intent, skill graph, evidence, mastery, content availability, history, diagnosis,
progress). Major decisions flow **through** it: `Onboarding → Goal understanding → Skill
interpretation → Content/Journey → Diagnostic → Mastery → Mission → Intervention`.

**Ask this before writing any new intelligence/decision feature:**
> **"Does this make Mentor OS more intelligent/common, or am I accidentally creating another
> independent mini-brain?"**

Prefer the first. **If the second seems genuinely necessary, STOP and flag it before
implementing** — that is a deliberate, out-loud decision, never something discovered later in
a diff.

- **NOT one giant LLM call.** Deterministic engines, policies, graphs and mastery calculations
  stay separate modules — Mentor OS *coordinates* them, it does not absorb their code.
- **Specialised components are capabilities, not rival brains.** JD extraction answers "what
  does this document say?"; Mentor OS answers "given everything known about this learner, what
  should happen next?" — e.g. `JD → extraction capability → canonical interpretation → Mentor
  OS decision → Goal → Journey`.
- **🚫 NOT a rewrite trigger.** Goal Engine, Journey Authority, Diagnostic, Content Coverage and
  existing Mentor OS contracts stand **as shipped** unless a *concrete demonstrated conflict*
  appears. "The direction says centralise" is not a conflict. Also still binding:
  `docs/architecture/subsystems/mentor-os.md` — *v1 COMPLETE, evolution only, no redesign
  without a demonstrated limitation.*
- **Phase 2 (later, NOT NOW):** Mentor OS becomes an extractable service/API/SDK for other
  apps. **Do not build the external service abstraction now** — the only present obligation is
  keeping contracts/boundaries future-safe so extraction stays possible.
- **Debugging corollary:** when a specialised capability returns a wrong result, **root-cause it
  first**. A bad extraction is usually a bug in the extractor/prompt/grounding — not evidence
  that it belongs inside Mentor OS. Re-homing a broken component relocates the bug and adds
  coupling.

## Key flows
- **Syllabus:** `POST /admin/frameworks/{id}/syllabus` → LLM designs an ordered basics→advanced
  outline → creates lesson drafts. `POST .../generate-all` bulk-generates content.
- **Lesson generation** (`generation_workflow.py`, DBOS): build grounded `source` (retrieve top-K
  chunks if the framework has a dataset, else the lesson's raw_content) → generate 4 sections, each
  with a **review loop** (score < 7 → improve, max 2 rounds) → generate exercises → persist +
  citations → status `generated`. Raises `LLMUnavailableError` (leaves lesson re-runnable) when the
  provider is down/quota'd.
- **RAG grounding** (`datasource_service.py`): chunk dataset (alpaca-aware) → embed via HF →
  store in pgvector. Retrieval = vector (cosine) search, with keyword (`ILIKE`) then first-N fallback.
- **Research-Augmented Generation** (`research_workflow.py`, `research_service.py`,
  `research_providers.py`, `source_registry.py`) — Phase 1, **`RESEARCH_ENABLED` defaults to
  false**. Builds a licensed, version-pinned **Research Pack** from official docs /
  permissively-licensed official GitHub / RFCs so a path with no uploaded dataset stops being
  grounded in a ~200-character `raw_content` seed. Spec:
  `openspec/changes/research-augmented-generation/`. The rules below are load-bearing — read them
  before touching grounding:
  - **TWO source kinds, one table.** A pack is a `DataSource` with `kind = "research"`; an
    admin upload is `kind = "upload"` (the default, and what every pre-existing row backfilled to).
    Both write into `content_chunks` and are read by the SAME `retrieve_chunks()` — there is
    deliberately **no second retrieval path**. A pack is not its own table because
    `ContentChunk.data_source_id` is `NOT NULL` + `CASCADE`, so it needs that parent anyway, and
    `DataSource` already carries the status lifecycle, `chunk_count`, `embedded` and cascade delete.
  - **🚫 NEVER inject a pack into a prompt as a blob.** The same source is re-sent in every
    section prompt *and* every exercise prompt (~40–50 LLM calls per lesson at ~12k TPM on the free
    tier), which is why `MAX_SOURCE_CHARS = 3000` is a contract and not a tuning knob. Instead each
    consumer retrieves its OWN evidence: a section queries on its label + instructions (Practical
    Example biased to `code`/`example`), each exercise slot queries on its own objective, and each
    result is capped independently. Raising the cap or concatenating the pack re-creates the exact
    problem this design exists to avoid.
  - **`LessonCitation.score` means RAW COSINE SIMILARITY, 0..1 — never overload it.** The
    trust-weighted blend lives in `composite_rank`, a separate column. The two are not comparable
    across runs, and writing a blended value into `score` would silently destroy the
    interpretability of every citation row already stored. `method` gains `research` alongside
    `vector`/`keyword`/`fallback` so the citation UI cannot mislabel a trust-ranked hit.
  - **Ranking is deterministic; the LLM never arbitrates a source conflict.** Weights live in
    `source_registry.py` (semantic + trust + version match + objective match). Conflicts resolve by
    trust tier alone. A chunk with **no** `trust_tier` (an admin upload) is treated as
    official-docs-tier, not as untrusted — the operator chose that content deliberately.
  - **Fail open, always.** Missing / disabled / stale / not-yet-`ready` pack, or a retrieval error
    ⇒ fall back to the existing dataset-or-`raw_content` path. Research is an enhancement, never a
    dependency: a research failure must not set `generation_status = failed`.
  - **Only `ready` research packs are readable.** `_excluded_source_ids` filters out disabled
    sources *and* non-`ready` research packs, because the workflow writes chunks incrementally and
    flips the pack to `ready` only at the end — without that filter a lesson generated mid-build is
    grounded in a partial corpus. Scoped to `kind = "research"` on purpose; extending it to uploads
    would change their behaviour and could silently drop grounding for a framework whose old
    indexing job died after writing chunks.
  - **No LLM anywhere in research.** Normalisation is deterministic (fenced code, headings,
    admonitions, API signatures are all recoverable by pattern). That is what makes the fetch step
    safe to **retry** and keeps research at zero generation quota. If typing ever needs a model it
    must become its own step with `retries_allowed=False`.
  - **DBOS steps return ids/URLs/counts — never fetched payloads.** DBOS checkpoints return values
    into Postgres, so returning a page would park megabytes per run next to learner data on the
    50 GiB root volume. Fetch → normalise → chunk → embed → store therefore all happen inside ONE
    step, and that step is idempotent (deletes its own source's chunks first) because a crash
    before the checkpoint re-runs it.
  - **⚠️ `@DBOS.step()` defaults to `retries_allowed=False`.** The research network steps opt in
    explicitly. Bare `@DBOS.step()` on a fetch gives it no retries at all, and the default is
    invisible unless you know it.
  - **Licence policy is unconditional, and `unknown` = forbidden.** GPL/AGPL (copyleft) and
    CC BY-SA (share-alike) are rejected even if listed in `RESEARCH_ALLOWED_LICENSES` — that env var
    can only *narrow* the registry's permitted set, never widen it. Leave it **blank** unless you
    mean to restrict: naming only the code licences silently rejects every documentation source
    (PSF-2.0, RFC, CC-BY-4.0 fall outside the intersection), which reads as "research found
    nothing" rather than as a config error. **YouTube and Stack Overflow are excluded permanently**
    at the registry level — ToS, and share-alike respectively — and no config can re-admit them.
  - **🎛️ THREE tiers decide whether research runs, and ONLY `research_control.py` may read
    either switch.** `settings.RESEARCH_ENABLED` is an **operator kill switch that can only ever
    force OFF** — it is NOT the on-switch. The product on/off is a **DB-backed admin setting**
    (`platform_settings.research_enabled`, toggled at **Admin → Settings**); per-Learning-Path
    control stays the pack's `is_disabled`. Precedence: env false ⇒ `kill_switch`, nothing can
    re-enable; env true ⇒ the DB setting decides; then a `ready`, non-disabled pack must exist.
    Same "config may narrow, never widen" rule as `RESEARCH_ALLOWED_LICENSES`.
    - Call `research_state(db)` / `research_state_for_framework(db, fw_id)`. **An AST guard test
      (`test_research_control_single_reader.py`) fails the build if any other module reads
      `settings.RESEARCH_ENABLED`** — it was read at FIVE sites, and the one that mattered was
      `datasource_service._excluded_source_ids` (retrieval, not anything named "research"),
      which is why the kill switch shipped broken in Phase 1.
    - The resolver returns a **reason** (`kill_switch` / `platform_disabled` / `no_pack` /
      `pack_disabled` / `pack_not_ready`), not a bare boolean, and **never raises** — a
      control-plane failure resolves to inactive rather than failing generation for the 24 of 25
      paths that use no research. It is resolved **once per run**, never inside the ~40–50-call
      section/slot loops.
    - **`RESEARCH_ENABLED` defaults to `true`** (2026-08-12) in `core/config.py`,
      `docker-compose.yml` and `.env.example` — because it is the KILL SWITCH, not the on-switch.
      Set it to `false` only to shut the subsystem down during an incident. ⚠️ compose must use
      `${RESEARCH_ENABLED:-true}`: a `:-false` there silently overrides the app default and makes
      the admin toggle permanently inert inside the container. The flip is **inert by design** —
      the DB setting ships `false`, so a fresh deploy resolves `platform_disabled`.
  - **A lesson has TWO generate actions and the choice is explicit.** `ContentItem.use_research`
    is **tri-state**: `undefined`/omitted keeps the stored preference, `true` = research,
    `false` = standard. Both UI buttons send an explicit value — a plain "Generate" must send
    `false`, or a lesson previously generated with research silently uses research again. And
    never pass a React handler directly (`onClick={generate}`): the MouseEvent lands in the
    `useResearch` parameter and is truthy. Research requested with no usable pack is **refused
    with a coded 409** (`ResearchUnavailableError`), never silently downgraded to a standard
    draft that looks research-grounded.
    - **The refusal must exist on EVERY door, and the code carries the RESOLVER'S REASON.** It was
      enforced on `generate-batch` but not on single-lesson `generate` until G8 (2026-08-13): that
      endpoint returned **202**, produced a plain standard lesson, and left `use_research = true` —
      a lesson claiming a grounding it never had. Codes are `RESEARCH_NO_PACK` /
      `RESEARCH_PACK_DISABLED` / `RESEARCH_PACK_NOT_READY` / `RESEARCH_PLATFORM_DISABLED` /
      `RESEARCH_KILL_SWITCH`, never a flat one — a client must branch, since `no_pack` points at
      building one while `kill_switch` is unfixable from the console.
    - **Refuse BEFORE the atomic `generating` claim**, or a refused request pins the lesson at
      `generation_status = generating` with no run to clear it (a lesson was found stuck exactly
      that way), and lands after `_persist_research_choice`, recording a choice never honoured.
    - **Only an EXPLICIT `true` is refused.** An omitted flag means "keep the stored preference"
      and must **fail open** — a pack since disabled or gone stale may not break a re-run, because
      research is an enhancement, never a dependency.
  - **Bulk research generation** (`POST /admin/content/generate-batch`) enqueues **one durable
    run per lesson**, so each lesson retrieves its own evidence and persists its own citations —
    measured 13 vs 18 chunks on two lessons of one batch. It makes **zero external provider
    calls**: Tavily/Jina run only at pack BUILD time, so a 20-lesson batch costs the same
    external quota as a 1-lesson batch. A lesson that can't be enqueued is reported in
    `skipped`, never silently dropped.
  - **A path with no pack is UN-CONFIGURED, not broken — and the fix is one click.** Building a
    pack is an explicit per-path action (**Grounding & authoring → 1 · Official documentation
    research → Build research**); nothing builds one automatically, because that is the only step
    that spends Tavily/Jina quota. Diagnosed 2026-08-13 after "0 sources" + "Research grounding is
    not available yet" was read as a broken feature: the flow worked, nobody had run it.
    - **A thin pack is normal and the run counters explain it.** Python Basics admitted **2 of 24**
      discovered sources (15 pre-gate rejected, 7 on licence) → 6 chunks, against FastAPI's 51.
      A genuinely thin corpus and an over-strict rejection rule look identical from outside, so
      never read a small pack as "research doesn't help" without reading
      `sources_discovered` / `pre_gate_rejected` / `license_rejected` / `sources_admitted`.
    - The slide-over is grouped by **purpose**: *Grounding* (documentation research · your course
      materials) vs *Authoring* (plan with AI · add by hand). Don't reintroduce the word
      "sources" as a section title — it made research and uploads look like two flavours of one
      thing, which is what hid the Build action.
  - **🚫 DRAFT-FIRST COVERS SOURCES TOO — all FOUR persistence steps check
    `lesson_is_published()`.** "AI can never overwrite published work" (owner, 2026-08-06) was
    enforced in `_persist_sections_step` / `_persist_exercises_step` but NOT in
    `_ground_source_step` / `_append_citations_step`, so on a published lesson generation parked the
    prose in a draft and wrote the citations **live**. Citations are **learner-facing**
    (`ContentLearnerOut.citations`, via the `ContentItem.citations` relationship), so the Sources
    list started attributing research docs to prose nobody could read yet — and `/provenance` said
    `RESEARCH GROUNDED` for content that was not live (G7, fixed 2026-08-13). Citations now ride the
    draft: `LessonRevision.citations` is **nullable on purpose** — `NULL` = "not recorded" (every
    pre-G7 row) so a restore leaves live sources alone, `[]` = "explicitly none" and clears them.
    A `NOT NULL DEFAULT '[]'` would make restoring any old snapshot silently erase a lesson's
    sources. The guard test asserts the branch **per step**; its old total-count form fired on the
    fix itself, because a count can't tell "deleted" from "spread".
  - **To check whether a lesson was ACTUALLY research-grounded, read
    `GET /admin/content/{id}/provenance`** (surfaced in the admin lesson page as a
    `🧠 RESEARCH GROUNDED` badge + Grounding panel). Do NOT infer it from the lesson prose or from
    "Regenerate produced a new draft" — that looks identical either way, which is why the endpoint
    exists. `mode` is decided by the lesson's **own** citations (`method="research"`), never by the
    global flag or by the framework merely owning a pack: a ready pack can exist and still not have
    grounded a given lesson. NB `lesson_citations` are **replaced wholesale per generation run**, so
    regenerating with research off will legitimately flip a lesson back to `standard`.
  - **Phase 2 — how evidence reaches the prompts** (`research-grounded-generation-quality`). Four
    rules, all of them load-bearing:
    - **Research instructions are CONDITIONAL on evidence being present.** `generate_section` /
      `improve_section` / `generate_exercises` are shared with seed-grounded generation, and **24
      of 25 Learning Paths have no pack**. `_evidence_block` / `_version_block` render `""` when
      their flag is off, so the no-evidence prompt stays **byte-identical**. Assert BOTH
      directions when you touch them — a conditional tested only in the harmless direction is how
      it silently stops applying to everyone.
    - **Evidence reaches the prompt as TYPED, labelled units** (`_assemble_evidence`), not a
      joined blob: `[CODE]`, `[WARNING]`, `[API]`, … The 3000-char cap counts the labels and drops
      **whole units** — never truncate mid-block, or the model gets half a code sample. Untyped
      chunks (admin uploads have no `evidence_type`) render unlabelled.
    - **`pinned_version` is passed but must never be *claimed*.** The block says "be consistent
      with this version", never "mention the version". Measured: `0.115` appears in **0 of that
      pack's 51 chunks** — the version is pack metadata, not evidence text — so correct behaviour
      is to state no version at all. A lesson asserting a version its evidence never mentioned
      manufactures a checkable claim out of nothing.
    - **MCQ anchoring is a DETERMINISTIC validator, not a prompt request** — and the mechanism
      matters. Blacklisting recall *shapes* was evaded on the first real run (the model rewrote
      "is used to" as "must be inherited to"). What works is an **information-content** rule: an
      anchor must be a token the lesson title/topic does **not** already supply, so a question
      built only from `FastAPI`/`Pydantic`/`BaseModel` in a lesson called *Request Bodies with
      Pydantic* is answerable from the title and gets rejected however it is phrased. Two
      corollaries: the gate is a **preference across retries, never a veto** (it starved a slot
      3/3 in testing — an empty slot is worse for a learner than a mediocre valid question, so a
      base-valid item is kept as fallback and logged), and `evidence_anchor_candidates()` names
      the available anchors **in the prompt** using the same extraction the gate checks against —
      the model cannot anchor on a detail it was never shown a list of.
- **Publish → learner:** `/learn` browses published lessons; the lesson viewer (`/learn/lessons/[id]`)
  is a single-column **focused reading view** (collapsible chapter rail) rendering the 4 markdown
  sections with Sources inline, plus a per-framework timeline roadmap. Interactive **Practice / Code**
  live in a separate `/practice/[lessonId]` workspace (login-gated) — they are not tabs in the viewer.
- **Fill gaps** (`POST /admin/content/{id}/fill-gaps`, `content_generation.fill_lesson_gaps`):
  token-frugal regenerate — generates ONLY missing/empty sections + missing exercise kinds; 0 LLM
  calls when complete; filters out fallback placeholders so an outage never persists junk.
- **Lucy, the AI Teacher chat** (`api/v1/chat.py`, `services/lucy_service.py` — the single entry
  point every caller uses). One turn = persist user msg → `select_style` → resolve grounding →
  run the **LangGraph** turn → safety guardrail → persist AI msg + audit row. See
  `openspec/changes/archive/*upgrade-lucy-agentic` for the full design and its rationale.
  - **Transport is AG-UI, NOT raw SSE** (`ag-ui-protocol`; client `frontend/src/services/agui-stream.ts`).
    Typed events: `RUN_STARTED`, `TEXT_MESSAGE_START/CONTENT/END`, `CUSTOM`, `RUN_FINISHED`,
    `RUN_ERROR`. The old `data: {"t": token}` + `[DONE]` shape is **retired** — don't reintroduce it.
    `services/stream.ts` still exists but is ONLY for explain-code (`markdown.tsx`), which the backend
    still serves in the old shape via `content.py`'s `_sse`.
  - **Errors are coded, and the client branches on the code.** A daily-limit refusal is an HTTP **429**
    with `{"code": "lucy_daily_limit_exceeded"}` (refused *before* the run starts, so there is no
    stream to put an event on); a mid-run provider death is a `RUN_ERROR` with
    `lucy_provider_unavailable`. Keep them distinct: before this, `stream.ts` discarded `res.status` and
    quota exhaustion — the most common failure here — rendered identically to a crash.
  - **Grounding**: `ChatSession.lesson_id` (set via `/chat?lesson_id=...`) folds that lesson's sections
    into the system prompt, capped at `_LUCY_MAX_CONTEXT_CHARS` (~3000). With **no** explicit scope,
    the learner's current lesson is inferred from `LessonProgress`. Anything explicit always wins.
  - **Citations are backend-derived and PERSISTED** (`ChatMessage.references`, JSONB). The model is
    never asked to cite — LLM-authored citations hallucinate, and the grounding prompt tells Lucy not
    to mention the context at all. They must be persisted: the client reloads the session from the DB
    after every turn, so stream-only citations vanish the instant the reply lands.
    NB technologies are addressed by **slug** (`/learn/technologies/{slug}`), lessons/frameworks by id.
  - **Bounded history**: the replayed transcript is capped by **token budget, not message count**
    (`LUCY_HISTORY_TOKEN_BUDGET`) — one long code paste blows a count-based cap. Overflow collapses
    into `ChatSession.history_summary`, written **once per overflow and reused verbatim**: regenerating
    it per turn would change the prompt every turn and make every `llm_service` cache lookup miss.
    A summariser failure falls back to replaying verbatim, never to amnesia.
  - **Daily limits** (`services/lucy_usage.py`): per-learner, per-UTC-day counter in Redis
    (`LUCY_DAILY_TURN_LIMIT`), enforced *before* any LLM call. **FAIL-OPEN** — the counter is a cache,
    not a system of record; Redis down ⇒ the turn is allowed. Failing closed would turn a Redis blip
    into a total Lucy outage to enforce a soft quota.
  - **Style** (`select_style`, pure fn, no LLM call). ONE precedence chain:
    stress → session `style_hint` → topper opt-in → learning phase → `experience_level` → default.
    Learning phase is inferred from `learning_track` + progress and fires on only two strong signals
    (brand-new to a track, or demonstrably proficient); anything weaker returns None on purpose.
  - **Safety** is deliberately lightweight and marker-based, never a second LLM call (that would double
    the quota cost of every message): `[[OFF_TOPIC]]` → a redirect carrying no crisis language;
    self-harm/harassment/cheat markers → their own fallbacks. Every turn hits `chat_audit_log`.
  - **The dead LangChain tutor is gone** (`tutor_chain.py`, `lc_setup.py`, `lesson-tutor.tsx`). It was
    unreferenced dead code long before it was deleted, while this file and `docs/project-status.md`
    disagreed about whether it was live. Lucy owns lesson-anchored tutoring.
- **Direct messaging** (`services/messaging_service.py`, `api/v1/messaging.py`): real-time 1-on-1
  **and** group DMs between users who **mutually follow** (both directions in `user_follows`).
  History/CRUD is REST; live delivery (new message, typing, read receipt, presence) is over a
  **WebSocket** (`/api/v1/messaging/ws`, JWT via `?token=`) — the platform's first WS channel. Fan-out
  uses a **Redis pub/sub backplane** (`messaging_events.py` = sync publish + room presence;
  `ws_manager.py` = async subscriber that pushes to locally-connected sockets), so a recipient on a
  different worker still gets events; a message is always persisted even if live fan-out is down. Unread
  counts + read receipts come from `conversation_participants.last_read_at`; typing/presence are
  ephemeral (never stored). Frontend: `/messages` is the inbox; threads open in a **floating ChatDock**
  (`components/chat-dock.tsx`) mounted in the dashboard **and** admin layouts so it survives navigation
  and owns the single app-wide socket. Direct messages deliberately do **NOT** create general
  notifications — an unread DM is surfaced only by the messaging surface (unread badge + live toast).
- **Notifications** (`api/v1/notifications.py`) are the **general** center (follows, achievements, …),
  separate from messages: paginated (latest + "load more" via a `created_at` cursor), per-item
  dismiss + clear-all, read tracking, and a boot-time retention purge of read+old rows. Rendered in
  the header bell; messages have their own header badge (`MessagesNavBadge`).
- **Mock interview** (`POST /interview/turn`): stateless — client replays the transcript; after N
  answers the LLM scores it `/100`. **Progress** (`/api/v1/progress/*`): mark complete, record
  exercise attempts, summary (completion %, accuracy, streak).
- **Content pool** (`pool_service.py`, `docs/features/content-pool.md`): export published lessons to a
  DevPedia-compatible folder/zip (Markdown + quiz YAML) and import them back (idempotent). Admin
  Export/Import buttons, CLIs (`app.scripts.{export,import,validate}_pool`), opt-in `SEED_POOL_DIR`.

## LLM / AI providers (`services/llm_service.py`)
- One `LLMService` singleton. Provider chosen at startup by priority: **Groq** (`GROQ_API_KEY`) →
  **Gemini** (`GEMINI_API_KEY`) → **HF** (`HF_TOKEN`). All chat routes through `_chat()`.
- **Embeddings always use HF** (`embeddings.py`, model `EMBED_MODEL`, dim `EMBED_DIM=384`) —
  independent of the generation provider.
- Without any key → deterministic placeholder content (dev fallback).
- Everything (generation, AI Teacher chat, interview, grading) routes through `LLMService._chat`,
  which fails over across providers — there is no separate non-failover LLM path anymore (the old
  standalone lesson-tutor LangChain singleton was removed; see the Lucy note above).
- **🚫 Native LangChain provider classes are BANNED outside `llm_service.py`, and CI enforces it.**
  LangChain/LangGraph code reaches the LLM ONLY through `services/llm_runnable.py`
  (`LLMServiceRunnable`), which wraps `LLMService`. `test_llm_runnable.py` fails the build (AST check)
  if any module imports `ChatGroq` / `ChatGoogleGenerativeAI` / `HuggingFaceEndpoint`.
  **Why:** the deleted `core/lc_setup.py` did `if settings.GROQ_API_KEY: return ChatGroq(...)` — binding
  ONE provider at build time and silently discarding everything `_chat()` does per *call*: the
  Groq → NVIDIA → Gemini → HF failover, provider cooldowns, the Redis response cache, Groq's mandatory
  `User-Agent` (Cloudflare 403s without it), and the no-key placeholder. That regression is why the
  LangChain tutor became a liability, and nothing tested for it. Don't re-add them; don't "just use
  `with_fallbacks()`" either — that re-implements the failover chain in a second place and drifts.
- **The four providers do NOT share a tool-calling API** (Groq/NVIDIA are OpenAI-shaped, Gemini has its
  own function-calling types, HF varies by model) and `_chat` fails over *between* them. So Lucy's
  tools are **marker + JSON**, not native tool-calls: the model emits `[[TOOL]]{"tool":…,"args":…}`,
  which works identically on all four and keeps failover intact. This is also the house pattern —
  `review_lesson`, `classify_technology` and `generate_syllabus` all prompt strict JSON and parse with
  `_safe_json_dict`.

## Lucy's LangGraph runtime (`services/lucy_graph.py`, `services/lucy_tools.py`)
- The graph exists for exactly ONE reason: **call a tool → observe → decide again**. Everything else
  Lucy does is a straight line and gains nothing from a graph. If tools and the 7-step protocol ever
  get descoped, delete the graph rather than defend it.
- **One LLM call, not two.** Lucy either answers OR emits the tool marker — there is no separate
  "decide which tool" call, because that would double the quota cost of *every* message. A no-tool
  answer costs 1 call; a one-tool answer costs 2. `LUCY_MAX_LLM_CALLS_PER_TURN` is a **hard stop**:
  one tool-happy turn can otherwise burn a free tier's minute quota and take chat down for everyone.
- **Streaming vs tools:** a tool request arrives as *text*. The marker is always at the START, so
  `stream_turn` buffers only the marker's length before deciding — real streaming survives the common
  no-tool case, and **the marker must never reach the learner** (there are tests for exactly this,
  including the budget-exhausted path, which leaked it once).
- **NO checkpointer, deliberately.** It would add a fourth store of learner conversation content
  outside `export_lucy_data` / `delete_lucy_data` — a GDPR regression dressed up as a feature. The
  graph is request-scoped; conversation state lives in Postgres and is read at turn start.
- **Tools (4, all read-only):** `search_curriculum`, `recent_mistakes`, `find_practice_exercise`,
  `current_progress`. The learner is bound into a **closure, never a tool argument** — the model picks
  tool args, so a `user_id` param would turn prompt injection into cross-learner data access. Tool
  *results* are fenced too (`fence_untrusted`): `recent_mistakes` replays the learner's own past
  answers, which is the same attacker-controlled input the system-prompt fence exists for.
- **7-step error correction** (`build_error_correction_instruction`): acknowledge → name → explain →
  correct → anchor → connect to past errors → offer practice. Steps 1-5 always apply; 6-7 are skipped
  **silently** when the tools return nothing. A fabricated "pattern" or invented exercise is far worse
  than a shorter reply.

## Gotchas / conventions (READ before changing things)
- **Schema changes — hybrid (create_all + Alembic).** New *tables* are still auto-created by
  `Base.metadata.create_all` on startup (just define the model and import it in `main.py` — no
  migration or reset needed). But *altering* existing tables (add/drop column, change an enum)
  is NOT done by create_all → use **Alembic** for those:

  > ⚠️ **Never let both own the same table.** CD starts the backend *before* it runs migrations, so
  > `create_all` wins the race and creates any new table first. A migration that then does an
  > unconditional `op.create_table` on it dies with `DuplicateTable` and **fails the whole deploy —
  > after the new code is already live**. That is how the 2026-07-19 Stage 3 deploy broke: the
  > revisions table existed, the *second* migration (a real `ALTER` that create_all cannot do) never
  > ran, and production sat with new code writing a column the DB did not have. Attempts 500'd until
  > it was stamped and finished by hand. If you write a migration for a NEW table anyway, guard it:
  > `if sa.inspect(op.get_bind()).has_table("x"): return`.
  >
  > **And declare DB-level defaults on the model, not only in the migration.** `default=` is
  > Python-side: `create_all` produces a column with no DB default while the migration produces one
  > *with* a default, so the two paths silently build different schemas from the same model. Use
  > `server_default=` on the column too. This was found by diffing the production table against a
  > migration-built one — nothing else would have surfaced it.
  `docker compose exec backend alembic revision --autogenerate -m "what changed"` then
  `docker compose exec backend alembic upgrade head`. Existing DBs are stamped at `0001_baseline`
  (`alembic stamp head` once). Config: `backend/alembic.ini`, env: `backend/migrations/env.py`
  (uses the app engine + `Base.metadata`). This replaces the old "reset the DB for any schema change" rule.
  **If a DB is unstamped or its stamp doesn't match its real schema** (`alembic upgrade head`
  crashing with `DuplicateColumn`/`UndefinedTable` instead of a clean no-op), don't guess — see
  `docs/ops/sre-troubleshooting-playbook.md`, Play 5 for the stamp-vs-migrate recovery procedure.
  CI (`ci.yml`) and CD (`deploy.yml`) both guard against this: CI's migration-drift check
  (`scripts/check_migration_drift.sh`) fails a PR if a model changed without a matching
  migration; CD's pre-flight (`app/scripts/preflight_migration_check.py`) aborts before running
  migrations against an unstamped production database instead of crashing mid-deploy.
- **pgvector**: db image is `pgvector/pgvector:pg16`; the `vector` extension is created in
  `main.py` lifespan before `create_all`. The embedding column dim is fixed at `settings.EMBED_DIM`.
- **Real-time transports — THREE now, don't confuse them.** (1) *AG-UI over SSE*
  (`services/agui-stream.ts`) — one-way, typed events, used for **Lucy**. (2) *Plain ad-hoc SSE*
  (`services/stream.ts`, `{"t": token}`) — one-way, untyped, now used **only** for explain-code in
  `markdown.tsx`; it is NOT Lucy's transport any more, and a 429 through it is indistinguishable from a
  crash (it discards `res.status`) — migrate it when its backend moves off `content.py`'s `_sse`.
  (3) *WebSocket* (`/api/v1/messaging/ws`) is the two-way channel for direct
  messaging, with a **Redis pub/sub backplane** (`messaging_events.py` sync-publish + `ws_manager.py`
  async-subscribe) so events fan out across workers. **Prod nginx needs a WS `location` block**
  (`Upgrade`/`Connection` headers) — it's committed in `docs/ops/nginx/praxis924.conf`; a host rebuild
  can drop it (same class as the `/api` trailing-slash trap). **Dev caveat:** the Next dev server does
  NOT proxy the WS upgrade, so `messagingWsUrl` points the browser straight at the backend `:8000` in
  dev (keyed on `NODE_ENV`); prod is same-origin behind nginx.
- **Logging is structured and correlated — use the logger, don't reconfigure it.** `core/logging_config.py`
  owns logging: `configure_logging()` runs FIRST in `main.py` (before any app import can emit), every
  record carries a `RequestId` (+ `UserId` once authenticated), and setting **`SEQ_URL`** ships CLEF to a
  **Seq** server. Unset = console-only, i.e. the pre-Seq behaviour. Don't call `logging.basicConfig`
  anywhere — it's a no-op once handlers exist, so it fails silently rather than loudly. Log with
  `%s` args (`logger.info("Generated %s", lesson_id)`), never f-strings: the args become Seq
  *properties* and the message becomes a *template*, which is what lets Seq group identical events.
  Anything in `extra={...}` becomes a property too, and a key that looks like a credential
  (`api_key`/`password`/`token`/…) is redacted — logs outlive the request and sit on a server for the
  whole retention window. Seq runs behind a compose **profile** (`--profile observability`) and is
  **not enabled in prod**: it writes to disk, and prod's Postgres shares the single 50 GiB root
  volume, so it needs a retention policy first. Full runbook: `docs/ops/seq-structured-logging.md`.
  - **Seq auth is TWO switches and they are FIRSTRUN-only.** `SEQ_ADMIN_PASSWORD_HASH` protects
    *reading*; `SEQ_REQUIRE_INGESTION_AUTH` protects *writing* (Seq's own default is off, so a
    password alone still lets anyone forge/flood events). Both apply only while initialising an
    **empty** volume and are silently ignored afterwards — fixing it later means the UI or
    `down -v` (which deletes stored logs). The backend's key should be **Ingest-only**: such a key
    gets 403 on reads, so leaking it can't expose logs. A wrong key = one rate-limited
    `[seq] log shipping failed … 401` on stderr and dropped logs; the app never blocks.
    ⚠️ On Windows, generating the hash by piping from **PowerShell corrupts it** (re-encoding) and
    the mismatch only shows up later as "Invalid username or password" — use Git Bash, or
    `docker run --rm --entrypoint sh datalust/seq:2024.3 -c "printf '%s' 'pw' | /bin/seqentry config hash"`.
  - **`core/middleware.py` is raw ASGI, NOT `BaseHTTPMiddleware` — that is load-bearing.**
    `BaseHTTPMiddleware` buffers streaming bodies and doesn't handle `websocket` scopes, so switching to
    it breaks **Lucy's SSE streaming** and the messaging WS. Two more rules inside it: the access line
    must be emitted *inside* the request context (emitting it after the contextvar reset silently
    stripped `RequestId` from the one record you actually search for — unit tests all still passed,
    only a live Seq caught it), and the **query string is never logged** (the messaging WS
    authenticates via `?token=`).
- **Timestamps are timezone-aware.** DateTime columns use `DateTime(timezone=True)` with
  `server_default=func.now()`; in app code use **`datetime.now(timezone.utc)`**, never the deprecated
  naive `datetime.utcnow()` — comparing/subtracting a naive value against a DB-read aware value raises
  `TypeError` (this caused a `/activity/heartbeat` 500). The broader schema-standardization
  (enums→strings, JSON→JSONB, naming) is tracked in `openspec/changes/standardize-db-schema` +
  `docs/backlog.md`.
- **🚦 RUNTIME SANITY CHECK — mandatory BEFORE diagnosing any UI behaviour** (owner rule,
  2026-08-08, after a day where TWO root-cause reports turned out to be artefacts of the test
  environment rather than defects). Until these two pass, **UI behaviour is not evidence**:
  1. **Serving process** — is the browser hitting the build you think it is? Several worktrees
     run their own `next dev` on this machine, and a native server bound to `0.0.0.0:3000`
     BEATS Docker's `127.0.0.1:3000` publish. Check the port's owner (`netstat -ano | grep
     :3000` → `Get-CimInstance Win32_Process` to see WHICH worktree it came from) and fetch a
     served chunk to confirm it contains your change. A container that holds the right file
     proves nothing if something else answers the port.
  2. **API reachability FROM THAT ORIGIN** — `BACKEND_CORS_ORIGINS` allows only
     `localhost:3000` / `127.0.0.1:3000`. A frontend on any other port gets every XHR blocked
     by CORS, which looks exactly like "the feature does nothing": requests fail, `.then`
     never runs, state stays null, and the UI renders its honest fallback. Verify with
     `curl -H "Origin: http://127.0.0.1:<port>" -I http://127.0.0.1:8000/api/v1/...` before
     concluding anything.
  **Never terminate a process without checking which worktree owns it** — killing another
  session's dev server and running `git checkout --` on a file that turned out to be theirs
  both happened on 2026-08-08. In a shared checkout, run `git status` over the WHOLE tree and
  confirm a modified file is yours before any destructive git command.
- **⚠️ `docker compose up -d --build <svc>` can report success and still run the OLD code.**
  Seen twice on 2026-08-07, on both services. The command printed `Container ... Started` and
  the container was `healthy`, but the image had not been rebuilt — the API kept returning
  pre-change responses (`checkpoint = {}` from a field that existed in the source), and on the
  frontend a failed `next build` left the previous container serving happily. **A started,
  healthy container is NOT proof the code shipped.** Two habits:
  - Build and start as SEPARATE steps: `docker compose build <svc>` (watch it actually build),
    then `docker compose up -d --no-deps <svc>`. `--no-deps` also stops a sibling being
    recreated — rebuilding `backend` removed the running `frontend` container once.
  - **Prove it, don't trust it:** `docker compose exec -T <svc> sh -c "grep -c '<new string>'
    <file>"` for the backend, or grep the served bundle for the frontend (see
    `docs/ops/testing-policy.md`). Cheap, and it has caught a false "deployed" three times.
  - NB for the frontend: strings built from template literals (`` `${n} lessons` ``) never
    appear contiguously in the bundle — grep for a literal that survives minification, or
    compare the chunk byte-for-byte against the local build.
- **Run the backend via Docker (or `uv run`), never bare `uvicorn`.** Deps live in the `uv` venv /
  the Docker image, not system Python — bare `uvicorn` fails with `ModuleNotFoundError: bcrypt`. The
  native `uv run uvicorn` backend can also hang at `DBOS.launch()` in some local envs; **Docker is the
  reliable path** (DBOS runs in-process, its durable state in the `db` container's `*_dbos_sys`
  database — it is NOT a separate service/container). Frontend on `localhost` talks directly to
  `localhost:8000`.
- **Token/quota limits are the usual failure, not bugs.** Free tiers run out (HF 402, Gemini 429
  `limit:0`, Groq 429 TPM). The grounded `source` is capped (`MAX_SOURCE_CHARS`, ~3000) because it's
  re-sent in every prompt and blows tokens-per-minute. Groq sits behind Cloudflare → its calls send a
  `User-Agent` header (else HTTP 403 "error code 1010").
- **Secrets** live only in `.env` (git-ignored via `.env*`). Never commit keys. Rotate if exposed.
- **`NEXT_PUBLIC_SITE_URL` is a build ARG, not a runtime env — same trap as `NEXT_PUBLIC_API_URL`.**
  Every SEO surface (`metadataBase`, canonicals, OG image URLs, `robots.ts`, `sitemap.ts`, JSON-LD)
  reads it via `frontend/src/lib/site.ts`. `NEXT_PUBLIC_*` is inlined at **build** time, so setting it
  only at runtime leaves the bundle on the `http://localhost:3000` default — and `robots.ts` treats any
  non-https/localhost origin as non-production and emits `Disallow: /`, i.e. **an image built without it
  silently de-indexes the whole site**. Crucially, **prod does NOT build on the box** — CD only `pull`s
  from GHCR, so the value that matters is the `build-args` on ci.yml's *Build and Push Frontend Image*
  step, fed by the **`NEXT_PUBLIC_SITE_URL` repo variable** (Settings → Secrets and variables → Actions →
  Variables). Putting it in the server's `.env` does nothing. CI hard-fails if it's unset or non-https,
  and CD warns if the deployed image still serves `Disallow: /`. The `docker-compose.yml` → `Dockerfile`
  ARG chain only covers local/self-built images.
- **`sitemap.ts` must stay `force-dynamic`.** It fetches the catalogue from the API, which is NOT
  reachable from the Docker build network — prerendering it bakes in the empty fallback (static routes,
  zero lessons) and serves that until the first ISR revalidation. Don't "optimise" it back to static.
- **Landing/legal/contact pages are server components on purpose.** `app/page.tsx` holds `metadata` +
  JSON-LD and delegates interactivity to `app/_components/landing-page.tsx` — a `"use client"` page can
  export neither, and crawlers never run client JS, so structured data must be in the initial HTML.
  FAQ copy lives in `app/_components/landing-faqs.ts` so the accordion and the `FAQPage` JSON-LD can't
  drift (mismatched structured data is a manual-action risk).
- **Public contact form** (`api/v1/contact.py`, `/contact`): unauthenticated, so it persists the row
  first and treats email as best-effort. Honeypot + per-IP/per-email rate limits + duplicate suppression
  all return the **same success body** — a distinguishable rejection is a free oracle for bots. Contact
  text is attacker-controlled and `email_service._render_html` interpolates raw, so it's HTML-escaped at
  the call site; the ack email deliberately never echoes the submitted message (anyone can type a
  stranger's address into a public form).
- **Backend conventions:** thin routers → `services/` for logic, `repositories/` for DB access;
  custom exceptions in `core/exceptions.py` (e.g. `ResourceNotFoundError`, `AuthorizationError`);
  admin routes guarded by `require_admin` (role on `User`). New models must be imported in
  `main.py` so `create_all` sees them.
- **Frontend conventions:** relative imports (a `@/*`→`src/*` alias exists but isn't used);
  client components for anything interactive; API via `services/*-service.ts` using `apiClient`
  (injects JWT; base is env-driven `NEXT_PUBLIC_API_URL`, default `http://localhost:8000/api/v1`).
  Streaming endpoints use `services/stream.ts` (fetch + SSE), not axios. Match the dark-theme Tailwind tokens.
- **UI & responsive conventions (READ before building any panel/modal/toolbar).** These are the
  bug-classes that kept regressing every feature — don't reintroduce them:
  - **Overlays: reuse the primitives, don't hand-roll.** A right-side drawer → `components/ui/side-panel.tsx`
    (`<SidePanel>`); a centered dialog → `components/ui/modal.tsx` (`<Modal>`). Both bake in the correct
    skeleton (see next point) + Escape-to-close + backdrop scroll-lock + **a `createPortal` to `document.body`**.
    That portal is load-bearing: a `position:fixed` overlay is positioned relative to the nearest ancestor
    with a `transform`/`filter`/`backdrop-filter` (those establish a containing block for fixed descendants),
    not the viewport — and triggers frequently live inside a `backdrop-blur` sticky bar, which made a
    hand-rolled fixed drawer peek from a corner instead of covering the screen. Hand-building a `fixed inset-0`
    overlay from raw Tailwind is how the same layout bug got shipped ~17 times. `follow-list-modal.tsx`
    and `instagram-share.tsx` predate the primitives and are already correct — leave them; new overlays use
    the primitives.
  - **Any `flex-col` container that scrolls needs `min-h-0` on the scrolling child.** A flex child defaults
    to `min-height:auto`, so it demands its full content height and overflows the parent instead of
    scrolling — which pushes a sticky footer (e.g. a drawer's compose box / a modal's Submit button) off
    the bottom of the screen. Pattern: header `shrink-0`, body `flex-1 min-h-0 overflow-y-auto`, footer
    `shrink-0`. (This exact miss broke the notes drawer.)
  - **Centered modals need `max-h-[90vh]` + an internal-scroll body**, or a tall modal (or one with the
    mobile keyboard open) hides its action buttons below the fold.
  - **No fixed heights without a responsive variant.** `h-[520px]` etc. must be `h-[400px] sm:h-[520px]`
    or similar — a desktop-sized fixed block wastes a phone screen or clips content.
  - **`position:fixed` floating elements must clear the mobile bottom nav** (`layout.tsx` renders a
    `fixed bottom-0 h-16` bar on `md:hidden`): offset them `bottom-24 md:bottom-6` or move the control into
    the page's top action bar instead of floating it.
  - **Dense toolbars/rows need `flex-wrap` or `overflow-x-auto`**, and long-label buttons should hide their
    text under `sm` (`<span className="hidden sm:inline">`) — otherwise the row overflows a 375–414px phone.
  - **iOS input auto-zoom is neutralized globally** — `globals.css` forces `font-size: 16px !important` on
    `input/select/textarea` below 640px, because iOS Safari zooms the whole page (and stays zoomed) when
    focusing any field under 16px, and most fields here are `text-sm`. Don't remove that rule, and don't
    "fix" a mobile input's size per-component — the global rule already wins over Tailwind text-* utilities.
  - **Auth state (`useAuthStore`) is read from localStorage synchronously**, so anything that branches on
    `user`/`token` in a layout must gate the first render behind a `mounted` flag (set in `useEffect`) or it
    hydration-mismatches (React #418) — server renders as guest, client's first paint sees the real user.
  - **Verifying "the build passes" is not verifying responsiveness.** `next build` type-checks (the
    `typescript.ignoreBuildErrors` gate is now ON — a red `tsc` fails the build) but says nothing about
    layout. For anything visual, actually reason through a 375px width, or drive the running app.
- **File headers:** source files carry the proprietary copyright header — keep it on new files.
- This is **not a git repo by default** in dev. Don't run git unless asked.
- **One initiative → one git worktree → one branch → one running session.** Binding (owner,
  2026-08-02). Two long-running sessions must never share one checkout — the failure mode is
  not "two sessions", it is *two sessions, one checkout*. Real cost, one day: three workstreams
  interleaved on a single branch, so approved and unreviewed work became inseparable and the
  release had to be reconstructed commit-by-commit; the backend image kept reverting to
  `git_commit: "unknown"` because the other session rebuilt without `GIT_COMMIT`, silently
  invalidating acceptance runs; and `HEAD` moved *during* a smoke test.
  - `git worktree add -b <branch> <path> main` is the tool, and it is cheap. Refs and objects
    live in the shared `.git`, so the branch survives even if the worktree directory is deleted.
  - **Never** `git checkout` another branch in a tree another session is using, and never take
    its running stack down. Both destroy work — it has happened here.
  - Only shared-environment steps (the Docker stack, ports 3000/8000, merging into the main
    checkout) actually block on the other session. Branch construction, typecheck and tests do
    not — do those in a worktree while waiting.
  - On Windows, junction `node_modules`/`.venv` into the worktree (`cmd //c mklink //J`) to test
    without reinstalling. **Remove them with `rmdir`, never `rm -rf`** — `rm -rf` follows the
    link and deletes the real directory — and remove them before `docker build`, because
    `.dockerignore`'s `.venv/` pattern does NOT match a junction and it lands in the image.
  - A parallel stack needs three things you must set up deliberately, or its failures will look
    like product bugs: free ports (verify — two servers can bind the same port on different
    interfaces), its own CORS origin (`BACKEND_CORS_ORIGINS` defaults to `:3000` and compose only
    forwards variables it enumerates), and its own rate-limit keys (a different Docker network
    means a different client IP, so `auth:register:<ip>` differs).

## ⚖️ How much to verify — READ BEFORE RUNNING ANYTHING EXPENSIVE
**[`docs/ops/testing-policy.md`](docs/ops/testing-policy.md) is BINDING** (owner ruling,
2026-08-02). One line: **edit fast → verify narrow → freeze wide → merge everything.**
*Do not run release-grade validation for edit-loop changes.*

The failure it exists to stop: running the full backend suite + the full Playwright matrix +
a Docker rebuild after **every** commit on a UI or copy change. That is the same signal
re-derived at 20× the cost, and it makes the machine unusable while it runs. Foundation arcs
(Journey Authority, Onboarding) earned full validation — small work does not inherit it.

- **L0 edit loop (10–30s):** `tsc --noEmit` / `py_compile` / the ONE affected test file.
  Never a Docker rebuild, never Playwright, never the full suite.
- **L1 slice (2–5 min):** the affected test files. Choose by blast radius, not by habit — a
  dashboard change does not run onboarding. **No e2e here:** the acceptance specs gate on
  `EXPECTED_GIT_COMMIT` matching `/health`, and a natively-run backend reports `"unknown"`,
  so they refuse to run against anything but a rebuilt, versioned stack.
- **L2 freeze (10–20 min):** full pytest + `npm run test:e2e:full` + rebuild. **Once.**
- **L3 merge:** everything; CI enforces it anyway.

**Rebuild Docker only** for dependency / migration / Dockerfile / env / build-config changes —
or when the owner is about to verify visually. For the edit loop run the frontend natively
(`npm run dev`, hot reload) with only `db`+`redis` in Docker. And a restarted container is
**not** proof the new code shipped: grep the served bundle (policy doc has the command).

## Verify a backend change quickly
```bash
cd backend && python -m py_compile app/<file>.py     # fast syntax check (no deps needed)
cd backend && uv run pytest app/tests/test_<affected>.py -q   # L0: the affected file only
cd backend && uv run pytest -q                        # L2 ONLY — full suite, at a freeze
docker compose up -d --build backend && docker compose logs --tail=30 backend   # L2/verify only
```

> ⚠️ **A mass failure right after a model change is almost always a STALE `backend/test.db`,
> not your code.** The suite runs on a **file-based** SQLite DB that persists between runs, and
> `Base.metadata.create_all` only ever CREATES tables — it never ALTERs one. So the moment you
> add a column to an existing model, every insert against that table fails on a database built
> before it, and the run collapses into hundreds of unrelated-looking errors while the same
> tests pass one file at a time. Fix: `rm -f backend/test.db` and re-run. This cost two
> confusing "did I break everything?" investigations on 2026-08-20/21 (595 and 447 failures,
> both green immediately after deleting the file).
>
> A concurrent run in the same checkout produces the SAME symptom, so check both: `test.db`'s
> mtime moving while you are not running anything means another session is using it (see the
> one-worktree-per-initiative rule above). Passing in isolation + failing in the full suite is
> the signature of either cause, never of a real regression in the file you just touched.

## Useful project commands & docs
- Slash commands in `.claude/commands/` (rebuild, logs, db-reset, verify-generation).
- Product/engineering docs in `docs/` — see `docs/README.md` for the index. Layout:
  `architecture/` (system + database + API design, folder structure), `decisions/` (ADRs — one
  file per significant technical decision, numbered), `product/` (PRD, SRS, user stories, roadmap),
  `features/` (per-feature specs, e.g. content pool), `plans/` (active/point-in-time implementation
  plans, e.g. AWS EC2 deployment), `ops/` (runbooks: production deployment, SRE playbook, DB
  migration notes, committed Nginx config). Changelog in `CHANGELOG.md`.

## Spec-driven changes (OpenSpec)
This repo is initialized with **OpenSpec** — agree on *what* to build before writing code.
- **CLI** (`openspec ...`, in a terminal): `openspec list` (active changes), `openspec view`
  (dashboard), `openspec validate <change>`, `openspec show <change>`.
- **Chat** (`/opsx:...`, in the assistant): `/opsx:explore` (think it through), `/opsx:propose
  "<idea>"` (draft proposal + delta specs + design + tasks), `/opsx:apply` (implement tasks),
  `/opsx:sync` / `/opsx:archive` (merge delta specs into `openspec/specs/`, file the change away).
- Layout: `openspec/specs/<domain>/spec.md` = source of truth; `openspec/changes/<name>/`
  = one folder per proposed change (proposal.md, design.md, tasks.md, delta specs). Archived
  changes move to `openspec/changes/archive/`. Config in `openspec/config.yaml` (profile: core).
