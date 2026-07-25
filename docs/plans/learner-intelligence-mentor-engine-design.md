# Learner Intelligence & Mentor Engine — development-ready design (Phase 0–2)

> # ✅ SUPERSEDED — Phase 0-2 SHIPPED, this doc is now historical
>
> Mentor OS v1 was built; the product owner declared it complete on 2026-07-25. For current status
> and architecture, go to [`docs/architecture/subsystems/mentor-os.md`](../architecture/subsystems/mentor-os.md)
> and [`docs/backlog.md` → item 0](../backlog.md). The route shipped as `GET /mentor/presence` (not
> `/mentor/today` below), and the skill taxonomy shipped as a two-level canonical/framework model
> (ADR 0018 Amendment 1), not the single hybrid-LLM taxonomy described here. Read on for the original
> design rationale, not current status.
>
> ---
>
> # 🧊 ARCHITECTURE FROZEN — do not implement yet *(historical — see above)*
> Implementation is **deferred until Content Hierarchy V2 is fully deployed, its prod migration is
> complete, and curriculum generation is stable** (see the freeze banner in the
> [vision doc](../product/mentor-engine-vision.md)). This is design-of-record, not a build ticket;
> any change needs a new approved ADR / OpenSpec proposal. Build order when unfrozen: Infrastructure →
> Skill Graph → Mastery → Observe (`learner_events`) → Coach (Lucy) → Notifications → Mentor Memory.

> **Status: DESIGN / R&D complete, NOT started.** This is the development-ready design for the
> **foundational slice** of the Mentor Engine — the part that is genuinely buildable today. Product
> vision (the full 7-layer engine) lives in
> [`docs/product/mentor-engine-vision.md`](../product/mentor-engine-vision.md); this doc is the
> *how*, grounded in the actual codebase (every design choice traces to a `file:line` fact from the
> 2026-07-21 R&D pass). Tracked in [backlog.md → item 0](../backlog.md).
>
> **When this graduates to work:** turn Phase 0 + Phase 1 into an OpenSpec change (`/opsx:propose`).
> This doc becomes the design input; it does not itself authorize code.

---

## 0. Scope decision (read first)

