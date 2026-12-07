/*
 * Praxis924 — Build journal.
 * Every feature and architecture chapter as a static blog post, dated from the
 * real git history (day one = 2026-07-04). One source of truth for the /blog
 * timeline, the post detail pages, and the Instagram-carousel share.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */

import blogArticles from "./blog-articles.json"

/** The shape the Instagram-carousel generator consumes. */
export type ShareItem = {
  id: string
  kind: "feature" | "section"
  badge: string
  topic?: string
  title: string
  summary: string
  points: string[]
  /** Richer, share-specific talking points (6–9). Feeds the Instagram carousel
   * when present; falls back to `points`. Keeps the on-page recap concise while
   * the shareable post carries more substance. */
  carousel?: string[]
  cta?: string
}

export type BlogSection = { h: string; p: string[] }

/** A full blog post — a ShareItem enriched with a date and a readable body. */
export type BlogPost = ShareItem & {
  /** URL slug — same as id. */
  slug: string
  /** ISO date the feature shipped (from git history). Drives ordering. */
  date: string
  /** Human label, e.g. "Jul 10, 2026". */
  dateLabel: string
  category: string
  readMins: number
  /** Short fallback body — shown when a full `article` hasn't been written yet. */
  body: BlogSection[]
  /** Full tutorial-depth article in Markdown. When present, it replaces `body`
   * on the detail page. Feature posts read as how-to guides; architecture posts
   * as build deep-dives. */
  article?: string
}

