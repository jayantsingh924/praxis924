# Changelog

All notable changes to Praxis924 are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

> Praxis924 is no longer a course platform with AI features. It is an AI Mentor Platform
> where curriculum, evidence, a governed skill graph, Mentor OS, and Lucy work together to
> understand each learner and guide deliberate practice.

### Added
- **The Remember page is for revision, not a second summary.** Commands, attributes, names, tips and warnings
  each have their own look, decided from the text, so it works for every technology. All lesson Summaries are
  now a short recap of how the ideas connect, and the content gate refuses one with a list, heading or code.
  The two questions under it are a **Quick recall**: the verdict and the reason show at once, and the answers
  are kept apart from the quiz (`source = "recall"`): no score, no completion, no mastery. The quiz now asks
  every question. Reading and quiz are shown as two separate lines of progress.
- **A lesson is five screens instead of one long page:** Start, Warm-up, Learn, Quiz and Interview
  (`/learn/lessons/<id>?step=quiz`). Nothing is locked, refresh and Back keep the screen, and "Show the
  whole lesson on one page" is still there, now as a revision view with links to each section. Learn is a guided
  walk through Understand, Example and Remember: one part at a time, one Next button, and it carries on at
  the first unread part. While reading, the chapter list is closed, sharing and likes are out of the way, and
  the discussion waits folded after the last part. The quick check is in the page at the end of the reading
  instead of a popup. "Explain code" now sits quietly beside Copy. The quiz moved here from the practice workspace, which keeps
  the coding challenges; old quiz links redirect. The last screen shows the quiz score from the first try,
  with the score after revising beside it (`GET /progress/lessons/{id}/result`). The lesson interview
  itself comes later.
- **"Explain in simpler words" under each heading of Understand and Example (switched off by default).** The
  learner reads it right there; Ask Lucy from it and she is told that exact part. One saved answer serves everyone,
  so most clicks cost nothing. Admins can remove an answer or have it written again. Only `gpt-4o` writes it, the
  model that passed a review of 30 answers; if it is down there is no answer, never another model's. Turn on with
  `EXPLAIN_DIFFERENTLY_ENABLED`; production also needs `ALLOW_PAID_PROVIDERS`. Comparisons and extra examples stay
  closed, because some of theirs were technically wrong: see `docs/plans/explain-differently-plan.md`.
- **One AI allowance for Lucy chat, Explain code and Explain differently**, 50 a day and 10 a minute. A turn is
  now reserved before the AI is called, so several messages sent at once can no longer pass the limit together.
  Explain code used to have no limit; it now has this one, says so when it is reached, and stops while Redis is down.
- **The mock interview works like a real first round.** It asks only about lessons you have finished,
  and stays locked until you finish one. It starts with yes/no and multiple choice, then fill in the
  blanks, answers in your own words with a follow-up, and a coding task. The result shows a score out
  of 100, a score per round, the lessons to revise and every right answer. Replaces the five typed
  questions, and the separate three-question interview on learning paths (`POST /interview/turn`).
- **The skill check shows its work.** It says which question you are on and about how many are left,
  marks each answer right or wrong with the reason, and has an "I don't know this" button. The goal
  page then lists every answer, the verdict per skill, and which lessons came off the plan.
- **Lessons can be found on Google.** Lesson, technology and learning-path pages now have their own
  title, description and canonical link, and their text is in the page's HTML. Before this they all
  named the home page as the original and showed crawlers an empty page. Unknown lessons return a
  real 404. See `docs/features/seo-and-marketing-site.md` §6a.
- **Lucy is continuously present** (Lucy Everywhere Sprint 4, `add-lucy-presence-s4`).
  The mentor no longer disappears between moments. A **mentor timeline** narrates the
  relationship's visible history — lesson completions, mastery milestones, first-time
  challenge solves, readiness updates — composed exclusively from records Mentor OS
  already stores (a re-solve is practice, not a milestone; a deleted referent degrades
  gracefully; a fresh learner gets no fabricated past). A **compact mentor card** follows
  the learner across learn, practice, and progress with today's plan effort and how much
  has already moved; presence greetings are now **framed per surface** (next-lesson on
  learn, evidence on practice, interpretation on progress) from the same unchanged plan;
  and navigation anchors **Lucy by name** with a live badge of today's remaining items.
  Read-only end to end, zero LLM calls; browser-verified on desktop and 375px.
- **The dashboard is now a Mentor Dashboard** (Lucy Everywhere Sprint 3,
  `add-lucy-presence-s3`). Login opens on Lucy, not statistics: a time-of-day greeting
  ("Good morning. Here's today's plan.") over the full daily plan, each item deep-linked
  to its challenge or lesson by the planner's own prescription — judged by the sprint's
  Dashboard Test: *looking only at the dashboard, the learner instantly knows what to do
  today*. Below it, the week narrated from measured evidence ("you put real evidence
  behind X — 4 correct answers"; "Y still needs more evidence", linked to its practice
  page) — activity and standing only, never a trend the engine didn't measure, and a
  silent week produces silence, not guilt. A technology-readiness card ships the ratified
  D-4 formula (rung weight × retrievability, provisional capped at firm), stable between
  rung transitions via a fingerprint cache so the number never jitters, honestly absent
  below three measured skills — and no overall readiness number exists anywhere. A
  deterministic weekly digest (pure counts, absent at zero, no push) closes the loop.
  All read-only (`GET /mentor/home`), zero LLM calls; browser-verified on desktop and
  375px with real API-seeded evidence, nothing mocked.
