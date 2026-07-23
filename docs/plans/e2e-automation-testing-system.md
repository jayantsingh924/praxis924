# End-to-End Automation Testing System — Design Blueprint (Praxis924)

> **Status: 🧊 DESIGN COMPLETE · IMPLEMENTATION NOT STARTED**
> This is a design & research document only. No code, no PRs, no repository changes beyond
> this file. It is written to be a self-contained implementation blueprint: a developer
> (you or someone new) should be able to open this 6–12 months from now and start building
> without re-doing the research. Treated the same way [Mentor OS](../product/mentor-engine-vision.md)
> and Lucy's runtime were frozen before implementation.
>
> **Author role:** Senior QA Automation Architect. **Scope:** the whole application, tested
> the way a real user experiences it. **Not** code coverage — *user-flow confidence*.
>
> **Last reviewed:** 2026-07-24 · **Owner:** Jayant Singh

---

## Table of contents

1. [Executive summary](#1-executive-summary)
2. [Goals](#2-goals)
3. [Non-goals](#3-non-goals)
4. [Architecture](#4-architecture)
5. [The testing pyramid — where E2E fits](#5-the-testing-pyramid)
6. [Folder structure](#6-folder-structure)
7. [Test categories](#7-test-categories)
8. [Test naming convention](#8-test-naming-convention)
9. [Page Object Model design](#9-page-object-model-design)
10. [Data management](#10-data-management)
11. [Environment strategy](#11-environment-strategy)
12. [Secrets management](#12-secrets-management)
13. [Reporting](#13-reporting)
14. [Failure analysis](#14-failure-analysis)
15. [Parallel execution strategy](#15-parallel-execution-strategy)
16. [CI/CD integration strategy](#16-cicd-integration-strategy)
17. [Manual execution](#17-manual-execution)
18. [Future scheduled monitoring](#18-future-scheduled-monitoring)
19. [Alerting strategy](#19-alerting-strategy)
20. [Cost analysis](#20-cost-analysis)
21. [Risks](#21-risks)
22. [Tradeoffs](#22-tradeoffs)
23. [Migration plan](#23-migration-plan)
24. [Recommended roadmap](#24-recommended-roadmap)
25. [Pre-implementation checklist](#25-pre-implementation-checklist)

---

## 1. Executive summary

Praxis924 today has **three** automated safety nets and **one dormant** one:

| Net | Runs | Verifies |
| --- | --- | --- |
| `pytest` (54 files) | Every push/PR (CI) | Backend logic via FastAPI `TestClient` — HTTP layer, no browser |
| `next build` + lint | Every push/PR (CI) | Frontend **compiles & type-checks** — renders nothing |
| Deploy health gate | Every deploy | Process is *up*, DB reachable, migration preflight, nginx WS block |
| **Playwright** (`frontend/e2e`) | **Never automatically** — local only | 4 admin specs (domain tree/DnD/breadcrumbs/scoped-create) |

The gap this blueprint closes: **nothing confirms that a real person can complete a real
journey** — open the site, log in, open a lesson, do an exercise, get an AI response, log out.
A deploy can go fully green while login is broken, because "the process answered `/health`"
and "a user can actually sign in" are different claims.

**Recommendation in one line:** *expand the Playwright foundation that already exists* into a
tiered E2E system — deterministic user-journey tests that gate merges, a post-deploy smoke
suite against the live box, and (later) a scheduled synthetic monitor — with the whole thing
made deterministic by running the app in its **no-LLM-key placeholder mode** so AI flows are
assertable instead of flaky.

This is an **evolution, not a greenfield**. The repo already has `playwright.config.ts`,
an API-based fixture lifecycle (`createCatalogue`/`destroyCatalogue`/`sweepStaleFixtures`),
a hardened `loginAsAdmin` helper, desktop+mobile projects, and trace-on-failure. The work is
to grow that from "admin layout regressions" into "every critical journey, gated and monitored."

**Tool decision: Playwright.** It is already adopted here, and it is independently the correct
choice (§4.4). No migration off Cypress/Selenium is needed — there is nothing to migrate from.

---

## 2. Goals

1. **User-flow confidence.** Prove the critical journeys work end-to-end, in a real browser,
   against a real running stack — the exact thing `next build` and `pytest` cannot prove.
2. **Precise failure attribution.** When a journey breaks, the report must say *which step*,
   *why*, and hand over a screenshot, video (optional), Playwright trace, browser console
   errors, network log, and stack trace — no "it failed somewhere" archaeology.
3. **Deterministic AI-flow testing.** Assert on *contracts* (event sequence, non-empty reply,
   persisted citations, no marker leakage, latency bounds, error codes) — never on exact
   AI-generated text. Achieve determinism by testing against **placeholder mode** (§10.4).
4. **Gate real regressions before merge**, not after users hit them.
5. **Confirm each production deploy actually serves users**, not just that the container booted.
6. **Low flake, low maintenance.** A test suite that cries wolf gets muted; the design
   prioritizes stability (data-attribute locators, fixture isolation, no live-LLM in the gate).
7. **Runnable by any developer** with one command — everything, one suite, one test, headed,
   debug — with zero tribal knowledge.
8. **Future-proof for scheduled production monitoring** without re-architecting.

---

## 3. Non-goals

- **Not chasing code-coverage %.** A journey that works matters more than a line that ran.
- **Not replacing `pytest` or unit tests.** E2E sits on top of them; it does not duplicate them.
  Business-rule permutations belong in fast unit tests, not slow browser tests.
- **Not testing the LLM's answer quality.** That is DeepEval/eval territory (deferred, see the
  Lucy notes). E2E asserts *a well-formed answer arrived*, not *the answer was pedagogically good*.
- **Not load / performance / stress testing.** Separate discipline, separate tooling (k6/Locust).
- **Not visual-pixel regression** in phase 1 (screenshots are for *debugging failures*, not
  golden-image diffing). Can be added later (§24, Phase 4).
- **Not security/pentest automation** (that is the auth-hardening work already shipped + future
  DAST). E2E may *assert* a security behavior (e.g. `/register` gives an identical response for
  a taken email) but it is not a scanner.
- **Not implementing anything in this document.** Design only.

---

## 4. Architecture

### 4.1 High-level

```mermaid
flowchart TB
  subgraph Runner["Playwright Test Runner (Node)"]
    Specs["Spec files<br/>e2e/journeys/*.spec.ts"]
    POM["Page Objects<br/>e2e/pages/*"]
    Fix["Fixtures & factories<br/>e2e/support/*"]
    Specs --> POM --> Fix
  end

  subgraph Stack["Application under test (Docker Compose)"]
    FE["Next.js frontend :3000"]
    BE["FastAPI backend :8000"]
    DB[("Postgres + pgvector")]
    R[("Redis")]
    FE -->|HTTP / SSE / WS| BE
    BE --> DB
    BE --> R
  end

  Runner -->|"drives a real Chromium/WebKit"| FE
  Fix -->|"seed/teardown via REST"| BE
  Runner --> Artifacts["Artifacts<br/>HTML report · JUnit · trace.zip<br/>screenshots · video · console/network logs"]

  classDef ai fill:#10e0a0,stroke:#04261b,color:#04261b;
  LLM["LLM providers<br/>(DISABLED in test → placeholder mode)"]:::ai
  BE -.->|no keys set| LLM
```

**The load-bearing design decision** is the dashed line: in the test environment the backend
runs with **no LLM API keys**, so `llm_service` returns *deterministic placeholder content*
(this is already how the app degrades in dev). That single choice turns every AI-dependent
journey from "non-deterministic and quota-flaky" into "assertable and free." See §10.4 and §11.

### 4.2 Test-execution topology

```mermaid
sequenceDiagram
  participant Dev as Developer / CI
  participant PW as Playwright
  participant API as FastAPI (seed API)
  participant BR as Browser
  participant APP as App stack

  Dev->>API: reset login throttle (login_guard.reset_all via test-only route or redis flush)
  Dev->>API: seed test users + catalogue fixture (REST)
  API-->>Dev: fixture ids + credentials
  PW->>BR: launch context (per-worker, isolated storageState)
  BR->>APP: run journey (login → lesson → exercise → AI → logout)
  APP-->>BR: responses (placeholder AI = deterministic)
  BR-->>PW: assertions pass/fail
  PW->>API: teardown fixture (destroyCatalogue)
  PW-->>Dev: HTML/JUnit report + trace/screenshot on failure
```

### 4.3 Where it plugs into the existing repo

- **Reuses** `frontend/playwright.config.ts` (already: `baseURL` via `PLAYWRIGHT_BASE_URL`,
  desktop + iPhone-SE projects, `trace: retain-on-failure`, `screenshot: only-on-failure`,
  runs against an *already-running* stack — no `webServer` block, deliberately).
- **Reuses & extends** `e2e/support/admin.ts` (`adminCredentials()` from `.env`, `loginAsAdmin`
  with its hydration-revert guard) and `e2e/support/fixtures.ts` (`createCatalogue` /
  `destroyCatalogue` / `sweepStaleFixtures`).
- **Adds** a learner-side auth helper, page objects, journey specs, a seed/teardown factory
  layer, and CI wiring.

### 4.4 Tool selection — research

Companies and what they use in 2025–2026:

| Company | Primary browser-test tool | Note |
| --- | --- | --- |
| **Microsoft** | **Playwright** | Microsoft *builds* Playwright |
| **GitHub** | Playwright | Migrated off legacy Selenium/Capybara for new work |
| **Vercel** | Playwright | Next.js's own vendor — first-class App Router support |
| **Stripe** | Playwright (+ internal harnesses) | Deterministic, trace-first debugging |
| **Shopify** | Playwright (moved from Cypress on new suites) | Parallelism + multi-context |

Head-to-head, scored for Praxis924:

| Criterion | **Playwright** | Cypress | Selenium | Puppeteer |
| --- | --- | --- | --- | --- |
| Multi-browser (Chromium/WebKit/Firefox) | ✅ all three | ⚠️ limited | ✅ all | ❌ Chromium only |
| **Multi-tab / multi-context** (needed for **DM tests**) | ✅ native | ❌ hard/impossible | ⚠️ clunky | ⚠️ manual |
| Auto-waiting / web-first assertions | ✅ | ✅ | ❌ manual waits | ❌ manual |
| **Trace Viewer** (time-travel debug) | ✅ best-in-class | ⚠️ dashboard (paid) | ❌ | ❌ |
| Network intercept (SSE/WS/API) | ✅ | ⚠️ partial | ⚠️ proxy | ✅ |
| Speed & parallelism | ✅ workers | ⚠️ | ❌ slow | ✅ |
| Mobile viewport emulation | ✅ device presets | ⚠️ | ⚠️ | ✅ |
| TypeScript-native | ✅ | ✅ | ⚠️ | ✅ |
| **Already adopted in this repo** | ✅ | — | — | — |

**Decision: Playwright.** Two Praxis924-specific reasons dominate:
1. **Multi-context is mandatory** — testing mutually-following **direct messages over WebSocket**
   requires two live browser contexts. Cypress effectively cannot do this; Playwright does it natively.
2. **Trace Viewer** is the difference between "a flaky AI/SSE test failed" and "here is the exact
   frame, network call, and console error." For an app whose hardest flows are streaming/SSE/WS,
   that is decisive.

Cypress was the main alternative but its single-tab model is disqualifying for DMs and its live-SSE
handling is weaker. Selenium (slow, manual waits) and Puppeteer (Chromium-only, no test runner) are
not competitive for a full E2E suite. There is **no migration cost** — the repo is already on Playwright.

---

## 5. The testing pyramid

```mermaid
flowchart TB
  subgraph Pyramid
    direction TB
    SM["🔺 Synthetic Monitoring — a few, forever, in prod (Phase 3)"]
    E2E["🔺 E2E / Journey — ~15–25, gate merges (Phase 1)"]
    SMK["Smoke — ~5, post-deploy against live box (Phase 2)"]
    API["API / contract — dozens (extend existing pytest)"]
    INT["Integration — pytest integration marker (exists)"]
    UNIT["Unit — hundreds, fast (pytest + Jest/Vitest)"]
  end
  UNIT --> INT --> API --> SMK --> E2E --> SM
```

| Layer | Tool | Count (target) | Speed | Gates? | Status |
| --- | --- | --- | --- | --- | --- |
| **Unit** | `pytest`, (add Jest/Vitest for FE) | hundreds | ms | ✅ | ✅ backend exists; FE unit thin |
| **Integration** | `pytest -m integration` | tens | s | ⚠️ needs live stack | ✅ exists |
| **API/contract** | `pytest` TestClient / schemathesis (future) | dozens | ms–s | ✅ | ✅ partial |
| **E2E / journey** | **Playwright** | 15–25 | s–min | ✅ (placeholder mode) | 🔴 to build |
| **Smoke** | **Playwright** (tagged subset) | ~5 | s | ✅ post-deploy | 🔴 to build |
| **Regression** | Playwright (grows as bugs are fixed) | grows | — | ✅ | 🔴 to build |
| **Synthetic monitoring** | Playwright headless on cron | 1–3 | s | alerts, not gates | 🔴 Phase 3 |

**Praxis924-specific pyramid rules:**
- **Keep E2E thin.** Every rule that *can* be a `pytest` unit test (password policy, slot-key
  identity, exclusion parsing, style-precedence) **must** be — E2E is expensive and slower to
  debug. E2E only owns "does the wired-together journey work in a browser."
- **The `integration` marker already hits live LLM providers and fails on quota** (observed:
  24–32 failures from exhausted Groq/Gemini/HF this month). E2E must **not** repeat that mistake —
  it runs in placeholder mode (§10.4). A separate, non-gating "live-AI smoke" tier exists for
  the rare "is the real provider chain wired" check (§7, AI category, tier B).

---

## 6. Folder structure

Everything lives under `frontend/e2e/` (Playwright is a frontend dev-dependency already).
The existing flat `e2e/*.spec.ts` + `e2e/support/` grows into:

```
frontend/e2e/
├── journeys/                     # user-flow specs (the heart of the system)
│   ├── auth/
│   │   ├── login.spec.ts
│   │   ├── register.spec.ts
│   │   ├── password-reset.spec.ts
│   │   └── session-revocation.spec.ts      # tv-claim: password change logs out old sessions
│   ├── learning/
│   │   ├── browse-and-open-lesson.spec.ts
│   │   ├── exercise-submit.spec.ts
│   │   └── progress-tracking.spec.ts
│   ├── ai/
│   │   ├── lucy-chat.spec.ts                 # placeholder-mode, contract assertions
│   │   └── code-grade.spec.ts
│   ├── admin/                                # existing 4 specs move here
│   │   ├── domain-tree.spec.ts
│   │   ├── domain-dnd.spec.ts
│   │   ├── breadcrumbs.spec.ts
│   │   ├── scoped-create.spec.ts
│   │   └── generate-lesson.spec.ts           # placeholder-mode generation
│   ├── messaging/
│   │   └── direct-message.spec.ts            # two contexts, mutual-follow, WS
│   └── critical-path.smoke.spec.ts           # the golden journey, tagged @smoke
├── pages/                        # Page Object Model
│   ├── base.page.ts
│   ├── login.page.ts
│   ├── dashboard.page.ts
│   ├── lesson.page.ts
│   ├── practice.page.ts
│   ├── lucy.page.ts
│   └── admin/…
├── support/
│   ├── admin.ts                  # EXISTS — extend
│   ├── fixtures.ts               # EXISTS — extend (catalogue lifecycle)
│   ├── auth.ts                   # NEW — learner login + storageState
│   ├── factories.ts             # NEW — seed users/lessons/progress via REST
│   ├── api-client.ts            # NEW — typed thin REST client for setup/teardown
│   ├── sse.ts                   # NEW — AG-UI event-stream assertions helper
│   └── env.ts                   # NEW — env resolution (local/staging/prod), guards
├── data/                         # static fixtures (sample dataset upload, etc.)
├── playwright.config.ts          # EXISTS — extend (projects, reporters, tags)
└── README.md                     # how to run, patterns, gotchas
```

**Rules:** one journey per file; page objects never contain assertions about *business meaning*
(they expose locators + actions, specs assert); `support/` is the only place that talks to the
REST API directly.

---

## 7. Test categories

Tailored to Praxis924's actual surfaces. **P0** = in the merge-gating suite from day one;
**P1** = fast-follow; **P2** = later.

| # | Category | Example journeys | Priority | Praxis924 notes |
| --- | --- | --- | --- | --- |
| 1 | **Authentication** | login, register (uniform response), forgot/reset, refresh, **session revocation on password change**, verified-email gate | **P0** | Auth was just hardened — `tv` revocation, `login_guard`, uniform `/register`. E2E must lock these in; a regression here is a security regression. |
| 2 | **Profile / settings** | edit profile, change password, change email (invalidates verify links) | P1 | Email change must invalidate outstanding tokens — assert old link fails. |
| 3 | **Learning** | browse `/learn` → open technology → framework → **lesson viewer** (4 sections + Sources) → timeline/roadmap | **P0** | Lesson viewer is a focused single-column reader; assert sections render as markdown, Sources present. |
| 4 | **Exercises** | open `/practice/[lessonId]`, answer MCQ, submit, see result; attempt is recorded | **P0** | `/practice` is login-gated and separate from the viewer. Assert `ExerciseAttempt` persisted (via progress API). |
| 5 | **AI — Lucy chat** | open Lucy from a lesson (grounded), send message, receive streamed reply, citations persist, logout | **P0 (placeholder)** | **Tier A (gating):** placeholder mode; assert AG-UI event sequence, non-empty reply, no `[[TOOL]]`/`[[OFF_TOPIC]]` leakage, citations reloaded from DB. **Tier B (non-gating smoke):** real provider, contract-only. |
| 6 | **AI — grading** | submit code challenge → AI grade → pass recorded | P1 (placeholder) | Same two-tier split. |
| 7 | **Admin — authoring** | create technology/domain/framework, generate lesson, fill-gaps, publish | **P0** | Extend existing admin specs. Generation in placeholder mode is instant + deterministic. |
| 8 | **Admin — curriculum planner** | propose → review → approve → apply (the flow just shipped) | P1 | Planner "proposes but never writes" until approved — assert nothing is created on propose. |
| 9 | **Notifications** | follow triggers notification, bell shows it, dismiss, clear-all | P1 | DMs deliberately do **not** create notifications — assert that (a DM does not add a bell item). |
| 10 | **Messaging (DM)** | two mutually-following users, real-time delivery, unread badge, read receipt | P1 | **Two browser contexts + WebSocket.** The one journey that needs multi-context. |
| 11 | **Mock interview** | run a stateless interview turn loop → score | P2 | Placeholder mode gives deterministic scoring. |
| 12 | **Content pool** | admin export → import (idempotent) round-trip | P2 | Can be API-level rather than full browser. |
| 13 | **Payments** (future) | checkout, subscription lifecycle | P2 (future) | Not built yet. When it is: test against provider **sandbox**, never live; never store real cards. Reserved here so the structure anticipates it. |
| 14 | **Responsive / layout** | the existing admin specs' real purpose | P0 | Already covered by desktop + **iPhone-SE (375px)** projects — the width CLAUDE.md's UI rules target. |

---

## 8. Test naming convention

**Files:** `kebab-case.spec.ts`, one journey per file, grouped by category folder. Smoke-tagged
files use `.smoke.spec.ts` or the `@smoke` tag (see below).

**`describe` / `test` titles:** read as a sentence stating *user-observable behavior*, not
implementation:

```
test.describe("Learner — lesson viewer", () => {
  test("opens a published lesson and renders all four sections", …)
  test("shows Sources inline when the lesson is grounded", …)
  test("@smoke completes the golden path: login → lesson → exercise → AI → logout", …)
})
```

**Tags** (Playwright grep-able): `@smoke` (post-deploy subset), `@slow`, `@ai` (needs placeholder
mode / excluded from any live run), `@wip`. Run a subset with `--grep @smoke`.

**Rule:** the title must let a non-engineer reading the HTML report understand what broke. Ban
titles like `test("test lesson 2")` or `test("works")`.

---

## 9. Page Object Model design

**Three layers**, strict separation:

1. **`pages/base.page.ts`** — shared primitives: `goto`, `waitForHydration()` (critical, see below),
   toast readers, nav helpers.
2. **Page objects** — one per screen. Expose **locators + actions**, never business assertions.
   Locators prefer stable hooks in this order: `getByRole` → `data-*` attribute → `getByText`
   (last resort). The existing admin specs already learned this the hard way (a bare-text locator
   silently matched a hidden `<option>` in the domain picker — POMs must encode that lesson).
3. **Specs** — orchestrate page objects and hold **all** `expect()`s about meaning.

```ts
// pages/lucy.page.ts  (illustrative — NOT to be implemented now)
export class LucyPage extends BasePage {
  input = () => this.page.getByPlaceholder("Ask Lucy…")
  send  = () => this.page.getByRole("button", { name: "Send" })
  lastMessage = () => this.page.locator("[data-lucy-msg]").last()

  async ask(text: string) {
    await this.input().fill(text)
    await this.send().click()
  }
}
// spec asserts contracts; the page object just drives.
```

**Two Praxis924-specific base helpers are mandatory:**

- **`waitForHydration()`** — the auth store reads `localStorage` synchronously and pages gate the
  first render behind a `mounted` flag (React #418 territory). Locators must wait for hydration,
  not just `domcontentloaded`. This is not theoretical: `loginAsAdmin` already carries a
  **hydration-revert workaround** (a `fill()` before React mounts gets silently reverted on WebKit).
  The base page centralizes that so every POM inherits it.
- **`sse.ts` assertion helper** — captures the AG-UI event stream and asserts the *sequence*
  (`RUN_STARTED` → `TEXT_MESSAGE_START` → `…CONTENT` → `…END` → `RUN_FINISHED`) and that the
  tool marker never reaches the DOM. This is the only sane way to assert a streaming AI reply.

---

## 10. Data management

### 10.1 Test users

- **Admin:** already solved — `adminCredentials()` reads `ADMIN_EMAIL`/`ADMIN_PASSWORD` from the
  git-ignored `.env`; the backend seeds that admin on startup. Reuse verbatim.
- **Learners:** create via the real `POST /auth/register` (now returns a uniform `201`) **or** a
  **test-only seed factory** (preferred for speed and to bypass email verification). Each spec/worker
  gets a **unique** email (`e2e+<uuid>@praxis.test`) so parallel workers never collide and
  `login_guard`'s per-account throttle never trips across tests.

### 10.2 Fixtures & factories

Extend the **existing** pattern: `createCatalogue`/`destroyCatalogue`/`sweepStaleFixtures` already
provision a technology→domain→framework→lesson tree via REST and clean it up. Generalize into
`support/factories.ts`:

- `seedLearner()` → returns `{ email, password, storageState }`
- `seedPublishedLesson()` → a lesson in `generated`+`published` state (placeholder content)
- `seedProgress(userId, lessonId)` → pre-mark completion for progress-view tests
- `seedMutualFollow(a, b)` → for DM tests
- All factories return **ids** so teardown is exact.

### 10.3 Cleanup

- **Per-run, not per-test where possible:** `beforeAll` seeds, `afterAll` destroys (matches the
  admin specs). Cheaper and less flaky than per-test churn.
- **Idempotent stale-sweep on start** (`sweepStaleFixtures` already does this) so a crashed run
  that skipped teardown doesn't poison the next run — essential because Playwright kills workers on
  hard failures.
- **Namespacing:** all E2E-created rows carry a recognizable marker (email domain `@praxis.test`,
  slug prefix `e2e-`) so a sweep can find orphans without guessing.
- **Never run destructive teardown against prod** (§11) — factories refuse to write when
  `env === "production"`.

### 10.4 ⭐ The AI-determinism strategy (the single most important design choice)

The backend already degrades to **deterministic placeholder content when no LLM keys are set**
(same mechanism that keeps dev working offline). The E2E environment **deliberately sets no LLM
keys**, so:

- Lesson generation is **instant and identical** every run — no DBOS long-wait, no quota.
- Lucy replies are deterministic placeholder text — assertable.
- Grading returns a fixed shape — assertable.
- **Zero LLM spend, zero quota flake.** (Contrast: the `pytest integration` marker hits live
  providers and fails on quota — the exact trap E2E must avoid.)

Assertions therefore target **contracts, not content**: reply is non-empty, event sequence is
correct, no `[[TOOL]]`/`[[OFF_TOPIC]]` marker leaks, citations are persisted and reload from the
DB, error codes are distinct (`429 lucy_daily_limit_exceeded` before a run vs `RUN_ERROR`
`lucy_provider_unavailable` mid-run), latency under a ceiling.

A **separate, non-gating Tier-B smoke** (§7 category 5) may run against *real* providers to confirm
the failover chain is wired — but only manually/scheduled, contract-only, never in the merge gate.

---

## 11. Environment strategy

```mermaid
flowchart LR
  Local["LOCAL<br/>docker compose up<br/>no LLM keys<br/>writes freely"] -->|same specs| CI["CI (ephemeral)<br/>compose in GitHub Actions<br/>no LLM keys<br/>full gate suite"]
  CI --> Staging["STAGING (recommended, missing today)<br/>prod-like, safe to write<br/>full suite + Tier-B smoke"]
  Staging --> Prod["PRODUCTION<br/>@smoke only, READ-MOSTLY<br/>synthetic monitor"]
```

| Env | How the app runs | LLM keys | Which tests | Data writes |
| --- | --- | --- | --- | --- |
| **Local** | `docker compose up` (or native) | **none** (placeholder) | anything, headed/debug | free |
| **CI** | Compose spun up inside the Actions job | **none** | full gating suite | ephemeral, thrown away |
| **Staging** ⚠️ | *does not exist yet* — prod-like box or ephemeral env | test keys OK | full suite + Tier-B live-AI smoke | free |
| **Production** | the live EC2 | real | **`@smoke` subset only**, **read-mostly** | **forbidden** except a dedicated sandbox user |

**The critical environment gap:** Praxis924 has **no staging** — `main` deploys straight to prod
(documented in project-plan §5.5). This blueprint's phasing assumes that and works around it (CI
runs against an ephemeral compose stack, prod gets only read-mostly smoke), **but the strong
recommendation is to stand up a staging/ephemeral environment** (§24 Phase 2). Until then,
prod-targeted tests must be *non-mutating* — a smoke test that registers a throwaway user is
acceptable only with a dedicated, clearly-marked sandbox account and cleanup; anything that could
touch real learner data is banned.

**Prod-safety guard (design):** `support/env.ts` resolves the target and, when
`target === "production"`, **hard-disables** every factory write and refuses any spec not tagged
`@smoke`. A prod run that tries to seed data throws before touching the network.

---

## 12. Secrets management

- **Never commit secrets.** Follows the existing rule — `adminCredentials()` reads from the
  git-ignored `.env` or the environment; there is no literal in the repo. E2E inherits this.
- **Local:** the repo-root `.env` (already present for the app) supplies `ADMIN_EMAIL/PASSWORD`;
  E2E reads the same file.
- **CI:** GitHub Actions **secrets** for `ADMIN_EMAIL`/`ADMIN_PASSWORD` and any test-only tokens.
  The gating suite needs **no LLM keys** (placeholder mode) — a feature, not a limitation: fewer
  secrets in CI = smaller blast radius.
- **Tier-B live-AI smoke** (non-gating) needs a provider key — store as a separate secret, used
  only by the manually/scheduled job, never by the PR gate.
- **Prod synthetic monitor** needs a dedicated **sandbox account** credential (its own secret),
  never a real admin. Rotate on the same cadence as other secrets.
- **`PLAYWRIGHT_BASE_URL` / `PLAYWRIGHT_API_URL`** are config, not secrets — set per environment.

---

## 13. Reporting

Playwright's reporter stack, layered:

| Output | Purpose | When |
| --- | --- | --- |
| **`list`** reporter | live console feedback | always |
| **HTML report** (`retain-on-failure` config already present) | human-readable, links each failure to its trace/screenshot/video | CI + local |
| **JUnit XML** | machine-readable → GitHub Actions test summary / PR annotations | CI |
| **JSON** | programmatic post-processing (trend dashboards, flake tracking) | CI (optional) |
| **Screenshots** | `only-on-failure` (already configured) | on failure |
| **Video** | `off` by default; `retain-on-failure` for the smoke/prod tiers where a re-run is expensive | opt-in per project |
| **Trace Viewer** (`trace: retain-on-failure`, already configured) | **the primary debugging tool** — time-travel through DOM, network, console per action | on failure |

**Artifacts in CI:** upload the HTML report + `trace.zip` + screenshots as build artifacts on
failure (retention ~7–14 days). A reviewer opens `trace.zip` in `npx playwright show-trace` and
sees exactly what the browser saw.

**Console + network capture:** the base page attaches `page.on("console")` and `page.on("response")`
listeners; on failure the collected console errors and non-2xx responses are dumped into the report,
so an AI/SSE failure shows the actual `RUN_ERROR` payload and the failing request, not just a timeout.

---

## 14. Failure analysis

A defined triage path so a red build is diagnosed in minutes, not hours:

```mermaid
flowchart TD
  F["Spec failed"] --> Q1{Reproduces locally<br/>headed?}
  Q1 -->|No| Flake["Suspect flake →<br/>open trace.zip, check for<br/>race/hydration/network timing"]
  Q1 -->|Yes| Q2{App bug or<br/>test bug?}
  Q2 -->|Console/network error<br/>in report| AppBug["App regression →<br/>file issue, the E2E did its job"]
  Q2 -->|Locator/timing in<br/>test only| TestBug["Fix the spec/POM"]
  Flake --> Retry["retries:1 in CI catches<br/>true one-offs; recurring flake →<br/>quarantine with @wip + issue"]
```

**Rules of the road:**
- **Trace first, logs second.** Every failure ships a trace; open it before theorizing.
- **Flake budget = near zero.** `retries: 1` (already set) absorbs cosmic-ray flake; anything that
  fails *repeatably-intermittently* gets `@wip`-quarantined **with a tracking issue** the same day —
  a muted-by-neglect suite is worse than no suite. This mirrors the project's own memory:
  *"instrument the running browser; don't reason about browser bugs."*
- **AI-flow failures:** because placeholder mode is deterministic, an `@ai` Tier-A failure is a
  **real regression** (the contract broke), never "the model had a bad day." That certainty is the
  whole point of §10.4.
- **Attribution to a step:** because each journey is a sequence of named page-object actions, the
  failing `expect` names the step ("exercise did not record attempt"), not a line number in a monolith.

---

## 15. Parallel execution strategy

The **central tension**: parallelism is fast, but Praxis924's admin/catalogue tests mutate shared
server state, and `login_guard` throttles repeated logins **per-account and per-IP** — naive
parallelism self-throttles and self-corrupts.

**Design:**

| Suite | Parallelism | Why |
| --- | --- | --- |
| **Admin / catalogue-mutating** | `workers: 1` (already set) | share one DB; must not race. Keep serial. |
| **Learner journeys (read-mostly, per-user)** | `fullyParallel: true`, N workers | each worker seeds its **own** learner (`seedLearner()`), so no shared state and no login-throttle collision. |
| **DM (multi-context)** | its own worker | two contexts, but self-contained. |

**Anti-throttle measures (mandatory):**
1. **Reset the throttle before a run** — call `login_guard.reset_all()` (exists) via a test-only
   admin route *or* flush the Redis test DB in `globalSetup`. This is the E2E analogue of the
   `_reset_login_guard` autouse fixture already in `conftest.py`.
2. **Reuse `storageState`** — log a learner in **once** per worker, save `storageState`, and reuse
   it across that worker's specs instead of re-logging-in each test. Fewer logins = no throttle, and
   much faster.
3. **Unique emails per worker** so per-account counters never overlap.

**Sharding (CI scale):** Playwright's `--shard=1/3` splits specs across parallel CI jobs when the
suite grows; each shard gets its own ephemeral stack. Not needed until the suite is large.

---

## 16. CI/CD integration strategy

*Design only — describes how it would wire in, no workflow is created here.*

### 16.1 The gating job (on PR / push)

A new job in `ci.yml` (conceptually), alongside the existing `backend` / `frontend` / `docker`:

```mermaid
flowchart LR
  A["PR opened"] --> B["docker compose up<br/>(db, redis, backend, frontend)<br/>NO LLM keys"]
  B --> C["wait for /health/ready"]
  C --> D["globalSetup:<br/>login_guard.reset + seed"]
  D --> E["playwright test<br/>(full gate suite, placeholder mode)"]
  E -->|pass| G["✅ merge allowed"]
  E -->|fail| H["❌ upload HTML report + trace.zip<br/>block merge"]
```

Key points:
- Reuses the **existing images/compose** — the app already builds and pushes to GHCR in CI, so the
  E2E job pulls the just-built images and runs the *actual* artifact, not a re-build.
- **No `webServer` in Playwright** (config already reflects this) — the stack is the compose stack,
  so there is exactly one build under test.
- **No LLM keys** in this job — deterministic, free, fast.
- Becomes a **required status check** for merge to `main` once stable (start non-blocking to build
  confidence — §23).

### 16.2 Post-deploy smoke (on deploy)

The existing `deploy.yml` already health-checks `/health` and `/` after `docker compose up`. Extend
that gate (design) with a **`@smoke` Playwright run against the live box** (`PLAYWRIGHT_BASE_URL=https://<prod>`),
**read-mostly**, using the sandbox account. If the golden journey fails, the deploy is marked failed
and (Phase 3) alerts fire. Note the CD reality: it is **branch-gated and has no auto-rollback**
(project-plan §5.5), so smoke is *detection*, not prevention — its value is telling you *immediately*
that a green deploy actually broke login.

### 16.3 What it does **not** do

- Does not add LLM keys to the gate.
- Does not run the full suite against prod (only `@smoke`, read-mostly).
- Does not block deploy on Tier-B live-AI smoke (non-gating by design).

---

## 17. Manual execution

Everything a developer needs, via npm scripts in `frontend/package.json` (the repo already has
`test:e2e`, `test:e2e:ui`, `test:e2e:desktop`). Target end-state (design):

| Intent | Command |
| --- | --- |
| Run **everything** (against a running stack) | `npm run test:e2e` |
| Run **one suite** | `npx playwright test e2e/journeys/auth` |
| Run **one test** | `npx playwright test -g "renders all four sections"` |
| **Smoke only** | `npx playwright test --grep @smoke` |
| **Debug mode** (step through) | `npx playwright test --debug` |
| **UI mode** (time-travel, watch) | `npm run test:e2e:ui` |
| **Headed** (watch the browser) | `npx playwright test --headed` |
| **Headless** (default) | `npm run test:e2e` |
| **Desktop only / Mobile only** | `--project=desktop` / `--project=mobile` |
| **Against staging/prod** | `PLAYWRIGHT_BASE_URL=https://… npx playwright test --grep @smoke` |
| **Open last report** | `npx playwright show-report` |
| **Open a trace** | `npx playwright show-trace trace.zip` |

**Precondition (already true today):** the stack must be running (`docker compose up`) — the config
deliberately has no `webServer` so it never accidentally tests a *different* build than the one up on
port 3000. The README documents this so no one wastes an hour on a port collision.

---

## 18. Future scheduled monitoring

*Design only. No implementation.*

**Goal:** answer "is production working *right now*, for a real user?" continuously — the piece the
project-plan flags as a **Critical, beta-blocking** gap ("Production observability/alerting — none today").

```mermaid
flowchart LR
  Cron["Scheduled trigger<br/>(GitHub Actions cron, every N min<br/>or external uptime service)"] --> Run["Playwright @smoke<br/>headless, sandbox user<br/>READ-MOSTLY against prod"]
  Run -->|pass| OK["record green"]
  Run -->|fail| Alert["→ Alerting (§19)"]
  Run --> Store["store trace/screenshot<br/>for the failing run"]
```

**Design choices:**
- **Reuse the same `@smoke` specs** — one definition of "the golden journey," run in three places
  (PR gate, post-deploy, scheduled monitor). No divergence.
- **Read-mostly + sandbox account.** The monitor may log in and browse; it must not create real
  data. The prod-safety guard (§11) enforces this.
- **Cadence:** every 5–15 min is plenty for a solo-operator app; tighter cadence costs CI minutes
  for little gain. Start at 15 min.
- **Two implementation options** to decide later: (a) **GitHub Actions `schedule:` cron** running the
  headless smoke — zero new infra, but Actions cron can be delayed under load; or (b) an **external
  synthetic-monitoring service** (Checkly/Better Uptime/UptimeRobot with a scripted check) — more
  reliable timing, small cost. Recommendation: start with (a), graduate to (b) if timing matters.
- **Complements, not replaces, real observability.** Synthetic monitoring proves the *outside-in*
  journey; it does not replace structured logs/metrics/traces (a separate §4 backlog item). Both are
  needed: synthetic tells you *that* it broke, observability tells you *why*.

---

## 19. Alerting strategy

*Design only. Future.*

| Channel | Use | Priority |
| --- | --- | --- |
| **Discord / Slack webhook** | primary — a bot posts "🔴 Prod smoke failed: step *login* — [trace]" to a channel | recommended first (free, instant, mobile push) |
| **Email** | secondary / digest — daily green/red summary; immediate on sustained failure | easy fallback |
| **GitHub issue (auto-filed)** | durable record — the monitor opens/updates an issue on repeated failure so it isn't lost in chat scrollback | nice-to-have |

**Design principles:**
- **Alert on the journey, not the metric.** "A real user cannot log in" is worth a push
  notification; CPU at 60% is not.
- **De-dupe & debounce.** Alert on *transition* (green→red) and on *sustained* failure (N
  consecutive), never every run — the 15-min monitor must not spam 96 messages/day for one outage.
- **Include the trace link** so triage starts with evidence.
- **One severity that matters at this stage:** "prod golden path is down." Keep it binary until the
  app has real traffic; graded severities are premature.
- Ties into the same secret-managed webhook the app could later use for other ops alerts.

---

## 20. Cost analysis

| Cost | Estimate | Notes |
| --- | --- | --- |
| **CI minutes (gate)** | ~+3–6 min per PR | spin up compose + run ~15–25 specs, placeholder mode (no LLM latency). Parallel learner specs keep wall-clock down. |
| **CI minutes (post-deploy smoke)** | ~+1–2 min per deploy | ~5 `@smoke` specs against the live box. |
| **CI minutes (scheduled monitor)** | ~1–2 min × (4/hr) ≈ **~120–240 min/day** | the biggest recurring cost; tune cadence. External service offloads this off GitHub minutes. |
| **LLM spend** | **$0** for the gate (placeholder mode) | only Tier-B live-AI smoke costs tokens, and it is rare/manual. |
| **Artifact storage** | small — traces/screenshots **only on failure**, 7–14 day retention | video off by default keeps this tiny. |
| **Maintenance effort** | **the real cost** — realistically ~0.5–1 day/month | keeping locators/POMs current as UI changes, quarantining flake, extending journeys. Budget it or the suite rots. |

**Cost-control levers:** placeholder mode (no LLM $), failure-only artifacts, video off, `workers`
tuned, monitor cadence at 15 min, sharding only when the suite is large. The dominant cost is
**human maintenance**, which is why §21/§23 emphasize starting small and non-gating.

---

## 21. Risks

| # | Risk | Likelihood | Impact | Mitigation |
| --- | --- | --- | --- | --- |
| R1 | **Flaky tests erode trust → suite gets muted** | High | High | data-attribute locators, `storageState` reuse, `retries:1`, same-day `@wip` quarantine + issue, trace-first triage. |
| R2 | **AI non-determinism makes assertions impossible** | High if done naively | High | **placeholder mode** (§10.4) — assert contracts, not content. This is the whole design's keystone. |
| R3 | **`login_guard` self-throttles parallel runs** | Medium | Medium | `reset_all()` in globalSetup, unique per-worker emails, `storageState` reuse (§15). |
| R4 | **No staging → prod tests risk real data** | Medium | **High** | prod-safety guard hard-disables writes when `target=production`; `@smoke` read-mostly + sandbox account; recommend standing up staging (§24). |
| R5 | **Hydration timing flake (React #418, WebKit revert)** | Medium | Medium | `waitForHydration()` in base page; the revert workaround already proven in `loginAsAdmin`. |
| R6 | **DBOS async generation makes tests wait/timeout** | Medium | Medium | placeholder generation is instant; where real generation is unavoidable, poll `generation_status` with a bounded timeout, don't sleep. |
| R7 | **Maintenance debt as UI evolves** | High over time | Medium | POM isolation (one place to fix a locator), thin E2E layer, budget maintenance time. |
| R8 | **CD has no rollback → smoke detects but can't prevent** | Certain (current infra) | Medium | treat smoke as fast detection + alert; pair with the (separate) backups/rollback backlog items. |
| R9 | **Scheduled monitor spams alerts** | Medium | Low | debounce on transition + sustained failure (§19). |
| R10 | **Secrets leak via CI logs/artifacts** | Low | High | no LLM keys in the gate; sandbox (not admin) creds for prod; Playwright masks nothing automatically — never `console.log` a token in a helper. |

---

## 22. Tradeoffs

- **Placeholder mode vs real AI in the gate.** *Chosen: placeholder.* Buys determinism, speed, and
  $0 cost; loses "did the real provider chain work" — recovered by a separate non-gating Tier-B smoke.
  The alternative (live AI in the gate) was rejected because the `integration` marker already proves
  it produces quota-driven flake.
- **Serial admin tests vs full parallelism.** *Chosen: serial for state-mutating admin, parallel for
  per-user learner journeys.* Loses some speed on the admin suite; buys correctness. Non-negotiable
  given shared-DB mutation.
- **E2E depth vs maintenance cost.** *Chosen: thin, high-value journeys only.* A giant E2E suite that
  re-tests business rules better covered by `pytest` would be slow and brittle. Push logic down the
  pyramid.
- **GitHub Actions cron vs external monitor.** *Chosen: start with Actions cron.* Zero new infra;
  accept slightly unreliable timing until it matters, then graduate to a paid synthetic service.
- **Gating vs advisory (initially).** *Chosen: land non-gating first, promote to required once
  stable.* Loses immediate enforcement; buys team trust and avoids blocking merges on a young, still-
  flaky suite (§23).
- **Video on vs off.** *Chosen: off by default, on for smoke/prod.* Trace Viewer already gives
  time-travel; video is redundant storage for the gate but worth it where a re-run is costly.

---

## 23. Migration plan

Because Playwright is **already in the repo**, this is adoption/expansion, not migration — and it is
designed to **not disrupt development**:

1. **Reorganize, don't rewrite.** Move the 4 existing admin specs into `e2e/journeys/admin/`,
   extract shared helpers into `support/`. Behavior-neutral. (No new coverage yet.)
2. **Add the learner auth + factory layer** (`support/auth.ts`, `factories.ts`) reusing the existing
   fixture pattern. Still no gating.
3. **Write the golden-path `@smoke` journey** (login → lesson → exercise → AI → logout) against local
   placeholder mode. Run it **manually** for a week; fix flake.
4. **Add the CI gate job — non-blocking first** (`continue-on-error` conceptually): it runs on every
   PR and reports, but does not block merge. Watch the flake rate for ~1–2 weeks.
5. **Promote to a required check** once green-rate is consistently high. *Now* it gates merges.
6. **Add post-deploy `@smoke`** against prod (read-mostly, sandbox user).
7. **Add the scheduled monitor + alerting** (Phase 3).
8. **Backfill categories** (§7) P1→P2 opportunistically, ideally **regression-first**: every future
   bug that reaches a user gets a Playwright test before it's closed, so the suite grows where pain is.

**Non-disruption guarantees:** steps 1–4 never block anyone; the gate only becomes required after it
has *earned* trust; the whole system is additive to `ci.yml`/`deploy.yml`, changing no existing job.

---

## 24. Recommended roadmap

| Phase | Scope | Exit criterion |
| --- | --- | --- |
| **Phase 1 — Foundation & gate** | Reorg existing specs; auth+factory layer; **golden-path `@smoke`** + core P0 journeys (auth, learning, exercise, Lucy-placeholder, admin-generate); CI job **non-blocking → required**; placeholder-mode determinism; `login_guard` reset + `storageState`. | Golden path + P0 journeys green & stable in CI; required check on `main`. |
| **Phase 2 — Breadth & staging** | P1 categories (profile, planner, notifications, grading, DM multi-context); **stand up a staging/ephemeral env**; **post-deploy `@smoke`** against prod (read-mostly). | Staging exists; deploys are smoke-verified; P1 covered. |
| **Phase 3 — Production monitoring & alerting** | Scheduled synthetic monitor (`@smoke`, read-mostly, sandbox); Discord/Slack + email alerting with debounce; auto-filed issues. | Prod outage in the golden path pages you within ~15 min with a trace. |
| **Phase 4 — Depth & polish** | P2 categories (interview, content-pool, payments-when-built); **visual regression** (opt-in golden images); accessibility assertions (axe); Tier-B live-AI smoke on a schedule; flake dashboard from JSON reports. | Broad coverage; visual + a11y nets; measured flake rate trending down. |

Phases are independently valuable and can pause between them (the whole point of freezing the design
now). Phase 1 alone closes the headline gap ("a deploy can go green while login is broken").

---

## 25. Pre-implementation checklist

Everything that must be true/decided **before** writing the first new spec:

**Decisions to confirm**
- [ ] Confirm **placeholder mode** is the gating-suite AI strategy (vs. mocked provider vs. live).
- [ ] Confirm **Playwright** (already implied by the existing setup) — no tool bake-off needed.
- [ ] Decide **staging now vs later** (Phase 2 assumes later; earlier is better).
- [ ] Decide monitor transport: **GitHub Actions cron** first vs external service.
- [ ] Decide alert channel: **Discord/Slack webhook** target.

**Environment & access**
- [ ] A dedicated **sandbox account** for prod smoke/monitor (never a real admin).
- [ ] `ADMIN_EMAIL`/`ADMIN_PASSWORD` available as **CI secrets**.
- [ ] Confirm CI can `docker compose up` the just-built GHCR images and reach `/health/ready`.
- [ ] A **test-only route or Redis-flush hook** to call `login_guard.reset_all()` in `globalSetup`
      (or document flushing the Redis test DB).
- [ ] `PLAYWRIGHT_BASE_URL` / `PLAYWRIGHT_API_URL` values per environment.

**Design artifacts to produce at implementation time**
- [ ] `support/env.ts` prod-safety guard spec (refuse writes when `target=production`).
- [ ] `support/factories.ts` factory list finalized (learner, published lesson, progress, mutual-follow).
- [ ] `pages/base.page.ts` `waitForHydration()` + console/network capture contract.
- [ ] `support/sse.ts` AG-UI event-sequence assertion contract.
- [ ] The canonical **`@smoke` golden-path** spec definition (the one journey run in all 3 places).
- [ ] `e2e/README.md` (how to run; the "stack must be up / no webServer" gotcha; the placeholder-mode rule).

**Guardrails**
- [ ] E2E gate job added **non-blocking first**; promotion-to-required criteria written down.
- [ ] Flake policy written (`@wip` quarantine + same-day issue).
- [ ] Artifact retention (7–14 days) and "no token in logs" rule documented.
- [ ] Confirm nothing in this system writes to prod except the sandbox-account smoke path.

---

### Appendix A — Current-state inventory (as of 2026-07-24)

| Asset | Location | State |
| --- | --- | --- |
| Playwright config | `frontend/playwright.config.ts` | ✅ desktop+mobile, trace/screenshot on failure, no `webServer` (by design), `workers:1` |
| Admin specs (4) | `frontend/e2e/*.spec.ts` | ✅ domain tree / DnD / breadcrumbs / scoped-create |
| Auth helper | `frontend/e2e/support/admin.ts` | ✅ `adminCredentials()` from `.env`, `loginAsAdmin` w/ hydration-revert guard |
| Fixture lifecycle | `frontend/e2e/support/fixtures.ts` | ✅ `createCatalogue`/`destroyCatalogue`/`sweepStaleFixtures` |
| npm scripts | `frontend/package.json` | ✅ `test:e2e`, `:ui`, `:desktop` |
| Health endpoints | `backend/app/main.py` | ✅ `/health` (liveness), `/health/ready` (DB) |
| CI | `.github/workflows/ci.yml` | ✅ pytest + migration-drift + FE build + docker push — **no E2E job** |
| Deploy gate | `.github/workflows/deploy.yml` | ✅ `/health` + `/` curl + migration preflight — **no smoke journey** |
| Placeholder AI mode | `backend/app/services/llm_service.py` | ✅ deterministic content when no keys — the determinism keystone |
| Throttle reset | `backend/app/services/login_guard.py` | ✅ `reset_all()` exists |
| Staging env | — | ❌ **does not exist** (main → prod directly) |
| Observability/alerting | — | ❌ none (project-plan §4 Critical) |

### Appendix B — The one journey that matters most (golden path)

The `@smoke` spec that runs in all three places (PR gate, post-deploy, scheduled monitor):

```
open site → login → dashboard loads → open learning path → open lesson
→ start exercise → submit answer → receive AI response (placeholder/contract)
→ (assert progress recorded) → logout
```

If this passes, the app is usable end-to-end. If any step fails, the report names the step, and the
trace shows the frame, the network call, and the console error. That is the entire point of the system.