/* Raw posts in rough chronological order; sorted newest-first on export. */
const POSTS: BlogPost[] = [
  /* ── Day one: the foundation (2026-07-04) ─────────────────────── */
  {
    id: "arch-stack",
    kind: "section",
    slug: "arch-stack",
    date: "2026-07-04",
    dateLabel: "Jul 4, 2026",
    category: "Architecture",
    readMins: 3,
    badge: "ARCHITECTURE",
    topic: "Stack",
    title: "The Tech Stack",
    summary: "A modern, boring-in-the-best-way stack chosen for durability and clarity, not novelty.",
    points: [
      "FastAPI · SQLAlchemy · PostgreSQL + pgvector · DBOS · Redis.",
      "Next.js 15 · React 19 · TypeScript · Tailwind · Zustand.",
      "Docker Compose everywhere; GitHub Actions ships it to EC2.",
    ],
    cta: "This is the ground everything else stands on.",
    body: [
      {
        h: "Backend",
        p: [
          "The API is FastAPI on Python, with SQLAlchemy over PostgreSQL. Postgres does double duty: the pgvector extension stores embedding vectors for retrieval, and DBOS uses the same server to run durable workflows. Redis caches LLM responses so repeated generations don't pay the same token cost twice.",
          "The choices are deliberately unexciting. Every piece is proven, well-documented, and easy to reason about at 2am when something breaks.",
        ],
      },
      {
        h: "Frontend & infra",
        p: [
          "The client is Next.js 15 with the App Router, React 19, TypeScript, and Tailwind, with Zustand holding the little client state that isn't server data.",
          "Everything runs in Docker Compose — the exact same four containers in development and production — so 'works on my machine' actually means something. GitHub Actions builds, tests, and ships it to a single EC2 host.",
        ],
      },
    ],
  },
  {
    id: "arch-glance",
    kind: "section",
    slug: "arch-glance",
    date: "2026-07-04",
    dateLabel: "Jul 4, 2026",
    category: "Architecture",
    readMins: 3,
    badge: "ARCHITECTURE",
    topic: "Overview",
    title: "The System at a Glance",
    summary: "Four containers, one Compose file: a Next.js client, a FastAPI backend, Postgres with pgvector, and Redis.",
    points: [
      "Browser → Next.js → FastAPI → Postgres (pgvector) + Redis.",
      "Long AI jobs run as durable DBOS workflows on the same Postgres.",
      "A crash mid-generation resumes from the last completed step.",
    ],
    cta: "Built to be understood, not just to run.",
    body: [
      {
        h: "The request path",
        p: [
          "A learner's browser talks to Next.js, which calls the FastAPI backend, which reads and writes Postgres and caches in Redis. That's the whole hot path — no message brokers, no microservice sprawl.",
        ],
      },
      {
        h: "The durable path",
        p: [
          "Lesson generation is slow and failure-prone, so it doesn't run inside a request. It runs as a DBOS workflow, checkpointed step by step against Postgres. If the server restarts mid-generation, the workflow resumes from the last completed step instead of starting over — and never leaves a half-written lesson behind.",
        ],
      },
    ],
  },
  {
    id: "arch-backend",
    kind: "section",
    slug: "arch-backend",
    date: "2026-07-04",
    dateLabel: "Jul 4, 2026",
    category: "Architecture",
    readMins: 3,
    badge: "ARCHITECTURE",
    topic: "Backend",
    title: "How the Backend Is Built",
    summary: "FastAPI with strict layering — thin routers, all logic in services, all database access through repositories.",
    points: [
      "Routers stay thin: parse, authorize, delegate.",
      "Services hold the brains; repositories own every DB query.",
      "Pydantic schemas validate every request and response.",
    ],
    body: [
      {
        h: "One direction of dependency",
        p: [
          "Routers do HTTP and nothing else: parse the request, check the role, hand off. All the real logic lives in services. All database access lives in repositories — the only layer allowed to touch a SQLAlchemy session.",
          "Keeping those boundaries strict is what lets the codebase grow without turning into spaghetti. You always know where a thing belongs.",
        ],
      },
      {
        h: "Validation at the edges",
        p: [
          "Pydantic schemas validate every request coming in and shape every response going out, decoupled from the database models. Custom exceptions map cleanly to HTTP status codes, so the API never leaks a stack trace.",
        ],
      },
    ],
  },
  {
    id: "ai-lesson-generation",
    kind: "feature",
    slug: "ai-lesson-generation",
    date: "2026-07-04",
    dateLabel: "Jul 4, 2026",
    category: "AI",
    readMins: 7,
    badge: "AI FEATURE",
    topic: "Core",
    title: "AI Lesson Generation",
    summary: "Every lesson is written and self-reviewed by AI before you ever see it — four sections plus interactive exercises.",
    points: [
      "Four sections: explanation, practical walkthrough, key principles, summary.",
      "A review loop scores each section — under 7 triggers an automatic rewrite.",
      "Runs as a durable workflow, so a crash resumes instead of restarting.",
    ],
    carousel: [
      "Everything is Technology → Framework → Lesson — the lesson is what the AI writes.",
      "Step 1: create a Technology, then a Framework to hold your lessons.",
      "Optional: attach a dataset to ground lessons in your own source, with citations.",
      "Generate the syllabus — the AI plans an ordered basics-to-advanced outline.",
      "Each lesson is 4 sections; every section is self-scored and rewritten if it's under 7/10.",
      "Exercises — MCQ, fill-in-the-blank, calculation — are generated automatically.",
      "Fill Gaps regenerates only what's missing — zero AI calls if it's already complete.",
      "It all runs as a durable workflow, so a crash resumes instead of starting over.",
      "Publish, and learners get the lesson, exercises, a coding challenge, and Lucy.",
    ],
    body: [
      {
        h: "Four sections, not one blob",
        p: [
          "A lesson isn't a wall of AI text. It's built as four distinct sections — a main explanation, a practical walkthrough, the key principles, and a summary — plus a set of exercises. The structure is fixed so every lesson reads consistently.",
        ],
      },
      {
        h: "The review loop",
        p: [
          "After each section is drafted, the AI scores its own work. Anything under a threshold gets sent back for an automatic rewrite, up to a couple of rounds. You never see the weak first draft — only the version that cleared the bar.",
          "The whole pipeline runs as a durable DBOS workflow, so an outage or restart resumes from the last finished step rather than regenerating everything.",
        ],
      },
    ],
    article: `
AI Lesson Generation is the heart of Praxis924 — it's how a bare topic becomes a finished, quality-checked lesson without you writing a word. This guide takes you all the way from an empty subject to a **published** lesson: four sections, interactive exercises, and — if you want it — grounding in your own dataset. Budget about ten minutes of clicking, plus generation time.

## What you'll need

- An **admin account**. Admins are seeded on startup and land on \`/admin\`.
- At least one LLM provider key in your \`.env\` — \`GROQ_API_KEY\`, \`GEMINI_API_KEY\`, or \`HF_TOKEN\`.
- The stack running (\`docker compose up -d\`).

> Note: With no provider key, generation still "works" but produces deterministic **placeholder** text. It's fine for a dry run and useless for anything you'll publish — set at least one key first.

## The mental model (30 seconds)

Everything in Praxis924 is organised as **Technology → Framework → Lesson**. A *Technology* is the broad subject (say, Python). A *Framework* is a track inside it (say, Async Python). A *Lesson* is a single unit — and the lesson is what the AI generates. Every lesson has four sections (main explanation, practical walkthrough, key principles, summary) plus a set of exercises. Hold that hierarchy in your head and the rest of this is just filling it in.

## Step 1 — Create a Technology

In the admin console, open **Technologies → New Technology** and give it a name and short description. This is just the container that groups related tracks — nothing generates here yet.

## Step 2 — Add a Framework

Open your new technology and create a **Framework** inside it. Set its learning level and display order so it sits in the right place on the learner's roadmap. Frameworks are where lessons live, and — importantly — where you attach a dataset if you want grounded content.

## Step 3 (optional, but this is the trust multiplier) — Ground it with your own data

By default the AI writes from its general training. If you want lessons grounded in *specific* material — your internal docs, a particular library version, a proprietary dataset — attach a **Data Source** to the framework and upload your text (plain or alpaca-style is fine).

Praxis924 chunks the file, embeds each chunk via Hugging Face, and stores the vectors in pgvector. During generation it retrieves the most relevant chunks by meaning and cites them in the lesson.

> Tip: Grounding is what turns "plausible AI text" into "answers from your actual source." Skip it for general topics; use it for anything proprietary or version-specific — it's the single biggest lever on trust.

## Step 4 — Design the syllabus

On the framework page, click **Generate Syllabus**. The model designs an ordered, basics-to-advanced outline and creates one **draft** lesson per topic. Nothing is written yet — these are empty placeholders with a title and a position in the sequence.

Read the outline before moving on. Delete drafts you don't want, reorder anything that's out of sequence. Five minutes here saves you regenerating content later.

## Step 5 — Generate a lesson

Open a draft and click **Generate** (or use **Generate All** on the framework to batch every draft at once). It's worth knowing exactly what happens, because it explains both the quality and the occasional failure:

1. **Build the grounded source** — the top-K dataset chunks if the framework has a data source, otherwise the lesson's own raw content.
2. **Write the four sections**, one at a time.
3. **Run the review loop** on each section — the AI scores its own draft, and anything below **7/10** is sent back for improvement, up to two rounds. You never see the weak first draft.
4. **Generate the exercises** — multiple-choice, fill-in-the-blank, and calculation.
5. **Persist everything** with citations and flip the status to \`generated\`.

The whole pipeline runs as a durable workflow, so if the server restarts mid-generation it resumes from the last finished step instead of starting over.

> Note: A lesson moves through \`pending\` → \`generating\` → \`generated\` (or \`failed\`). A \`failed\` lesson is always safe to re-run — it won't duplicate anything.

## Step 6 — Review, then fill any gaps

Read what came back. If a section is empty or an exercise type is missing — usually because a provider hit a quota partway through — click **Fill Gaps**. This regenerates *only* the missing pieces, and makes **zero** LLM calls if the lesson is already complete, so it's safe and cheap to click as many times as you like. It also strips out any placeholder text, so an outage can never quietly persist itself as real content.

## Step 7 — Publish

When you're happy, switch the lesson's status from \`draft\` to \`published\`. It now appears in \`/learn\` for every learner — the four sections, inline sources, exercises, an AI-graded coding challenge, and **Lucy** (the AI teacher) available alongside it.

## When generation fails — and it will, sometimes

Free-tier LLM quotas run out. These are the usual ones and how to clear them:

| Symptom | Cause | Fix |
| --- | --- | --- |
| HF 402 · Gemini 429 "limit:0" · Groq 429 TPM | Provider quota exhausted | Wait for the reset, or add another provider key — the system fails over Groq → Gemini → HF automatically |
| Lesson stuck on \`generating\` after a restart | Interrupted workflow | It resumes on boot; if it's truly stuck, just click Generate again |
| A section reads like filler | No provider key set | Add a key, then click **Fill Gaps** |

> Warning: The grounded source is deliberately capped (~3000 characters) because it's re-sent in *every* prompt. That cap protects your tokens-per-minute budget — bigger context is not better here.

## What you just built

One published lesson a learner can read, practice, get AI-graded on, and interrogate with Lucy — generated in minutes, quality-gated by the review loop, and grounded in your own data if you chose to attach it. Repeat Steps 4–7, or hit **Generate All**, and you've got an entire framework.

## Where to go next

- Batch a whole framework with **Generate All**.
- Attach a dataset and regenerate to watch grounding and citations kick in.
- Export the result to the portable **content pool** to version or share your curriculum.
`,
  },
  {
    id: "rag-grounding",
    kind: "feature",
    slug: "rag-grounding",
    date: "2026-07-04",
    dateLabel: "Jul 4, 2026",
    category: "AI",
    readMins: 3,
    badge: "AI FEATURE",
    topic: "Accuracy",
    title: "RAG Grounding",
    summary: "Attach a dataset to a framework and every lesson is grounded in your real source material, with citations.",
    points: [
      "Your dataset is chunked, embedded, and stored in a pgvector database.",
      "Lessons retrieve the most relevant chunks by cosine similarity.",
      "Grounded content cites its sources — no free-floating hallucinations.",
    ],
    body: [
      {
        h: "From raw dataset to searchable knowledge",
        p: [
          "Upload a dataset to a framework and it's chunked, embedded via Hugging Face, and stored as vectors in pgvector. That turns a pile of text into something the system can search by meaning, not just keywords.",
        ],
      },
      {
        h: "Retrieval with a safety net",
        p: [
          "When a lesson generates, it retrieves the most relevant chunks by cosine similarity and grounds its content in them, with citations. If vector search comes up short, it falls back to keyword search and then to the first chunks — so grounding degrades gracefully instead of failing.",
        ],
      },
    ],
  },
  {
    id: "mock-interview",
    kind: "feature",
    slug: "mock-interview",
    date: "2026-07-04",
    dateLabel: "Jul 4, 2026",
    category: "Practice",
    readMins: 2,
    badge: "AI FEATURE",
    topic: "Practice",
    title: "Mock Interviews",
    summary: "Run a full technical loop with an AI interviewer that adapts its follow-ups, then scores you /100 like a real debrief.",
    points: [
      "Adaptive follow-ups escalate pressure as you get comfortable.",
      "A structured /100 score at the end, broken down by signal.",
      "Reads exactly like a real interview debrief, not a quiz result.",
    ],
    body: [
      {
        h: "A conversation, not a quiz",
        p: [
          "The AI interviewer tracks the whole transcript and adapts. Answer well and the follow-ups get harder; hesitate and it probes the gap. It feels like a real loop because it responds to you, not to a fixed script.",
        ],
      },
      {
        h: "A debrief you can act on",
        p: [
          "At the end you get a structured score out of 100, broken down by signal — correctness, depth, communication, time management. That's the difference between 'you passed' and 'here's exactly where you were weak.'",
        ],
      },
    ],
  },
  {
    id: "syllabus-browse",
    kind: "feature",
    slug: "syllabus-browse",
    date: "2026-07-04",
    dateLabel: "Jul 4, 2026",
    category: "Learning",
    readMins: 2,
    badge: "CORE",
    topic: "Learn",
    title: "Structured Syllabus",
    summary: "Everything is organised as Technology → Framework → Lesson, so you always know where you are and what comes next.",
    points: [
      "A clean three-level hierarchy across every subject.",
      "Browse published lessons without even signing in.",
      "Basics-to-advanced ordering baked into the structure.",
    ],
    body: [
      {
        h: "Three levels, no maze",
        p: [
          "Every subject is a Technology, split into Frameworks, split into Lessons. That simple hierarchy means you always know where you are and what comes next — no hunting through a flat list of a hundred topics.",
          "Published lessons are browsable without an account, so anyone can explore the curriculum before signing up.",
        ],
      },
    ],
  },
  {
    id: "lesson-viewer",
    kind: "feature",
    slug: "lesson-viewer",
    date: "2026-07-04",
    dateLabel: "Jul 4, 2026",
    category: "Learning",
    readMins: 2,
    badge: "CORE",
    topic: "Learn",
    title: "Focused Lesson Viewer",
    summary: "A distraction-free, single-column reading view with a collapsible chapter rail and sources shown inline.",
    points: [
      "Single-column focused reading — no clutter, no tabs to hunt through.",
      "A collapsible chapter rail to jump between the four sections.",
      "Sources rendered inline so you can trace every claim.",
    ],
    body: [
      {
        h: "Reading, done right",
        p: [
          "The lesson viewer is deliberately plain: one column, comfortable measure, nothing competing for attention. A collapsible chapter rail lets you jump between the four sections without losing your place.",
          "Sources appear inline, so when a lesson makes a claim you can trace exactly where it came from. Practice and code live in a separate workspace, so reading never fights with doing.",
        ],
      },
    ],
  },

  /* ── AWS setup (2026-07-05) ────────────────────────────────────── */
  {
    id: "content-pool",
    kind: "feature",
    slug: "content-pool",
    date: "2026-07-05",
    dateLabel: "Jul 5, 2026",
    category: "Platform",
    readMins: 2,
    badge: "APP",
    topic: "Portability",
    title: "Portable Content Pool",
    summary: "Export the whole curriculum to a git-friendly folder of Markdown + quiz YAML, and import it back idempotently.",
    points: [
      "Lessons export as Markdown + quiz YAML — versionable and shareable.",
      "Import into any instance; re-imports are idempotent.",
      "Keep a public pool or a private company track.",
    ],
    body: [
      {
        h: "Curriculum as files",
        p: [
          "Published lessons export to a plain folder of Markdown and quiz YAML — a format you can commit to git, diff, review, and share. The curriculum stops being locked inside one database.",
        ],
      },
      {
        h: "Idempotent imports",
        p: [
          "Import that folder into any instance and it re-creates the lessons. Run it twice and nothing duplicates — imports are idempotent. That's how a company can maintain a private track, or the community can grow a shared one.",
        ],
      },
    ],
  },

  /* ── The infra & admin day (2026-07-06) ───────────────────────── */
  {
    id: "arch-cicd",
    kind: "section",
    slug: "arch-cicd",
    date: "2026-07-06",
    dateLabel: "Jul 6, 2026",
    category: "Architecture",
    readMins: 3,
    badge: "ARCHITECTURE",
    topic: "CI/CD",
    title: "The CI/CD Pipeline",
    summary: "Two GitHub Actions workflows, gated in series — nothing ships unless tests and the build are green on main.",
    points: [
      "CI runs pytest, a migration-drift check, and a type-checked frontend build.",
      "Deploy only runs after CI passes on main.",
      "The deploy backs up the DB, syncs to origin/main, and health-checks.",
    ],
    body: [
      {
        h: "The gate",
        p: [
          "CI runs on every push and pull request: the backend test suite against a real pgvector database, a migration-drift check that fails the build if a model changed without a matching migration, and a type-checked frontend build.",
        ],
      },
      {
        h: "The ship",
        p: [
          "Deploy only runs after CI is green on main. It SSHes to the server, takes a database backup, fast-forwards to origin/main, rebuilds the containers, runs migrations behind a preflight check, and health-checks both services before calling it done.",
        ],
      },
    ],
  },
  {
    id: "arch-aws",
    kind: "section",
    slug: "arch-aws",
    date: "2026-07-06",
    dateLabel: "Jul 6, 2026",
    category: "Architecture",
    readMins: 3,
    badge: "ARCHITECTURE",
    topic: "Deployment",
    title: "AWS Deployment",
    summary: "One Ubuntu EC2 running the exact same Docker Compose stack as dev, behind host Nginx and Let's Encrypt.",
    points: [
      "Prod mirrors dev: same containers, same Compose file.",
      "Nginx and TLS live on the host; certbot owns the certificates.",
      "The data volume is treated as load-bearing and guarded on every deploy.",
    ],
    body: [
      {
        h: "Same stack, one box",
        p: [
          "Production is a single Ubuntu EC2 instance running the identical Docker Compose stack as development. No environment drift, no separate 'prod' configuration to get wrong.",
        ],
      },
      {
        h: "The host layer",
        p: [
          "Nginx and Let's Encrypt TLS live on the host, not in a container — certbot owns the certificates. The database lives on a separate data volume that's treated as load-bearing and checked on every deploy, because there's no infrastructure-as-code safety net behind it.",
        ],
      },
    ],
  },
  {
    id: "arch-recipe",
    kind: "section",
    slug: "arch-recipe",
    date: "2026-07-06",
    dateLabel: "Jul 6, 2026",
    category: "Architecture",
    readMins: 2,
    badge: "ARCHITECTURE",
    topic: "Workflow",
    title: "How a Feature Gets Built",
    summary: "Every feature follows one repeatable path down the layers and back up to the UI.",
    points: [
      "Model → repository → service → schema + router → frontend service → page.",
      "New tables auto-create; altering tables goes through Alembic migrations.",
      "Bigger changes are agreed spec-first with OpenSpec before any code.",
    ],
    body: [
      {
        h: "The same six steps, every time",
        p: [
          "A feature starts as a model, gets a repository for its queries, a service for its logic, a schema and a router to expose it, a typed frontend service to call it, and finally a page. Because the path is always the same, adding the tenth feature looks like adding the first.",
          "New tables create themselves on startup; altering existing ones goes through Alembic migrations. Bigger changes are agreed spec-first with OpenSpec before a line of code is written.",
        ],
      },
    ],
  },
  {
    id: "arch-frontend",
    kind: "section",
    slug: "arch-frontend",
    date: "2026-07-06",
    dateLabel: "Jul 6, 2026",
    category: "Architecture",
    readMins: 3,
    badge: "ARCHITECTURE",
    topic: "Frontend",
    title: "How the Frontend Is Built",
    summary: "Next.js 15 App Router, React 19, and TypeScript, with a per-domain service layer over Axios and Zustand state.",
    points: [
      "Every backend call goes through a typed service that injects the JWT.",
      "Chat and interview stream over Server-Sent Events, not Axios.",
      "Zustand holds auth state; layouts gate first render to avoid hydration bugs.",
    ],
    body: [
      {
        h: "A service per domain",
        p: [
          "The frontend never calls the API directly from a component. Every domain has a typed service module over a shared Axios client that injects the JWT and points at an env-driven base URL. Components ask the service; the service talks to the API.",
        ],
      },
      {
        h: "Streaming and state",
        p: [
          "Chat and the mock interview don't use Axios — they stream tokens over Server-Sent Events for a live, typewriter feel. Auth state lives in Zustand, read synchronously from local storage, with first render gated so the server and client agree and React doesn't throw a hydration mismatch.",
        ],
      },
    ],
  },
  {
    id: "admin",
    kind: "feature",
    slug: "admin",
    date: "2026-07-06",
    dateLabel: "Jul 6, 2026",
    category: "Admin",
    readMins: 2,
    badge: "APP",
    topic: "Admin",
    title: "Admin Console",
    summary: "A full console to build curriculum, generate content, moderate discussions, manage users, and read analytics.",
    points: [
      "Generate, fill-gaps, publish, and soft-delete content with a safety net.",
      "User management, discussion moderation, and contribution review.",
      "An analytics dashboard over the whole platform.",
    ],
    body: [
      {
        h: "Where the curriculum is built",
        p: [
          "Admins design the Technology → Framework → Lesson structure, generate content, fill gaps, publish, and soft-delete with a trash safety net that guards against wiping something a learner is mid-way through.",
        ],
      },
      {
        h: "Running the platform",
        p: [
          "The console also handles user management, discussion moderation, contribution review, and an analytics dashboard that reads the whole platform at a glance. All of it sits behind an admin-only role guard.",
        ],
      },
    ],
  },
  {
    id: "fill-gaps",
    kind: "feature",
    slug: "fill-gaps",
    date: "2026-07-06",
    dateLabel: "Jul 6, 2026",
    category: "AI",
    readMins: 2,
    badge: "AI FEATURE",
    topic: "Efficiency",
    title: "Fill Gaps, Don't Regenerate",
    summary: "If generation is interrupted, Fill Gaps rebuilds only the missing pieces — and makes zero AI calls when the lesson is already complete.",
    points: [
      "Regenerates only missing sections and exercise types.",
      "Zero LLM calls when a lesson is already whole — never pays twice.",
      "Filters out placeholder junk, so an outage never gets saved as content.",
    ],
    body: [
      {
        h: "Only pay for what's missing",
        p: [
          "Free-tier LLM quotas run out, and generation gets interrupted. Fill Gaps looks at a lesson, figures out exactly which sections and exercise types are missing, and regenerates only those. If the lesson is already whole, it makes zero AI calls.",
        ],
      },
      {
        h: "Never save junk",
        p: [
          "When a provider is down, generation falls back to placeholder text. Fill Gaps filters those placeholders out, so an outage can never quietly persist itself as real lesson content.",
        ],
      },
    ],
  },
  {
    id: "practice",
    kind: "feature",
    slug: "practice",
    date: "2026-07-06",
    dateLabel: "Jul 6, 2026",
    category: "Practice",
    readMins: 2,
    badge: "CORE",
    topic: "Practice",
    title: "Practice Workspace",
    summary: "A dedicated space to actually use what you read — interactive MCQ, fill-in-the-blank, and calculation exercises.",
    points: [
      "Three exercise types: concept checks, syntax fluency, and calculation.",
      "A separate workspace, so reading and doing never fight for space.",
      "Attempts are recorded to feed your progress stats.",
    ],
    body: [
      {
        h: "Reading is half of it",
        p: [
          "Every lesson has a matching practice workspace with three kinds of exercises: multiple-choice concept checks, fill-in-the-blank for syntax fluency, and calculation problems. It's a separate space from the reader, loaded lazily and cached, so doing never crowds out reading.",
          "Every attempt is recorded, which is what makes the progress stats mean something.",
        ],
      },
    ],
  },
  {
    id: "profile-onboarding",
    kind: "feature",
    slug: "profile-onboarding",
    date: "2026-07-06",
    dateLabel: "Jul 6, 2026",
    category: "Account",
    readMins: 2,
    badge: "APP",
    topic: "Account",
    title: "Profile & Onboarding",
    summary: "A guided onboarding and an editable profile with avatar upload — set up in a minute.",
    points: [
      "A guided first-run onboarding flow.",
      "Editable profile with photo upload.",
      "Make the space yours from day one.",
    ],
    body: [
      {
        h: "A first minute that makes sense",
        p: [
          "New accounts land in a guided onboarding flow instead of an empty dashboard. From there, the profile is fully editable — including an avatar upload, persisted on its own volume so it survives every rebuild — so the space feels like yours from the first session.",
        ],
      },
    ],
  },

  /* ── Challenges & code execution (2026-07-07) ─────────────────── */
  {
    id: "ai-graded-challenge",
    kind: "feature",
    slug: "ai-graded-challenge",
    date: "2026-07-07",
    dateLabel: "Jul 7, 2026",
    category: "Practice",
    readMins: 3,
    badge: "AI FEATURE",
    topic: "Practice",
    title: "AI-Graded Coding Challenge",
    summary: "Write code, run it in a sandbox, and get AI feedback — not just pass/fail, but line-level insight and a score.",
    points: [
      "Your solution runs in a real execution sandbox.",
      "The AI grades correctness and explains the gap to the optimal answer.",
      "Feedback is line-level, not a red X.",
    ],
    body: [
      {
        h: "Real execution",
        p: [
          "Coding challenges don't just check a string. Your solution runs in a real execution sandbox, so the feedback is based on what your code actually does, not what a regex thinks it does.",
        ],
      },
      {
        h: "Feedback, not a verdict",
        p: [
          "The AI grades correctness and then explains the gap between your solution and the optimal one — line-level insight and a score, not a red X. A wrong answer becomes a lesson instead of a dead end.",
        ],
      },
    ],
  },

  /* ── Social, achievements, failover, verification (2026-07-08) ── */
  {
    id: "arch-ai",
    kind: "section",
    slug: "arch-ai",
    date: "2026-07-08",
    dateLabel: "Jul 8, 2026",
    category: "Architecture",
    readMins: 6,
    badge: "ARCHITECTURE",
    topic: "AI Layer",
    title: "The AI Layer",
    summary: "One LLM service fronts every call and fails over across providers; embeddings always run on Hugging Face.",
    points: [
      "Provider priority: NVIDIA → Groq → Gemini → Hugging Face.",
      "Every call fails over when a provider is down or quota-exhausted.",
      "Responses are cached in Redis to cut cost and latency.",
    ],
    carousel: [
      "Every LLM call goes through ONE service — features never call a provider directly.",
      "Provider priority: NVIDIA → Groq → Gemini → Hugging Face; the first key wins.",
      "On every call it tries providers in order until one succeeds — automatic failover.",
      "When all providers die, it raises a typed error — the job stays re-runnable.",
      "Responses are cached in Redis, so repeated work costs nothing.",
      "Embeddings ALWAYS run on Hugging Face, separate from text generation.",
      "The vector dimension is baked into pgvector — you can't hot-swap embedders.",
      "Groq sits behind Cloudflare — send a User-Agent header or get a 403.",
      "Cap the grounded context (~3000 chars) — it's re-sent on every call.",
    ],
    body: [
      {
        h: "One door, many providers",
        p: [
          "Every LLM call in the product — generation, chat, interviews, grading — goes through a single service. It picks a provider by priority (NVIDIA, then Groq, then Gemini, then Hugging Face) and fails over automatically when one is down or out of quota. No feature has its own separate, brittle path.",
        ],
      },
      {
        h: "Cheap and resilient",
        p: [
          "Responses are cached in Redis, so repeated work doesn't repeat the cost. Embeddings always run on Hugging Face, independent of whichever provider is generating text, so retrieval keeps working even when a generation provider is having a bad day.",
        ],
      },
    ],
    article: `
The single most fragile dependency in any AI product is the model provider. Free tiers rate-limit, quotas run dry, and services go down — usually at the worst moment. Praxis924 routes **every** LLM call through one layer that expects this and survives it. This is how that layer is built, and how you'd build the same thing.

## The problem

Every feature needs a model: lesson generation, Lucy the AI teacher, mock interviews, code grading. The naive version has each of them import a provider SDK and call it directly. That gives you three problems, all of which bite in production:

- **N places to configure** — every feature needs its own key wiring.
- **N places to break** — when a provider returns \`429\`, each call site fails on its own, differently.
- **No shared caching** — the same prompt gets paid for again and again.

One provider hiccup and half the product goes dark. So the very first rule is: features never talk to a provider directly.

## The design in one sentence

A single \`LLMService\` singleton chooses a provider by priority at startup, and on every call tries providers in order until one succeeds — with a Redis cache in front, and embeddings pinned to their own separate provider.

## Provider selection happens once, at startup

The priority order is **NVIDIA → Groq → Gemini → Hugging Face**. Whichever has a key configured becomes the primary; the rest form the failover chain. There's no per-request negotiation — the chain is fixed when the process boots.

\`\`\`python
# The chain is just the configured providers, in priority order.
PROVIDERS = [p for p in (Nvidia, Groq, Gemini, HuggingFace) if p.has_key()]
\`\`\`

## The failover loop is the whole trick

Every call goes through one internal method. It checks the cache, then walks the chain: try a provider, and on a quota-or-availability error, move to the next. Only when the entire chain is exhausted does it raise a **typed** error.

\`\`\`python
def _chat(messages, **opts):
    k = cache_key(messages, opts)
    if (hit := cache.get(k)):          # 1. Redis first — free and instant
        return hit
    for provider in PROVIDERS:         # 2. try each in priority order
        try:
            out = provider.chat(messages, **opts)
            cache.set(k, out)
            return out
        except (QuotaError, ProviderDown):
            continue                    # 3. failover to the next provider
    raise LLMUnavailableError           # 4. all dead — fail closed, typed
\`\`\`

That last line matters more than it looks. When everything is down, generation raises \`LLMUnavailableError\` — a specific type the durable workflow understands. Instead of persisting half a lesson or a placeholder, the workflow leaves the lesson **re-runnable** and stops cleanly. Fail closed, never fail messy.

> Tip: Make your "provider is unavailable" error its own type. The difference between "retry the whole job later" and "a bug crashed mid-write" is entirely whether the caller can *recognise* the failure.

## Embeddings are deliberately on a separate track

Text generation fails over across four providers. Embeddings do not — they **always** run on Hugging Face, at a fixed dimension (\`EMBED_DIM\` = 384). Two reasons this is intentional:

1. **Independence.** Retrieval has to keep working even when your text provider is having a bad day. Coupling them means one outage takes out both.
2. **You can't hot-swap an embedding model.** The vector dimension is baked into the pgvector column. Switching models means a full re-index, so this is a decision you make once, not per request.

## The gotchas that cost real hours

| Gotcha | What happens | The fix |
| --- | --- | --- |
| Groq behind Cloudflare | Calls without a \`User-Agent\` get HTTP 403 "error code 1010" | Always send a \`User-Agent\` header |
| Quota shapes differ | HF \`402\`, Gemini \`429 limit:0\`, Groq \`429 TPM\` | Treat all of them as "try the next provider," never as a crash |
| Fat context | Re-sending a big prompt blows your tokens-per-minute budget | Cap the grounded source (~3000 chars) — it's re-sent every call |
| Failing open | A half-written lesson persists during an outage | Raise a typed error; leave the job re-runnable |

> Warning: The grounded source cap isn't a quality compromise — it's budget protection. The fastest way to hit a per-minute token limit is a fat context re-sent on every request, so smaller context is often what keeps generation *running at all*.

## Build the minimal version yourself

You don't need a framework for this. The whole pattern is a list of providers, a cache lookup, and a \`try/except\` loop — exactly the two snippets above. Add providers by appending to the chain; the failover logic never changes.

## What you'd add at scale

The free-tier design optimises for "keep working without paying." Past that, you'd reach for paid tiers with real headroom, a proper job queue instead of in-process workflows, per-provider circuit breakers so a flapping provider gets skipped automatically, and token budgeting per tenant. But the core — one door, priority chain, fail over, fail closed — stays exactly the same.
`,
  },
  {
    id: "follow",
    kind: "feature",
    slug: "follow",
    date: "2026-07-08",
    dateLabel: "Jul 8, 2026",
    category: "Community",
    readMins: 2,
    badge: "SOCIAL",
    topic: "Community",
    title: "Follow & People",
    summary: "Follow other learners, browse public profiles, and see who's building the same skills as you.",
    points: [
      "Follow people and build a learning circle.",
      "Public profiles show what others are working through.",
      "Learning stops being a solo activity.",
    ],
    body: [
      {
        h: "Learning with other people in view",
        p: [
          "A directional follow system, member search, and public profiles turn a solo tool into something social. You can find other learners, follow them, and see what they're working through — with online presence so you know who's around.",
        ],
      },
    ],
  },
  {
    id: "achievements",
    kind: "feature",
    slug: "achievements",
    date: "2026-07-08",
    dateLabel: "Jul 8, 2026",
    category: "Motivation",
    readMins: 2,
    badge: "APP",
    topic: "Motivation",
    title: "Achievements & Badges",
    summary: "Unlock achievements from a curated catalogue as you learn — momentum you can see.",
    points: [
      "A catalogue of achievements tied to real progress.",
      "Badges reward consistency, not just completion.",
      "Small wins that keep the streak going.",
    ],
    body: [
      {
        h: "Momentum you can see",
        p: [
          "Achievements come from a curated catalogue and unlock on real triggers — completing lessons, keeping a streak, hitting milestones — verified server-side, not gamed client-side. They exist to reward the consistency that actually moves the needle, one small win at a time.",
        ],
      },
    ],
  },
  {
    id: "search",
    kind: "feature",
    slug: "search",
    date: "2026-07-08",
    dateLabel: "Jul 8, 2026",
    category: "Platform",
    readMins: 1,
    badge: "APP",
    topic: "Navigation",
    title: "Global Search",
    summary: "Find any lesson, topic, or concept across the whole curriculum from one search box.",
    points: [
      "Search spans the entire curriculum.",
      "Jump straight to the concept you need.",
      "No clicking through the hierarchy to find one thing.",
    ],
    body: [
      {
        h: "Straight to the point",
        p: [
          "One search box spans the entire curriculum. When you know what you want, you jump straight to it instead of clicking down through Technology, Framework, and Lesson to find a single concept.",
        ],
      },
    ],
  },

  /* ── Roadmaps, notifications, curriculum designer (2026-07-09) ── */
  {
    id: "ai-syllabus",
    kind: "feature",
    slug: "ai-syllabus",
    date: "2026-07-09",
    dateLabel: "Jul 9, 2026",
    category: "AI",
    readMins: 2,
    badge: "AI FEATURE",
    topic: "Curriculum",
    title: "AI Syllabus Design",
    summary: "Pick a technology and the AI designs a complete, ordered syllabus — basics to advanced — then creates a lesson draft for every topic.",
    points: [
      "An LLM plans an ordered basics → advanced outline, no manual curriculum work.",
      "Every topic becomes a lesson draft, ready to generate on demand.",
      "One click turns a subject into a structured learning path.",
    ],
    body: [
      {
        h: "From subject to syllabus",
        p: [
          "Designing a good curriculum is hard and slow. The AI Curriculum Designer takes a technology and plans an ordered, basics-to-advanced outline — with gap and granularity analysis so the sequence actually makes sense — then creates a lesson draft for every topic.",
          "One action turns 'I want to teach Go' into a structured path ready to generate, lesson by lesson.",
        ],
      },
    ],
  },
  {
    id: "roadmap-progress",
    kind: "feature",
    slug: "roadmap-progress",
    date: "2026-07-09",
    dateLabel: "Jul 9, 2026",
    category: "Learning",
    readMins: 2,
    badge: "CORE",
    topic: "Progress",
    title: "Roadmap & Progress",
    summary: "Track completion, exercise accuracy, and streaks on a per-framework timeline that reflects real readiness.",
    points: [
      "A per-framework timeline shows exactly what's done and what's next.",
      "Completion %, accuracy, and streaks — signal, not just checkmarks.",
      "A spaced-review schedule brings back what you're about to forget.",
    ],
    body: [
      {
        h: "Progress that tells the truth",
        p: [
          "Roadmaps render as a per-framework timeline grouped by level, so you can see exactly what's done and what's next. Progress isn't just a green checkmark — it's completion percentage, exercise accuracy, and streaks that reflect real readiness.",
          "A spaced-review schedule brings lessons back just as you're about to forget them, so learning sticks instead of leaking.",
        ],
      },
    ],
  },
  {
    id: "notifications",
    kind: "feature",
    slug: "notifications",
    date: "2026-07-09",
    dateLabel: "Jul 9, 2026",
    category: "Community",
    readMins: 2,
    badge: "APP",
    topic: "Engagement",
    title: "Notifications",
    summary: "An in-app notification center so replies, follows, and updates never slip past you.",
    points: [
      "Everything that needs your attention, in one place.",
      "Replies, follows, and platform updates land here.",
      "No email noise required to stay in the loop.",
    ],
    body: [
      {
        h: "One place for what matters",
        p: [
          "In-app notifications collect the things you'd otherwise miss — new followers, replies, and platform activity — into one center. You stay in the loop without needing a flood of emails to do it.",
        ],
      },
    ],
  },
  {
    id: "activity",
    kind: "feature",
    slug: "activity",
    date: "2026-07-09",
    dateLabel: "Jul 9, 2026",
    category: "Community",
    readMins: 2,
    badge: "SOCIAL",
    topic: "Community",
    title: "Activity Feed",
    summary: "A live feed of what's happening — sessions, time spent, and recent learning activity at a glance.",
    points: [
      "Session and time-spent tracking, surfaced as a feed.",
      "See your own momentum and the community's.",
      "Recent activity keeps the platform feeling alive.",
    ],
    body: [
      {
        h: "Signs of life",
        p: [
          "Session and heartbeat tracking feed an activity stream that shows recent learning as it happens — your own momentum and the community's. It also powers a per-learner activity report for admins. A quiet platform feels dead; this keeps it visibly alive.",
        ],
      },
    ],
  },

  /* ── Engagement, Lucy, auth completeness (2026-07-10) ─────────── */
  {
    id: "lucy",
    kind: "feature",
    slug: "lucy",
    date: "2026-07-10",
    dateLabel: "Jul 10, 2026",
    category: "AI",
    readMins: 3,
    badge: "AI FEATURE",
    topic: "Core",
    title: "Lucy — Your AI Teacher",
    summary: "A streaming AI chat that grounds itself in the exact lesson you opened it from — ask anything, get answers from that material.",
    points: [
      "Opens from a lesson and folds that lesson's content into every answer.",
      "Responses stream in live, token by token.",
      "Fails over across AI providers so the chat never goes dark.",
    ],
    body: [
      {
        h: "A tutor that read the lesson",
        p: [
          "Lucy is the AI teacher. Open her from a lesson and she folds that lesson's own content into her system prompt, so she answers from the material you're actually reading instead of generic knowledge. Ask 'why consistent hashing over round-robin?' and she cites the section it came from.",
        ],
      },
      {
        h: "Built to be trusted",
        p: [
          "Responses stream in token by token, and every call fails over across providers so the chat never just dies. Under the hood she carries a personality, safety guardrails, audit logging, and error-correction — a real teaching assistant, not a raw model in a text box.",
        ],
      },
    ],
  },
  {
    id: "notes",
    kind: "feature",
    slug: "notes",
    date: "2026-07-10",
    dateLabel: "Jul 10, 2026",
    category: "Community",
    readMins: 2,
    badge: "NEW",
    topic: "Engagement",
    title: "Personal Notes",
    summary: "Jot down anything worth remembering while you read — anchored to a section or the whole lesson, private to you.",
    points: [
      "Anchor a note to an exact section or the whole lesson.",
      "Private to you, always there when you come back.",
      "Turns passive reading into something you build on.",
    ],
    body: [
      {
        h: "Think on the page",
        p: [
          "Notes let you capture a thought exactly where it occurs — anchored to a specific section or the whole lesson. They're private, they persist, and they're there when you come back. Reading stops being one-way and becomes something you build on.",
        ],
      },
    ],
  },
  {
    id: "bookmarks",
    kind: "feature",
    slug: "bookmarks",
    date: "2026-07-10",
    dateLabel: "Jul 10, 2026",
    category: "Community",
    readMins: 1,
    badge: "NEW",
    topic: "Engagement",
    title: "Bookmarks & Saved",
    summary: "Save a lesson for later and it lands on its own page — no more losing a good lesson in a sea of tabs.",
    points: [
      "One tap to save any lesson.",
      "A dedicated Saved page keeps them all in one place.",
      "Pick up right where curiosity left off.",
    ],
    body: [
      {
        h: "Never lose the good one",
        p: [
          "One tap saves a lesson, and every saved lesson lands on its own page. No more leaving twelve tabs open because you're afraid of losing the one that clicked. Come back and pick up right where curiosity left off.",
        ],
      },
    ],
  },
  {
    id: "likes-discussions",
    kind: "feature",
    slug: "likes-discussions",
    date: "2026-07-10",
    dateLabel: "Jul 10, 2026",
    category: "Community",
    readMins: 2,
    badge: "NEW",
    topic: "Community",
    title: "Likes & Discussions",
    summary: "Like a lesson that clicked, and ask or answer questions in threads scoped to that exact lesson.",
    points: [
      "Like the lessons that actually landed.",
      "Threaded discussions live under the lesson that prompted them.",
      "Context never gets lost, because every thread is lesson-scoped.",
    ],
    body: [
      {
        h: "A conversation under every lesson",
        p: [
          "Likes are a quick signal for the lessons that landed. Discussions go deeper: threaded conversations that live directly under the lesson that prompted them. Because every thread is scoped to its lesson, the context of a question never gets lost the way it does in a general forum.",
        ],
      },
    ],
  },
  {
    id: "contributions",
    kind: "feature",
    slug: "contributions",
    date: "2026-07-10",
    dateLabel: "Jul 10, 2026",
    category: "Community",
    readMins: 2,
    badge: "APP",
    topic: "Community",
    title: "Community Contributions",
    summary: "Know a topic cold? Submit a lesson for review — approved contributions join the curriculum, credited to you.",
    points: [
      "Learners submit their own lessons.",
      "Admins review before anything ships.",
      "Help build the resource you wish had existed.",
    ],
    body: [
      {
        h: "Grow it together",
        p: [
          "The curriculum doesn't have to come from one place. Learners who know a topic cold can write it up and submit it. Admins review before anything ships, so quality holds — and approved lessons join the curriculum credited to the person who wrote them.",
        ],
      },
    ],
  },
  {
    id: "auth",
    kind: "feature",
    slug: "auth",
    date: "2026-07-10",
    dateLabel: "Jul 10, 2026",
    category: "Account",
    readMins: 2,
    badge: "APP",
    topic: "Security",
    title: "Secure Accounts",
    summary: "Register with email verification, log in with JWT, and recover access with a full forgot/reset password flow.",
    points: [
      "Email-verified registration.",
      "JWT-backed sessions with short-lived access tokens.",
      "Forgot and reset password, end to end.",
    ],
    body: [
      {
        h: "The unglamorous essentials, done right",
        p: [
          "Accounts are email-verified on signup, sessions run on short-lived JWTs with refresh tokens, and the full forgot-and-reset password flow means a locked-out user can recover without emailing support. None of it is exciting, and all of it has to be correct.",
        ],
      },
    ],
  },

  /* ── Caching, Lucy refactor, overlays (2026-07-11) ────────────── */
  {
    id: "arch-claudemd",
    kind: "section",
    slug: "arch-claudemd",
    date: "2026-07-11",
    dateLabel: "Jul 11, 2026",
    category: "Architecture",
    readMins: 3,
    badge: "ARCHITECTURE",
    topic: "Workflow",
    title: "CLAUDE.md & the Dev Workflow",
    summary: "A single operating manual encodes the hard-won rules, traps, and conventions so mistakes don't get re-made.",
    points: [
      "Every rule maps to a real incident, written down so it never recurs.",
      "Slash commands automate rebuild, logs, reset, and generation checks.",
      "A verify-first culture: 'the build passes' is never 'it works'.",
    ],
    body: [
      {
        h: "Institutional memory, written down",
        p: [
          "CLAUDE.md is the project's operating manual — for the AI assistant and for humans. It captures the stack, the flows, and a long list of traps, where every rule maps to a real incident: the Nginx trailing-slash outage, the overlay bug that shipped seventeen times, the database-reset footgun.",
        ],
      },
      {
        h: "The habits around it",
        p: [
          "Slash commands automate the common chores — rebuild, tail logs, reset the database, verify generation. And a verify-first culture runs through all of it: the build passing is never the same as the thing working. For anything visual, you drive the running app and look.",
        ],
      },
    ],
  },
]