- **Lucy frames the learning loop** (Lucy Everywhere Sprint 2, `add-lucy-presence-s2`).
  The core loop — lesson, completion, verdict — now carries the mentor's deterministic
  frame. A lesson opens with a past → current → next arc: what the learner finished
  before (honestly softened when they didn't), what today's skills mean for *their*
  evidence (new-ground / fading / needs-work / building tiers, and plain honesty when a
  lesson isn't wired to skills yet), and the next milestone. Completion earns up to three
  explained choices — the lesson's challenge ("the strongest evidence you can give me"),
  the next lesson, and a weak-skill review only when reason codes earn it — none forced,
  none padded. A challenge verdict follows What happened → Why it matters → What next:
  the judge's card untouched, then what the result means for evidence (nothing moves on
  a miss; no guilt), then one composed action. Powered by read-only
  `GET /mentor/lesson-context/{lesson_id}` (taught skills → state views → reason codes +
  first eligible challenge); Lucy is silent-absent on any failure. Browser-verified both
  viewports with the grade route mocked and service workers blocked — the judge is
  provably never re-invoked from tests (Article III). Drive-by: fixed a pre-existing
  hydration mismatch on the practice workspace (auth read pre-mount) and gave the mobile
  Submit button its accessible name.
- **Lucy owns the entry journey** (Lucy Everywhere Sprint 1, governed by the new
  ADR 0023 Presence Constitution). A skippable Lucy welcome introduces the mentor honestly
  ("I don't know you yet — that changes the moment you start"); the onboarding wizard is
  re-presented as a scripted Lucy conversation (same steps, same data, zero LLM calls),
  with a deterministic acknowledgment for every selection; and the first dashboard visit
  carries her starting frame, separating what she knows (the curriculum) from what she
  doesn't (the learner) — the prime directive in copy form: *Lucy never invents guidance;
  she only presents what Mentor OS already knows.* Onboarding's PATCH contract is frozen
  by a browser test; the entry journey is walkthrough-verified on desktop and 375px.
- **Topic Practice — Practice Engine V2's first learner surface** (`add-topic-practice`).
  Skill-first practice discovery at `/practice`: every canonical skill with eligible
  challenges (published lesson + generated problem, non-negotiable), annotated with the
  learner's evidence state and machine-readable reason codes, ordered unsolved-first →
  difficulty → deterministic. Ships under the ratified **Recommendation Policy** (its
  first implementation): copy derives from evidence rungs in one frontend module — a
  learner is never called "weak" below the Firm rung, provisional evidence reads as an
  early signal, every card answers "why am I seeing this?", and a zero-evidence learner
  gets the full explore catalogue, never a blank screen. Every response carries
  `policy_version` + `generated_at` for reproducibility. Read-only end to end — evidence
  still flows only through the existing challenge workspace (deep-linkable now via
  `?challenge=`). Verified by the subsystem's first browser walkthrough (desktop + 375px,
  now permanent e2e infra).
- **Coding-challenge passes now feed the learner model** (`add-challenge-skill-evidence`).
  A challenge carries a canonical skill (`lesson_challenges.skill_id`, derived from its lesson's
  modal assessed exercise skill and re-derived identically on regeneration), and a **passing
  Submit** emits mastery evidence through the single sanctioned writer with challenge-grade
  parameters — making the Mastery rung reachable (INV-17) and assertions non-provisional once a
  learner has demonstrated a skill in code. Lucy's "today focus" may now recommend a practice
  challenge (published + already-generated lessons only) alongside the lesson link. The wire is
  NULL-safe: an untagged challenge grades exactly as before and writes no learner state. Two
  Alembic ALTERs (`fa7bd293c9c0`); backfill via `seed_rest_api_skills.backfill_challenge_skills`.
  **Historical `challenge_attempts` are NOT replayed into mastery state** — evidence begins at
  the wire-up, deliberately. Visible impact is bounded by curriculum skill-tagging coverage
  (6/146 lessons at ship time); the owner-ruled decision is ship-inert, with tagging expansion
  tracked as a separate deliverable.

### Fixed
- **The Remember page hid part of the lesson in 112 of 163 lessons.** It pulled the text apart to make cards and dropped
  every line that did not fit: paragraphs, headings, nested points and code. The text is now rendered once, whole, and
  a card is only a style. Also repaired: two diagrams that could not be drawn and a table cell that was cut off. A new
  browser test compares every published lesson with its source, letter by letter (principle A5, Content Integrity First).
- **The ASP.NET Core lessons did not work as written.** Since .NET 8 `dotnet new webapi` makes no controllers, so the
  learner got a 404; the port was wrong, and the first lesson showed an output its code never returns, which two quiz
  answers repeated. All six lessons now run as written on .NET 9 and 10. The first Example says what to do, why, and
  what to see at each step, and new Examples are written that way.
- **Example pages repeat themselves less.** "Explain in simpler words" appears on at most two parts of a section, and only
  where there are 50 words or more to explain outside code. Code of up to 20 lines is always in view; longer code can be shown and hidden.