**We do NOT build all 7 layers at once.** Career-readiness rubrics, project evaluation, the burnout
engine, and non-MCQ assessment each carry unresolved product questions and are explicitly deferred
(§9). What is buildable *now*, delivers the core promise ("track a learner's real skill, tell them
what they're weak at, train them on it"), and reuses existing foundations is the **foundational
slice**:

> **A per-learner skill graph, mastery computed from real attempt data, a weakness read, and a
> deterministic daily plan surfaced through the dashboard and Lucy.**

Three phases, each independently shippable and verifiable:

- **Phase 0 — Skill graph foundation** (the Step-0 shared contract: content ↔ skill).
- **Phase 1 — Mastery engine** (attempts → per-skill mastery + confidence + weakness state).
- **Phase 2 — Daily plan + mentor surface** (deterministic planner → dashboard card + Lucy greeting).

---

## 1. What the codebase forced us to confront (R&D findings)

Two findings changed the design. Both are honest constraints, surfaced up front rather than
discovered mid-build.

### 1.1 There is no skill/concept taxonomy — but its raw material is already generated and thrown away

- No `Skill`/`Concept`/`Tag`/`Topic` **entity** exists. The only axes are the 3-level catalog
  `Technology → Framework → ContentItem` (`backend/app/models/content.py:87-228`, both FKs CASCADE),
  a free-text `ContentItem.topic` `String(255)` (`content.py:174`), enum `level`/`difficulty`, and a
  **decoupled** `TaxonomyEntry` classifier whose vocabulary is only technology/framework/library
  (`content.py:318-338`) — not per-lesson concepts.
- **But `exercise_planner` already extracts a per-lesson `skills` list** (`LessonMetadata.skills`,
  `backend/app/services/exercise_planner.py:12,39`) and **discards it** — only `objective` reaches
  the DB (`Exercise.objective`, `content.py:379-382`). Each exercise also carries a `slot_key`
  (`content.py:371-378`) and an LLM-authored `objective`.
- Sequencing today is a 1-D projection: `ContentItem.order_index` (integer) + coarse `level` enum,
  ordered basics→advanced **by the syllabus prompt** (`backend/app/prompts/syllabus_designer.py:8-17`),
  **no prerequisite edges anywhere** (`content_generation.py:416`).

**Design consequence:** the skill graph is net-new, but we derive it by **persisting what generation
already produces** rather than authoring from scratch. `order_index` is the degenerate 1-D shadow of
the prerequisite DAG we will make explicit. See §4.

### 1.2 The current attempt schema cannot support "memorized vs understood" — and cannot grade

`ExerciseAttempt` (`backend/app/models/progress.py:36-65`) stores **only**: `user_id`,
`exercise_id` (nullable, `SET NULL` on regeneration), `exercise_revision_id`, `lesson_id`,
`is_correct`, `answer` (Text), `created_at`. Correctness is computed **client-side** and posted as a
boolean (`AttemptRequest` = `{is_correct, answer, lesson_id}`, `backend/app/schemas/progress.py:24-27`;
recorded verbatim at `backend/app/repositories/progress_repository.py:87-111`). There is:

- **no `hint_count` / hint-used flag**, **no `duration`/time-on-task**, **no `attempt_number`**.

**Design consequence — two tiers of weakness signal:**

| Signal | Available today? | How |
|---|---|---|
| Correctness, recency | ✅ | `is_correct`, `created_at` |
| **First-try-correct rate** (guess/memorize proxy) | ✅ **derivable** | count attempts per `(user_id, exercise_id)` ordered by `created_at`; was the *first* correct? |
| Coding-challenge quality (correctness/complexity/style) | ✅ | `challenge_attempts.scores` JSONB (`backend/app/models/challenge.py:75`) — a **stronger** signal than MCQ |
| Hint-dependence, response latency | ❌ **needs new columns + client instrumentation** | Phase 1 adds nullable `hint_count`, `duration_ms`; client wiring is Phase 3 |

So the true "memorized vs understood" detector (hint-dependence + latency) is **deferred to Phase 3
and named as instrumentation work**, while a **weaker but real** first-try signal ships in Phase 1
with zero schema change. This is the honest position: MCQ-only + no instrumentation means the mastery
number is *provisional*, and we say so in the UI until coding-challenge signal and richer item types
accumulate.

### 1.3 Reusable foundations (do not rebuild)

- `ExerciseAttempt` is a durable longitudinal store — attempts **survive regeneration** (`SET NULL` +
  `exercise_revision_id` content snapshot, [ADR 0010](../decisions/0010-exercise-identity-slot-key-vs-uuid.md)).
  Every existing progress query already tolerates `exercise_id IS NULL` (`progress_repository.py:126-133`).
- Coding challenges already persist structured `scores` + `feedback` (`challenge.py:53-76`).
- **DBOS scheduled-job pattern exists** (`streak_reminder_workflow.py:41`, `@DBOS.scheduled("0 18 * * *")`)
  and `push_service.send_to_user` — a plan-notification path is a known quantity.
- **Lucy tools are closure-bound, read-only, capped** (`lucy_tools.py:10-16,55`) — a mentor tool
  extends this pattern and inherits its security contract (learner is a closure, never an LLM arg).
- Lucy is **turn-driven only** — no proactive/daily invocation exists (`lucy_service.py`), so the
  "daily greeting" is generated **lazily on first login of the day** (see §6), not pushed.

---

## 2. Architecture at a glance

```
        ┌─────────────────── Phase 0: SKILL GRAPH (shared contract) ───────────────────┐
        │  skill_nodes ── skill_edges (prereq DAG)                                       │
        │       ▲                     ▲                                                  │
        │  exercise.skill_id     content_item_skills (join)                              │
        └───────────────────────────────────────────────────────────────────────────────┘
                    │ tagged content = the signal source
                    ▼
   ExerciseAttempt / ChallengeAttempt ──► Phase 1: MASTERY ENGINE
        (on write: BKT update)              learner_skill_state{mastery, confidence, half_life, last_practiced}
                    │                                  │ (decay-on-read)
                    ▼                                  ▼
              GET /progress/skills          Phase 2: DAILY PLANNER (deterministic)
                                              GET /mentor/today ──► dashboard card + Lucy greeting
                                                                     + new Lucy tool: todays_plan / skill_state
```

**Split reality:** the vision's "two independent systems" share exactly one hard contract — **content
must be tagged to skill nodes.** `Skill` is a *shared core* both the Authoring and Mentor systems
depend on, not a Mentor-only entity. Model it as shared.

> **Binding constraint — the LOCKED north-star principle** ([vision doc](../product/mentor-engine-vision.md)
> §1): *one learner model, no parallel stores.* The skill graph built here is the single spine every
> future mentor capability (goals, reflection, confidence, coaching, memory, career readiness) attaches
> to. Phase 0–2 must not build anything that a later phase would have to fork into a parallel learner
> model. Concretely: the Phase-B **Observe Engine** will add an append-only `learner_events` log keyed
> off the *same* `user_id`/`skill_id`/`lesson_id` used here — the Phase 0 schema already accommodates
> it, so no rework is needed, but do not introduce a competing learner-state store.

---

## 3. Data model (concrete)

New tables follow house conventions: UUID PKs (`UUIDPrimaryKeyMixin` if landed, else the standard
`id` column), `DateTime(timezone=True)` + `server_default=func.now()`, real FK delete rules, models
imported in `main.py` so `create_all` sees them. New tables are auto-created; the **columns added to
`exercises` / `exercise_attempts` need Alembic migrations** (alter existing table — see CLAUDE.md
hybrid rule, and declare `server_default` on the model too).

### Phase 0

```
skill_nodes
  id              UUID PK
  framework_id    UUID FK → frameworks.id  ON DELETE CASCADE, indexed
  name            String(120)              -- e.g. "Python Functions"
  slug            String(120)              -- unique within framework
  description     Text        null
  order_index     Integer     default 0    -- 1-D hint, derived from lesson order at creation
  source          String(20)  default 'ai' -- 'ai' | 'admin' (who authored/edited)
  created_at / updated_at
  UNIQUE (framework_id, slug)

skill_edges                                 -- prerequisite DAG
  id              UUID PK
  skill_id        UUID FK → skill_nodes.id ON DELETE CASCADE, indexed
  prerequisite_id UUID FK → skill_nodes.id ON DELETE CASCADE, indexed
  UNIQUE (skill_id, prerequisite_id)        -- app-level: reject cycles on insert

content_item_skills                         -- lesson → skills it teaches (many-to-many)
  content_item_id UUID FK → content_items.id ON DELETE CASCADE
  skill_id        UUID FK → skill_nodes.id   ON DELETE CASCADE
  PRIMARY KEY (content_item_id, skill_id)

-- ALTER exercises: the assessed unit points at the skill it measures
exercises.skill_id  UUID FK → skill_nodes.id ON DELETE SET NULL, nullable, indexed
```

Rationale: **exercise → skill is the load-bearing edge** (that's where the graded signal is);
lesson → skill (join) drives "what to study" recommendations. `skill_id` is `SET NULL` for the same
reason `exercise_attempts.exercise_id` is — a skill node can be re-derived without destroying the
exercise. Start with **one skill per exercise** (its `objective`/slot maps to one node); the lesson
join stays many-to-many because a lesson legitimately teaches several.

### Phase 1

```
learner_skill_state                         -- one row per (learner, skill)
  id              UUID PK
  user_id         UUID FK → users.id       ON DELETE CASCADE, indexed
  skill_id        UUID FK → skill_nodes.id ON DELETE CASCADE, indexed
  p_known         Float default 0.25        -- BKT latent P(mastered); the "learned" state
  half_life_days  Float default 1.0         -- decay stability, grows on spaced correct reviews
  last_practiced_at DateTime(tz) null
  attempts        Integer default 0
  first_try_correct Integer default 0       -- for the memorize/guess proxy
  updated_at
  UNIQUE (user_id, skill_id)

-- ALTER exercise_attempts: instrumentation columns (nullable; client wiring lands in Phase 3)
exercise_attempts.hint_count   Integer null
exercise_attempts.duration_ms  Integer null
```

Effective/display mastery is **computed on read** (`p_known × retrievability(now)`), not stored — so
decay needs no cron. `attempts`/`first_try_correct` are denormalized counters updated on write.

> **`learner_skill_state` is a materialized projection, not a source of truth** (vision §1
> principle #2, *everything is an event*). Its `p_known` is fully rebuildable by replaying the
> learner's `ExerciseAttempt` / `ChallengeAttempt` stream (see the Phase 1 backfill task, §8) —
> **attempts ARE the mastery event log in Phase A.** Treat this table as a rebuildable cache; never
> let a writer set mastery from anywhere but the attempt stream. This is what lets Phase B's
> `learner_events` log slot in later without contradiction.

### Phase 2

```
learner_daily_plan                          -- cache; regenerated per UTC day
  id           UUID PK
  user_id      UUID FK → users.id ON DELETE CASCADE, indexed
  plan_date    Date                          -- UTC day
  items        JSONB                         -- ordered [{kind, skill_id, lesson_id?, exercise_id?, reason, est_minutes}]
  est_minutes  Integer
  generated_at DateTime(tz)
  UNIQUE (user_id, plan_date)
```

---

## 4. Where skills come from (the Step-0 contract)

**Decision: hybrid, LLM-first, reusing the existing generation pipeline.** Do not hand-author.

1. **At syllabus generation** (`create_syllabus`, `content_generation.py:380-426` — already one LLM
   call): extend the prompt to *also* emit a **skill graph for the framework** — a list of skill
   nodes + prerequisite edges. The LLM is *already* reasoning basics→advanced to order lessons; asking
   it for the explicit DAG is a strict superset of what it does now. Persist to `skill_nodes` /
   `skill_edges`. `order_index` seeds from lesson order.
2. **At lesson/exercise generation**: stop discarding `LessonMetadata.skills`
   (`exercise_planner.py:39`). Map each lesson to its skill node(s) (`content_item_skills`) and each
   generated exercise to the single node its `objective` targets (`exercises.skill_id`). Use the
   house marker+JSON tool pattern (`_safe_json_dict`), not native tool-calls (failover contract,
   CLAUDE.md).
3. **Backfill existing content**: an admin-triggered one-off LLM tagging pass over published
   lessons/exercises (idempotent, upsert by node slug). Mirrors the `restructure`/`fill-gaps` shape.
4. **Admin review**: a minimal editor (Swagger-first is acceptable for the slice) to rename/merge
   nodes and fix edges; `source='admin'` nodes are never overwritten by regeneration (same guarantee
   as `slot_key IS NULL` admin-authored exercises).

**Cycle safety:** reject an edge insert that would create a cycle (the graph must stay a DAG — the
planner does topological unlocking). Validate in the service, test it.

---

## 5. Mastery algorithm (implementable spec)

**Choice: Bayesian Knowledge Tracing (BKT) for the learned-state, × an exponential forgetting term
for current retrievability.** Rationale over the alternatives:

- **BKT** works on exactly the signal we reliably have — *binary correct/incorrect per skill* — is
  interpretable (`P(known)` **is** the mastery), is O(1) per attempt, and **models guessing
  explicitly** via its guess parameter, which is the precise concern with MCQ. IRT needs per-item
  difficulty we don't have; DKT/SAKT need lots of data, aren't interpretable, and aren't a first
  slice. BKT is the right altitude.
- BKT doesn't model forgetting, and the vision explicitly wants a forgetting curve, so we layer a
  **decay term** on top (simple exponential now; **FSRS is the named upgrade path**, not the MVP).

### 5.1 BKT update (run inside `record_attempt`, per the attempt's `skill_id`)

Parameters (sensible MCQ defaults; per-skill tuning is later work):
`P(L0)=0.25` prior, `P(T)=0.15` learn-on-opportunity, `P(G)=0.25` guess (4-option MCQ), `P(S)=0.10` slip.

```
p = state.p_known                              # prior (or P(L0) on first attempt)
if correct:  p_obs = p*(1-S) / ( p*(1-S) + (1-p)*G )
else:        p_obs = p*S     / ( p*S     + (1-p)*(1-G) )
p_known_new = p_obs + (1-p_obs)*T              # transit
```

Coding-challenge attempts feed the same update but with a **higher-confidence observation** (lower
guess): use `scores.correctness ≥ 70 → correct` with `P(G)=0.05` (a passed coding challenge is not a
guess). This is how the stronger signal earns more weight.

### 5.2 Decay & effective mastery (computed on read)

```
Δt = now - last_practiced_at (days)
retrievability R = exp( -Δt / half_life_days )
effective_mastery = p_known × R                # what the UI and planner use
```

On each **spaced** correct review (Δt ≥ ~1 day since last practice), grow stability:
`half_life_days = min(half_life_days × 1.8, 180)` (SM-2-flavoured). Wrong answer resets it toward 1.
`p_known` (the latent "once learned") persists; `R` is "remembered right now" — this is precisely the
vision's learned-vs-retained distinction, made concrete.

### 5.3 Certainty & the three states

> **Naming lock (vision §9.5):** this field is **`certainty`** — how sure the *system* is of its
> mastery estimate (statistical). It is **NOT** the learner's *confidence / self-efficacy* (the human
> "knows it but freezes in an interview" quality), which is a distinct trainable axis added in Phase B.
> Never conflate the two — that is exactly the collision this rename prevents.

```
recency_factor = R (above)
certainty      = (1 - 2^(-attempts/2)) × recency_factor  # 0 at attempts=0, →1 with practice, decays when stale
first_try_rate = first_try_correct / attempts            # memorize/guess proxy (today-feasible)
```

State classification (drives the weakness read and the planner):

| State | Condition |
|---|---|
| **unknown** | `attempts == 0` (or `certainty < 0.2`) → never assessed |
| **weak** | `effective_mastery < 0.6`, OR (`effective_mastery ≥ 0.6` **and** `first_try_rate < 0.5`) → the "memorized not understood" flag |
| **developing** | `0.6 ≤ effective_mastery < 0.8` |
| **strong** | `effective_mastery ≥ 0.8` and `first_try_rate ≥ 0.6` |

The `first_try_rate < 0.5` clause is the Phase-1, zero-new-column version of memorized-vs-understood.
Phase 3's hint/latency columns sharpen it; they don't gate shipping it.

---

## 6. Daily plan — deterministic scheduler (LLM only for prose)

`GET /mentor/today` — generate lazily on first call of the UTC day, cache in `learner_daily_plan`.
**Selection is pure code**; the LLM writes only the greeting sentence (keeps cost + nondeterminism
out of the plan itself, mirrors Lucy's "deterministic where possible" house rule).

Algorithm:
1. Load `learner_skill_state` for the learner; compute `effective_mastery`, `R`, `state` per node.
2. **Bucket:**
   - **Review-due**: `strong`/`developing` nodes with `R < 0.7` (decaying) — cheap, prevents loss.
   - **Weak-unlocked**: `weak` nodes whose prerequisites (`skill_edges`) are all `≥ developing`.
   - **Frontier**: `unknown` nodes whose prerequisites are all satisfied (topological next step).
3. **Prioritize** review-due → weak-unlocked → frontier; within each, lowest `effective_mastery`
   first. **Budget** by `user.target`/available minutes (est ~6 min/exercise, ~12 min/lesson).
4. Map each selected node to a concrete action via existing queries (reuse
   `find_practice_exercise`-style lookups): a due review → a practice exercise on that node; a weak
   node → its lesson (`content_item_skills`) + practice; frontier → the next lesson.
5. Persist items + `est_minutes`. The greeting = one LLM call templated over the plan (yesterday's
   activity from the existing summary + today's items), or a pure template on LLM outage.

This is the "adaptive path" from the vision: a weak prerequisite automatically injects
review/practice before the frontier advances — emergent from the bucketing, no separate engine.

---

## 7. Surfaces & Lucy integration

- **API (Phase 1):** `GET /progress/skills` → per-node `{name, effective_mastery, certainty, state,
  last_practiced_at}`, grouped by framework. Extends the existing `progress-service.ts`. (`certainty`,
  not `confidence` — see §5.3.)
- **API (Phase 2):** `GET /mentor/today` → the cached plan + greeting.
- **Frontend — progress page** (`app/(dashboard)/progress/page.tsx`): add a **skill mastery view**
  (per-node bars grouped by framework — reuse the existing `<div>`-width bar idiom + emerald tokens;
  no chart lib needed). The vision's 5-axis *mentor radar* (Knowledge/Speed/Problem-solving/
  Consistency/Confidence) is **net-new SVG** and is a Phase-2/3 nice-to-have, not blocking — the
  per-skill bars deliver the core value first. (No charting dependency exists —
  `frontend/package.json` has none; the progress ring's SVG idiom at `progress/page.tsx:132-143` is
  the starting point if/when we build the radar.)
- **Frontend — dashboard** (`app/(dashboard)/dashboard/page.tsx`): add a **"Today's plan" card** in
  the primary-action slot (`page.tsx:226-264`) driven by `GET /mentor/today`.
- **Lucy — the daily mentor greeting:** add **one closure-bound, read-only tool** `todays_plan()`
  (and/or `skill_state()`) to `build_tools` (`lucy_tools.py`), returning the plan + weak-skill
  summary — same security contract as the existing 4 tools (learner is the closure, never an arg;
  result fenced). When the learner opens Lucy the first time in a day, seed the turn with the plan so
  Lucy greets like a mentor ("kal 38 min, Classes done; Functions abhi 63% — aaj 1 practice + 1
  revision"). No proactive push in the slice; the greeting is pull-on-open (Lucy has no scheduled
  invocation today).

---

## 8. Phased implementation plan (task-level)

**Phase 0 — Skill graph foundation**
- [ ] Models `skill_nodes`, `skill_edges`, `content_item_skills`; import in `main.py`. Alembic
      migration for `exercises.skill_id`.
- [ ] Extend `generate_syllabus` prompt + parser to emit nodes + prereq edges; persist. Cycle-reject
      + test.
- [ ] Persist `LessonMetadata.skills`; map exercises → `skill_id`, lessons → `content_item_skills`
      during generation.
- [ ] Admin backfill endpoint (idempotent LLM tagging of existing published content).
- [ ] Minimal admin review API (rename/merge node, edit edge; `source='admin'` protected).
- [ ] Identity contract test: regeneration must not destroy `source='admin'` nodes (mirror the
      slot_key contract test).

**Phase 1 — Mastery engine**
- [ ] `learner_skill_state` model; Alembic for `exercise_attempts.hint_count` / `duration_ms`
      (nullable, `server_default` declared).
- [ ] `mastery_service`: BKT update + decay + confidence + state (pure functions, heavily unit-tested
      with known-value fixtures).
- [ ] Hook the update into `record_attempt` (`progress_repository.py:87-111`) and the coding-challenge
      grade path (`challenge_service.grade_attempt`, higher-confidence observation).
- [ ] `GET /progress/skills` + schema + `progress-service.ts` method.
- [ ] Backfill: replay existing `exercise_attempts` (oldest→newest, per skill) to seed
      `learner_skill_state`. Must tolerate `exercise_id IS NULL` (use `exercise_revision_id`/skill map).

**Phase 2 — Daily plan + mentor surface**
- [ ] `planner_service` (deterministic bucketing) + `learner_daily_plan` cache + `GET /mentor/today`.
- [ ] Lucy `todays_plan`/`skill_state` tool; greeting seed on first daily open.
- [ ] Dashboard "Today's plan" card; progress-page skill mastery view.
- [ ] (Optional) 5-axis mentor radar SVG.

Each phase ships via GitHub → CD; migrations tested up+down against local Docker DB + CI drift check
before merge (CLAUDE.md).

---

## 9. Explicitly deferred (with reasons) — the rest of the 7-layer vision

> The full long-term arc — the five-engine mentor loop (Observe→Understand→Decide→Coach→Measure), the
> `learner_events` observation log, the Goal/Reflection/Confidence/Mentor-Memory engines, and the
> locked **Phase A→B→C→D** roadmap — lives in [vision doc §9](../product/mentor-engine-vision.md). This
> doc is Phase A only. Note two forward links that shape Phase A: **(a)** the Phase-B Observe Engine
> adds an append-only `learner_events` log keyed off the same `user_id`/`skill_id` used here (§2 binding
> constraint) — build Phase A so it slots in, don't fork it; **(b)** learner *self-efficacy* is a
> Phase-B axis distinct from this doc's `certainty` (§5.3).

- **True memorized-vs-understood** (hint-dependence + response latency): needs `exercise_attempts`
  instrumentation *and* client wiring (timer + hint tracking). Phase 1 adds the nullable columns; the
  client work + the sharpened detector is Phase 3.
- **Non-MCQ assessment** (predict-the-output, find-the-bug, free-recall): the real fix for MCQ's
  validity ceiling; a content-generation change of its own. Until then mastery is labelled
  *provisional* in the UI.
- **Career-readiness score**: needs role→skill rubrics (a new authored content type — who owns them
  is an open product question, vision §7).
- **Project evaluation rubric**: coding challenges already give correctness/complexity/style; a
  full project rubric + deterministic checks (tests/linters) is a separate build.
- **Motivation/burnout engine, mentor memory across weeks, the full adaptive-curriculum rewrite**:
  all sit *on top of* `learner_skill_state` and come after the slice proves the mastery number is
  trusted.

---

## 10. Resolved open questions (from vision §7)

| Vision §7 question | Decision |
|---|---|
| Where does the skill taxonomy come from? | **Hybrid, LLM-first**, reusing syllabus + exercise generation; persist the already-extracted-then-discarded `skills`; admin can edit. (§4) |
| Cold start / seeding? | **Backfill** by replaying existing `exercise_attempts` into BKT; new learners start at `P(L0)=0.25` (`unknown` until they attempt). No separate placement test in the slice. (§5, §8) |
| Assessment types beyond MCQ + trust bar? | Ship **provisional** mastery from MCQ + the stronger coding-challenge signal; label it provisional; non-MCQ item types deferred (§9). Trust bar = confidence gate + first-try clause (§5.3). |
| Mastery math? | **BKT (learned-state) × exponential decay (retrievability)**, confidence from attempts×recency. FSRS is the upgrade path. (§5) |
| Career rubrics? | **Deferred** — new authored content type, open ownership question. (§9) |
| Project-eval rubric? | **Deferred** — reuse challenge `scores` for now. (§9) |
| Authoring↔Mentor split shape? | `Skill` is a **shared core** both systems depend on (single hard contract: content tagged to nodes), not two independent trees. (§2) |

---

## 11. Information-gathering provenance

R&D pass 2026-07-21 mapped three subsystems against the live code (progress/assessment data layer,
Lucy runtime + content taxonomy, learner-facing surfaces). Every `file:line` in this doc is from that
pass. Re-verify citations before implementing — the codebase moves, and a name written here is the
kind of fact that goes stale (same caution as CLAUDE.md's model-name trap).