/** Full articles + richer carousels authored separately (keyed by slug), merged
 * onto the base metadata below. Posts with an inline `article` (the hand-written
 * samples) keep it; everything else picks its article up from here. */
const ARTICLES = blogArticles as Record<string, { article: string; carousel: string[] }>

function wordCount(s: string): number {
  return s.trim().split(/\s+/).filter(Boolean).length
}

/** All posts, newest first — with articles/carousels merged in. */
export const BLOG_POSTS: BlogPost[] = [...POSTS]
  .map((p) => {
    const extra = ARTICLES[p.slug]
    if (!extra) return p
    const article = p.article ?? extra.article
    const carousel = p.carousel ?? extra.carousel
    // Recompute read time from the real article when it came from the merge.
    const readMins = p.article ? p.readMins : Math.max(4, Math.round(wordCount(extra.article) / 200))
    return { ...p, article, carousel, readMins }
  })
  .sort((a, b) => (a.date < b.date ? 1 : a.date > b.date ? -1 : 0))

export function getPost(slug: string): BlogPost | undefined {
  return BLOG_POSTS.find((p) => p.slug === slug)
}

export function adjacentPosts(slug: string): { prev?: BlogPost; next?: BlogPost } {
  const i = BLOG_POSTS.findIndex((p) => p.slug === slug)
  if (i === -1) return {}
  // Newer = earlier in the array; "next" walks toward older posts.
  return { prev: BLOG_POSTS[i - 1], next: BLOG_POSTS[i + 1] }
}

/** Posts grouped by "Month Year", preserving newest-first order. */
export function postsByMonth(): { label: string; posts: BlogPost[] }[] {
  const groups: { label: string; posts: BlogPost[] }[] = []
  for (const post of BLOG_POSTS) {
    const label = new Date(post.date + "T00:00:00").toLocaleDateString("en-US", {
      month: "long",
      year: "numeric",
    })
    const last = groups[groups.length - 1]
    if (last && last.label === label) last.posts.push(post)
    else groups.push({ label, posts: [post] })
  }
  return groups
}