- **Code in four lessons showed as plain text, or a whole section showed as raw Markdown.** The lesson source
  had broken code fences: lines that left their indented block, and sections wrapped in one fence. The source is
  repaired, a wrapped answer from the model is unwrapped, and broken fences now fail lesson validation and the
  CI content gate.
- **The logo shows in every email.** It now travels inside the email instead of loading from the site address,
  which is `localhost` on a developer's machine.
- **Only production sends real email.** Elsewhere mail is written to the log, even with SMTP settings present.
  `EMAIL_ENABLED=true` turns on real sending locally; `false` stops it anywhere.
- **Quiz answers are marked by the server.** It used to save whatever verdict the browser sent. An answer
  is marked against the version of the question the learner saw.
- **Skill-check answers no longer complete a lesson,** and a lesson finished from a direct quiz link no
  longer stays "Not started".
- **Offline quiz answers replay in the background again;** the service worker was calling an address that
  does not exist.
- On phones, the "Ask Lucy" button no longer covers page text. It now sits in the middle of the bottom bar.
- Skill-check answers no longer give XP, a streak or activity: being asked is not studying (ADR 0032 D3).
- The dashboard no longer calls met goal requirements "lessons completed".
- Two dashboard requests building today's plan at the same moment no longer end in a 500.
- **The skill check now removes lessons the learner already knows.** It asked one question per
  skill, and one answer could never take a lesson off a plan. It now asks one to three, until the
  answers settle the skill (ADR 0032 D5).
- **A proven skill stays proven.** The plan was judged on faded mastery, so a skill proven today was
  "to learn" again tomorrow. Fading now leads to review only.
- The dashboard no longer closes the skill check after each answer, and says so when every skill is
  proven. "We skipped N lessons" counts lessons; it used to count skills.
- **A first-time learner can register, onboard and start learning without dead ends**
  (`fix-first-learner-onboarding`, the 12 findings of the 2026-12-19 first-learner audit).
  - **Skills.** An approved taxonomy (`app/curriculum_data/skills/*.yaml`, 56 skills,
    aliases such as OOP, pytest and JWT) is seeded idempotently. Every published lesson in an
    onboarding track is tagged. The audit JD now maps 13 of 13 requirements; before, it
    mapped none.
  - **Coverage gate.** The content pool carries `skills.json` and lesson/exercise tags. The
    CI content gate fails on an untagged lesson or on an active skill with no lesson. The
    backend logs a coverage line at startup. Admin Content Gaps lists untagged lessons.
  - **One first step.** The active goal's path decides the next lesson for the dashboard,
    `/learner/resume`, `/goal` and `/roadmap`. The learner roadmap is a projection of that
    path, with no LLM call. Paths are ordered deterministically, and freshers start in
    Foundation material. Only a learner who has not finished onboarding is sent to
    `/onboarding`. A goal Praxis has no lessons for gets an honest `empty_journey` page with
    real next steps.
  - **Onboarding.**
    - Answers, Lucy's welcome, the language choice and the pasted JD are saved as they are
      given, and a returning learner resumes at the first unfinished step.
    - Done creates exactly one goal, even when it is pressed twice at once (a per-learner
      lock), and the goal gets a readable title.
    - Profile writes make no LLM call. Measured finish times: technology goal 0.2 s, JD
      about 6–9 s.
    - Only tracks with at least `ONBOARDING_MIN_TRACK_LESSONS` (5) published lessons are
      offered, each with its lesson count.
  - **Diagnostic.** `GET /diagnostic/plan` reports `in_progress`, `complete` or
    `nothing_to_assess`, and "All set" is shown only when the status is `complete`.
  - **Email.**
    - Public `POST /auth/verify-email` and `/auth/verify-email/resend`: a link works signed
      out, and a link for another account is refused with a message.
    - An unverified login returns `EMAIL_UNVERIFIED`, and the register and login pages show
      a check-your-inbox screen.
    - In production the backend refuses to start without `SMTP_HOST` unless
      `REQUIRE_SMTP_IN_PRODUCTION=false`.
  - **Acceptance.** `python -m app.scripts.first_learner_walkthrough` (run inside the
    backend container) replays the audit with fresh learners and deletes them afterwards.

### Security
- **Auth hardening pass.** A review of `auth.py`, `deps.py`, `config.py` and the nginx config found the
  contact form well defended and login essentially undefended. Eight findings, closed here. Regression
  tests in `backend/app/tests/test_auth_hardening.py` — every one of these is invisible in normal use,
  so nothing but a test reveals when a control is removed.
  - **Login had no brute-force protection at all.** The only limit was nginx's global 20r/s across all
    of `/api/`, which allows on the order of a million password guesses a day from one IP. Now a
    Redis-backed throttle (`services/login_guard.py`) counts failed attempts per-account **and** per-IP,
    checked *before* bcrypt — otherwise an attempt flood is also a cheap CPU-exhaustion vector. The
    per-account limit is tight (8); the per-IP limit is deliberately loose (50) because an office or
    mobile carrier puts hundreds of legitimate users behind one address. **Fails open** when Redis is
    down: the counter is a cache, not a system of record, and failing closed would turn a Redis blip
    into a total login outage.
  - **Nothing revoked a token, ever.** `reset_password` changed the hash but left every outstanding
    access and refresh token valid — so the canonical incident response ("someone's in my account, I
    changed my password") did not evict the attacker, who kept a refresh token and could roll it
    indefinitely. Tokens now carry a `tv` (token-version) claim checked in `get_current_user`,
    `get_optional_user` **and** `/refresh`. A token with no `tv` reads as version 0, matching the
    column default, so deploying this does not sign out every live session.
  - **Password-reset links were replayable** for their full hour — a link leaked via a forwarded email
    or a mail scanner's logs was repeatable account takeover. Redeeming one now bumps `token_version`
    past the version stamped in the link, making it single-use.
  - **`/register` was an account-enumeration oracle** (`400 "The user with this email already exists."`),
    which made the careful uniform response in `/forgot-password` pointless — you just probed the other
    endpoint. It now returns an identical `201` either way and notifies the address owner by email.
  - **Email verification was sent but never enforced**; anyone could register with someone else's
    address and use the account fully. Now gated behind `REQUIRE_VERIFIED_EMAIL_FOR_LOGIN` (default
    off — it hard-depends on working SMTP), with pre-existing accounts grandfathered as verified and
    the seeded admin marked verified so enabling it cannot lock the operator out of their own console.
  - **Password policy was `min_length=8`** — "password" and "12345678" both passed. Now one shared
    validator (`core/passwords.py`) used by *every* path that sets a password; a stricter sign-up rule
    than reset rule is worthless, since an attacker uses the weaker door. Length plus a
    breach-corpus blocklist over composition mandates, which push people toward `Password1!`.
  - **The CSP was decorative** (`default-src 'self' http: https: … 'unsafe-inline' 'unsafe-eval'`
    blocks nothing). Replaced with an enforcing policy. **HSTS remains deliberately commented out**:
    it belongs in the certbot-generated `:443` block, and `max-age` is a one-way door — ship it with a
    broken cert and visitors are locked out until it expires.
  - **`/docs`, `/redoc` and `openapi.json` were unconditionally public**, handing over the full admin
    route map. Forced off when `ENV=production`, `openapi_url` included — hiding only the Swagger UI
    leaves the schema downloadable and defeats the point.
- **Refresh-token lifetime cut from 7 days to 3.** Tokens live in `localStorage`, so a refresh token is
  what any XSS is after, and its lifetime is exactly how long a theft stays useful.

### Changed
- **The build journal is rewritten around current features.** 18 posts replace the 33 from July;
  links to retired posts redirect. Each post carries an Instagram carousel: 1080×1350 slides drawn
  at build time, a caption to copy, the phone's share sheet, and a zip on desktop. Posts are now in
  the sitemap with their own link cards, and articles no longer ship in the landing page's bundle.
  See `docs/features/build-journal.md`.
- **BREAKING — `POST /auth/register` no longer returns the created user.** It returns
  `{"message": …}`, identical whether or not the address is already registered; echoing the account
  back is what made the endpoint an enumeration oracle. The only consumer discarded the body already.

### Added
- **Mentor OS — a persistent, evidence-based mentor engine — shipped its v1 reference implementation.**
  See `docs/architecture/subsystems/mentor-os.md` for the full pipeline and ownership map; ADRs 0018
  (+ Amendment 1), 0019, 0020. Turns exercise attempts into a durable, per-skill mastery model, diagnoses
  *why* a skill is weak (prerequisite-first — the one move a generic chatbot can't make, because it has
  no prerequisite graph), plans the smallest useful next action, and lets Lucy present it as an ongoing
  relationship instead of a stateless reply. Dormant by default: with no skill-tagged content, Lucy is
  honestly "warming up."
  - **The engine**: BKT × exponential-decay mastery (`mastery_service`, single writer
    `mastery_repository.apply_attempt_evidence` — AST-enforced, INV-A), prerequisite-first diagnosis
    (`diagnosis_service`), a deterministic daily planner cached per UTC day (`planner_service`), an
    append-only Observe log (`mentor_events`), and a silence-default Restraint Gate for future proactive
    pushes (built, feature-flagged off pending a real producer).
  - **The skill graph is a two-level model** (ADR 0018 Amendment 1): a skill is a *transferable
    competency*, not a framework or a lesson action. Canonical skills are global and accumulate evidence
    from every framework, so mastery transfers by construction; framework-specific skills stay local.
    Canonical skills are deliberately kept extremely stable — a new framework contributes evidence to
    existing nodes, almost never a new one.
  - **Lucy's presence** (`GET /mentor/presence`, `LucyPresence` on the dashboard + an app-wide floating
    indicator) renders Mentor OS output only — she computes no intelligence. A focus item names the
    weak skill, explains why, and links to a real lesson to act on it; a blocked skill redirects to the
    deepest unmet prerequisite instead of surfacing its symptom.
  - **Activated end-to-end on `Building REST APIs with FastAPI`** (dev): 5 canonical skills, 60 exercises
    tagged as evidence, browser-verified — a real learner's attempts produce a real plan, a milestone
    celebration, and a clickable path back into the lesson that needs it.
  - **`backfill_mastery_state`**: an idempotent, replay-only rollout tool — reconstructs
    `learner_skill_state` from attempt history predating a curriculum's skill-tagging, so existing
    learners get meaningful state immediately instead of restarting cold. Never modifies attempts.
  - Deferred by decision: proactive push producers + flipping the Restraint Gate on (Phase B), the LLM
    prose layer over Lucy's (currently deterministic) copy, and the presence card on `/learn` +
    `/progress` (the floating indicator already covers them; coordinated with the LX redesign in flight).
- **Lucy became an agent.** `openspec/changes/upgrade-lucy-agentic`, phases 0-4. An audit against the
  intended 8-step roadmap found roughly half unbuilt — and the missing half was the half that made
  Lucy an agent rather than a prompt wrapper. Shipped in dependency order so every LangGraph-independent
  win landed first:
  - **AG-UI event stream.** Lucy's transport carried ONE untyped field (`data: {"t": token}`) plus an
    ad-hoc trailing object — no event taxonomy, no message lifecycle, no tool-call channel, so nothing
    interactive had anything to attach to. Now typed: `RUN_STARTED`, `TEXT_MESSAGE_START/CONTENT/END`,
    `CUSTOM`, `RUN_FINISHED`, `RUN_ERROR`. **BREAKING** for the stream's one consumer, which shipped in
    the same deploy. `services/stream.ts` remains only for explain-code.
  - **LangGraph turn runtime + four read-only tools** (`search_curriculum`, `recent_mistakes`,
    `find_practice_exercise`, `current_progress`), with a hard per-turn LLM call budget.
  - **The 7-step error-correction protocol** (3/7 → 7/7). Steps 6 and 7 were not merely unprompted
    before — they were impossible: the only lookup was a single attempt by id.
  - **Clickable curriculum citations**, backend-derived and persisted (`ChatMessage.references`).
  - **Per-learner daily limits** (fail-open), **off-topic refusal**, **learning-phase tone**, a real
    API path for the previously-unreachable `style_hint`, and a **global floating Lucy launcher**.
  - Deferred by decision: **MCP exposure and DeepEval** (phase 5). Lucy's answer *quality* therefore
    remains unmeasured — a known, accepted gap.

### Fixed
- **Lucy's system prompt could be hijacked by a learner.** Both paths that build it interpolated
  untrusted text — the learner's own submitted exercise answer, and LLM-generated curriculum text —
  behind a literal `---` delimiter the learner could simply close and then issue their own
  instructions into. Replaced with a marker that is stripped from the content itself plus an
  instruction-hierarchy preamble. Deliberately deterministic: `llm_service` keys its response cache on
  `sha256(messages)`, so a per-call nonce would have made every cache lookup miss.
- **Unbounded chat history was a latent 429.** Lucy re-sent the entire transcript every turn against
  providers this codebase documents as TPM-fragile. Now capped by **token budget, not message count**
  (one long code paste blows a count-based cap), with overflow collapsed into a summary written once
  and reused verbatim.
- **Quota exhaustion was indistinguishable from a crash.** `stream.ts` discarded `res.status`, so a
  429 — this project's most common failure — rendered as the same "couldn't respond" text as a bug.
  Errors now carry machine-readable codes and the client branches on them.
- **`/roadmap` and `/progress` hydration mismatch (React #418).** Both branched on `useAuthStore`'s
  `token` with no `mounted` gate, so the server rendered the GuestWall while the client's first paint
  rendered the real page. The trap was already documented in `CLAUDE.md`; these two pages just never
  got the fix.
- **The LangChain lesson tutor was dead code pretending to be alive.** `tutor_chain.py`,
  `lc_setup.py` and `lesson-tutor.tsx` were imported by nothing, no tutor route existed at all, and
  yet `specs/tutor` described two live endpoints while `CLAUDE.md` and `PROJECT_STATUS.md`
  contradicted each other about it. Deleted, along with five unused LangChain provider packages.

### Changed
- **Native LangChain provider classes are now banned outside `llm_service.py`, enforced by an
  AST check in CI.** `lc_setup._build_llm()` bound one provider at build time and silently discarded
  everything `_chat()` does per call — the Groq → NVIDIA → Gemini → HF failover, cooldowns, the
  response cache, Groq's mandatory `User-Agent`, and the no-key placeholder. That regression is why
  the LangChain tutor became a liability, and nothing tested for it. Graph code now reaches the LLM
  only through `services/llm_runnable.py`.

### Fixed
- **Documentation described infrastructure that does not exist.** A live audit (2026-07-15,
  `docs/ops/ec2-server-inventory.md`) and a follow-up (2026-07-16) disproved claims repeated
  across six files. Corrected in `CLAUDE.md`, the server inventory, this changelog, and
  `docs/plans/aws-ec2-deployment-plan.md`; the OpenSpec specs are handled by the
  `iac-posture-and-account-migration` change. The claims and the reality:
  - *"There is no Terraform or other IaC in this repo."* → `infra/terraform/` has existed since
    2026-07-06 as an **unapplied skeleton** — no state, manages nothing. See
    [ADR 0008](docs/decisions/0008-terraform-unapplied-skeleton-for-account-migration.md).
  - *"The DB lives on a separate data EBS volume."* → It does not. The host has **one** disk, a
    50 GiB gp3 root volume, and Postgres is the `praxis924_pgdata` Docker volume on it — so
    losing the root volume or the instance loses the database, and no detach/re-attach
    discipline mitigates that.
  - *Server inventory §10: "no backup dumps found on disk."* → 28 hand-made dumps existed
    (2026-07-08 → 2026-07-16), on-box only. The gap was never "nobody dumps the DB"; it is that
    nothing is scheduled and nothing leaves the disk it is meant to protect. A one-time off-box
    copy (29 dumps + `.env`) was taken 2026-07-16; it does not recur.
  - *`prod-readiness` spec: "Automated Daily Database Backups" via a 02:00 UTC cron.* → No cron
    exists. `scripts/db-backup-s3.sh` cannot run at all: `BACKUP_S3_BUCKET` is absent from
    `.env`, no bucket exists, and the box has no instance IAM role.

### Changed
- **`infra/terraform/` aligned to the audited box and validated for the first time.** Region
  `ap-south-1` → `eu-north-1`/`eu-north-1b`, root volume 30 → 50 GiB, and Ubuntu 24.04 → 26.04
  via a single `ubuntu_lts` variable whose codename is derived from a `local` map. An earlier
  two-variable form (`ubuntu_release` + `ubuntu_version`) was tested and proved unsound —
  `noble` + `26.04` passes both validations and matches no AMI **silently**. New
  `create_data_volume` toggle: the module provisions a dedicated Postgres volume by default
  rather than encoding production's single-root-disk defect. `terraform fmt`/`validate` pass and
  the `admin_cidr`/`ubuntu_lts` guardrails were proven to fire; **`plan` has never run** (no AWS
  credentials), so nothing is verified against AWS yet.
- **`scripts/db-backup.sh`'s deletion is now documented.** It prunes `-mtime +7` on every run,
  unconditionally — on 2026-07-16 that would have removed five 2026-07-08 dumps. Rolling
  retention is correct once backups are scheduled and off-box, not before.

### Removed
- **Duplicate lesson-anchored AI assistant.** The lesson viewer showed two separate "ask the AI"
  entry points at once — a floating "Ask the Tutor" button (a standalone LangChain-based system:
  `lesson-tutor.tsx`, `tutor_chain.py`, `core/lc_setup.py`, its own non-failover provider) and an
  "Ask Lucy" link to the AI Teacher chat. Lucy already supported everything the tutor did (a
  `ChatSession.lesson_id` + `lucy_service.build_grounding_context` ground her replies in the
  lesson's own sections) via the failover-capable `LLMService` path, so the standalone tutor was
  pure duplication. Removed the tutor drawer, its backend endpoints
  (`POST /content/items/{id}/tutor[/stream]`), and the now-dead LangChain provider singleton —
  "Ask Lucy" is the only AI entry point on a lesson now, and it's lesson-aware by default.

### Added
- **Content deletion is now safe: in-progress guard + soft-delete/trash.** An audit
  found that deleting a Technology/Framework/ContentItem/DataSource was a plain
  hard delete with no protection at all:
  - **In-progress guard.** Deleting a lesson/framework/technology while a DBOS
    generation workflow is running underneath it (or a dataset while it's
    indexing) previously corrupted the in-flight job (an orphaned `GenerationRun`
    retrying forever against a deleted row, wasting LLM calls). Delete is now
    blocked with a clear `ValidationError` until generation/indexing finishes —
    mirrors the existing "generation already in progress" guard.
  - **Soft-delete + Trash (Moodle/Canvas-style).** Deleting a Technology,
    Framework, or ContentItem no longer destroys it immediately — it's hidden
    from learners and non-trash admin views right away, but kept recoverable in
    a new **Trash** admin page (`/admin/trash`) for `TRASH_RETENTION_DAYS`
    (default 30) before permanent purge (checked once per backend startup, no
    new scheduler infra). An admin can restore an accidental delete — including
    every learner's progress, exercise attempts, notes, bookmarks, likes, and
    discussion comments tied to that content — or purge it immediately. New
    `deleted_at` column on `technologies`/`frameworks`/`content_items` (Alembic
    migration). Also fixed a pre-existing gap where `app/models/__init__.py`
    didn't import the `engagement` models module, which would have made
    Alembic's autogenerate try to drop those tables on the next migration.
- **Lesson engagement: notes, like/bookmark, discussions, content issue reports.**
  The lesson viewer gains four learner-facing additions, all served from a new
  `/api/v1/engagement` router:
  - **Personal notes** — a learner can jot private notes on a lesson, optionally
    anchored to a section, from a drawer alongside the AI tutor; a new "My Notes"
    page (linked from Profile) lists notes across all lessons.
  - **Like / bookmark** — a like and save-for-later toggle in the lesson viewer's
    sticky action bar; a new "Saved Lessons" page (linked from Profile) lists
    bookmarked lessons.
  - **Discussion threads** — single-level comment/reply threads per lesson, with a
    learner-facing report action and an admin moderation queue
    (`/admin/discussions`) to hide/unhide/delete reported comments.
  - **Content issue reports** — a "Suggest an edit" action per lesson section lets
    a learner flag it as incorrect/outdated/unclear; admins review open reports
    inline on the lesson editor and resolve/dismiss them (a manual signal toward
    the existing fill-gaps regeneration flow — resolving does not itself trigger
    regeneration).
  New tables (`lesson_notes`, `lesson_likes`, `lesson_bookmarks`,
  `discussion_comments`, `discussion_reports`, `content_issue_reports`) via
  `create_all`, no migrations needed.
- **Admin bulk online-status visibility.** The admin user list (`GET /admin/users`)
  now reports each user's live online/offline status (derived from the existing
  heartbeat/`UserSession` tracking) and accepts an `is_online` filter; the admin user
  management page shows an online/offline badge per row plus an "online only" toggle.
- **Follow notifications + activity feed.** Following the existing learner-to-learner
  follow system, a new `Notification` model now fires a "new follower" notification;
  learners see it via a bell in the dashboard header (`GET/PATCH /notifications`).
  A new `GET /social/feed` surfaces followed peers' recent lesson completions and
  passed challenges on the dashboard, reusing existing progress/challenge data rather
  than a separate activity log.
- **Production challenge system.** Coding challenges are now first-class, persisted
  content instead of throwaway per-visit LLM output:
  - New `lesson_challenges` + `challenge_attempts` tables. The question list (5-6 per
    lesson) is generated **once** and persisted; each full problem is generated on
    first open and then served from the DB — LLM cost drops from O(learners × visits)
    to O(lessons), and questions stay consistent. Concurrent first-opens are
    serialized with a Postgres advisory lock; a quota'd/down provider raises a clean,
    retryable 503 (`SERVICE_UNAVAILABLE`) and never persists placeholder junk.
  - New learner API: `GET /content/items/{id}/challenges` (list + per-user solved /
    attempt stats), `GET .../challenges/{cid}` (full problem),
    `POST .../challenges/{cid}/grade` (records the attempt; a passing Submit marks the
    question solved and the lesson's challenge passed server-side),
    `GET .../challenges/{cid}/attempts` (history). Replaces the old stateless
    `GET .../challenge` + `POST .../grade`.
  - **Real code execution.** `POST /content/run-code` runs learner Python in a remote
    sandbox (Wandbox by default; self-hosted Piston via `CODE_RUNNER_PROVIDER`) — the
    editor's **Run** now returns true stdout/stderr/exit code (the public emkc.org
    Piston went whitelist-only in Feb 2026, hence the Wandbox default). No user code
    ever executes on the app host.
  - **Structured AI grading.** The grader now judges against the full problem
    (statement + examples + constraints) and returns 0-100 sub-scores for
    correctness / complexity / style alongside the verdict.
  - **LLM runtime failover.** `_chat` now cascades Groq → Gemini → HF when the active
    provider produces nothing (e.g. Groq daily-quota 429s now fail over in seconds
    instead of erroring), with per-provider model names.
  - Practice UI: challenge question list with solved checkmarks + attempt counts and
    retry-on-error; per-question editor autosave (localStorage); bottom panel gains
    real **Output** (stdout/stderr), **AI Result** with score bars, and **Attempts**
    history tabs.
- **Terraform skeleton for AWS** (`infra/terraform/`): version-controls the single-EC2
  stack from docs/11 (EC2 + Elastic IP + security group + an optional persistent data
  EBS + an S3 backup bucket + an instance IAM role) and a `user_data` bootstrap (swap,
  Docker, Nginx/certbot packages, ufw). `prevent_destroy` on the data volume, EIP, and
  backup bucket. App deploy stays with the CD pipeline; TLS/`.env` remain manual.
  **Never applied** — no state, does not manage the live box; see
  [ADR 0008](docs/decisions/0008-terraform-unapplied-skeleton-for-account-migration.md).
  <br>*Corrected 2026-07-16:* this entry originally claimed the `user_data` sets Docker's
  `data-root` on the data volume, installs Nginx from the committed config, clones the
  repo, and does mkfs-only-if-empty. It does **none** of those — mounting and formatting
  are deliberately manual, because an auto-`mkfs` would reformat (wipe) the data volume
  on every re-attach. It also called the data EBS a description of production; prod has
  no data volume at all (Postgres is a Docker volume on the root disk).
- **Continuous deployment.** `.github/workflows/deploy.yml` deploys to the EC2 host
  over SSH after CI passes on `main` (fast-forward to `origin/main` →
  `docker compose up -d --build` → health-check). Requires `DEPLOY_*` repo secrets.
- **Canonical Nginx config in-repo** ([`docs/ops/nginx/praxis924.conf`](docs/ops/nginx/praxis924.conf))
  so the host reverse-proxy is version-controlled, with a prominent warning that the
  `/api` `proxy_pass` must have **no trailing slash** (the trailing slash rewrote
  `/api/v1/*` → `/v1/*` and caused the `/learn` "Not Found" outage).
- **Favicon / app icon.** `frontend/src/app/favicon.ico` + `icon.svg` (brand mint "P"
  on the dark surface) — removes the `/favicon.ico` 404 and sets the browser-tab icon.

### Added (earlier)
- **Content pool (shareable curriculum).** Export/import the corpus as a git-friendly,
  DevPedia-compatible folder of Markdown (reading) + quiz YAML (practice):
  `pool_service.py` (`serialize_pool`/`build_pool_zip`/`import_pool`), admin
  **Export pool** (`GET /admin/pool/export`, zip) and **Import pool**
  (`POST /admin/pool/import`, upload zip), CLIs `app.scripts.export_pool` /
  `import_pool` / `validate_pool`, and an opt-in startup seed via `SEED_POOL_DIR`.
  Imports are idempotent (existing lesson slugs skipped).
- **Learner progress tracking.** New `lesson_progress` + `exercise_attempts` tables,
  `progress_repository`, and `/api/v1/progress/*` (summary, completed list,
  complete-toggle, challenge-passed, exercise attempt). Powers a real Dashboard
  (completion %, exercise accuracy, day-streak) and a rebuilt Progress page;
  lesson viewer gains a "Mark complete" button and timeline checkmarks.
- **Alembic migrations.** Forward migration tooling (`alembic.ini`, `migrations/env.py`,
  `0001_baseline`) for *altering* tables; new *tables* still come via `create_all`.
- **Token-frugal "Fill gaps" regenerate** (`POST /admin/content/{id}/fill-gaps`):
  generates only missing/empty sections and missing exercise kinds (0 LLM calls when
  complete; never persists fallback placeholders).
- **Lesson-anchored AI tutor**, RAG-grounded in the lesson
  (`POST /content/items/{id}/tutor` [+ `/stream`]), surfaced as a slide-in drawer.
- **Embedded coding challenge + AI grader** per lesson
  (`GET /content/items/{id}/challenge`, `POST .../grade`).
- **Mock interview simulator** — stateless turns (`POST /interview/turn`) scoped to a
  framework, with a `/100` scorecard; a new interview page + "Mock Interview" entry.
- **SSE streaming** for the tutor and AI Teacher chat (token-by-token).
- **RAG corpus seed** for Python (`app.scripts.ingest_python_topics`).
- Learner UI overhaul: split-pane lesson viewer (Practice/Code/Sources tabs), vertical
  **timeline roadmap**, polished Markdown code blocks (copy button), env-driven API base
  URL (`NEXT_PUBLIC_API_URL`), roadmap routed through `apiClient`.

### Changed
- **Multi-provider AI.** Generation is no longer Gemini-only — the system now selects a
  provider by priority **Groq → Gemini → Hugging Face** (first configured key wins),
  with embeddings always via Hugging Face. (The 0.1.0 chat/roadmap features described as
  "backed by Google Gemini" now route through this provider chain.)
- **Removed mock-only learner pages** (Practice Session, Coding, Resume, Progress[old],
  Tech Interface) and their nav entries; Dashboard rebuilt with real data; AI Teacher
  reduced to the working chat. No fake/placeholder stats anywhere.

### Added (earlier)
- Structured lesson generation pipeline: on admin "Generate", the system loads
  the lesson + YAML source, generates 4 sections (main explanation, practical
  example, key principles, summary) each through an AI review/improve loop
  (score < 7 → regenerate, max 2 rounds), then generates exercises
  (3 MCQ + 2 fill-in-the-blank + 2 calculation). Runs as a background task with
  `generation_status` (pending/generating/generated/failed). New `LessonSection`
  and `Exercise` tables; lessons gain `topic` and `level` (basic/intermediate/
  advanced). Endpoints: `POST /admin/content/{id}/generate`,
  `GET /admin/content/{id}/full`. Works without an AI key via deterministic
  fallback content.
- Role-based access control: `role` (user/admin) on the user model and a
  `require_admin` dependency.
- Learning-content data model: Technology → Framework → ContentItem.
- Admin content APIs under `/api/v1/admin` (technology, framework, and content
  CRUD; JSON-paste and `.json` file-upload ingestion; AI optimize; publish).
- Content ingestion service that converts JSON source to YAML for storage.
- `GeminiService.optimize_content` for AI-assisted content optimization.
- Public learner content APIs under `/api/v1/content` (published content only).
- Admin bootstrap via `ADMIN_EMAIL` / `ADMIN_PASSWORD` seeded on startup.
- Admin portal frontend at `/admin` (role-guarded): technology and framework
  management, content ingestion (JSON paste + `.json` upload, with topic + level),
  and a lesson detail view with a **Generate with AI** action, live status polling
  (generating → generated), rendered sections (Markdown) with AI scores, exercises,
  and publish. Admin link surfaces in the learner sidebar for admin accounts.
- Learner Library at `/learn`: browse technologies → frameworks → published
  lessons, and a lesson viewer that renders sections and interactive exercises
  (clickable MCQ, fill-in-the-blank check, reveal solutions). `react-markdown`
  used for lesson rendering.

### Planned
- LLM "optimize" pass to enrich hand-authored pool lessons once provider quota allows.
- In-app contribution flow (submit lessons → pool) on top of the file/git workflow.
- Spaced-repetition review queue and full-text/semantic search across lessons.

## [0.1.0] - 2026-06-05

### Added
- FastAPI backend with JWT authentication (access + refresh token issuance).
- Authenticated user profile read/update endpoints.
- Role-based AI chat sessions backed by Google Gemini with persisted history.
- Personalized roadmap generation via Gemini, with deterministic fallback
  roadmaps for Python, Django, and FastAPI roles.
- Next.js 15 / React 19 frontend: landing, auth, onboarding, dashboard,
  chat, coding, roadmap, progress, resume, and practice-session pages.
- Docker Compose orchestration for PostgreSQL, Redis, backend, and frontend.
- Pytest coverage for core auth, user, and chat flows.
- Project documentation set under `docs/` (PRD, SRS, architecture, database,
  API, roadmap, user stories, folder structure).
- Proprietary license, contribution guide, security policy, and CI workflow.

[Unreleased]: https://example.com/praxis924/compare/v0.1.0...HEAD
[0.1.0]: https://example.com/praxis924/releases/tag/v0.1.0
