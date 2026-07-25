# Learner Intelligence & Mentor Engine — vision & information-gathering

> # ✅ SUPERSEDED — v1 SHIPPED, this doc is now historical
>
> The freeze below described a state that no longer holds: **Mentor OS v1 was built and the
> product owner declared it complete on 2026-07-25.** Read this doc for the original thesis and
> reasoning, but for **current status, architecture, and what's actually live**, go to
> [`docs/architecture/subsystems/mentor-os.md`](../architecture/subsystems/mentor-os.md) and
> [`docs/backlog.md` → item 0](../backlog.md). Several specific decisions below were revised during
> implementation (see ADR 0018 Amendment 1 for the skill-taxonomy change) — this document was not
> updated to match; treat it as the pre-implementation *why*, not the current *what*.
>
> ---
>
> # 🧊 STATUS — ARCHITECTURE FROZEN *(historical — see above)*
>
> **Architecture: Approved ✅ · Implementation: FROZEN ⏸ · Priority: after Content V2 Phase 5 (+ beta).**
>
> **This document is intentionally frozen.** It is *design-of-record*, **NOT a build ticket** —
> opening it later does not mean "start building this." No implementation should begin until **all**
> of the following are true:
>
> - Content Hierarchy V2 is fully deployed
> - The production data migration is complete
> - Curriculum generation is stable
>
> **Any modification to the architecture below requires a new approved design proposal (ADR / OpenSpec
> change).** Do not edit it on a whim.
>
> | | |
> |---|---|
> | **Design** | ✅ Complete |
> | **Review** | ✅ Approved |
> | **Implementation** | ⏸ Deferred |
> | **Priority** | After Content V2 Phase 5 |
>
> **Why frozen (not arbitrary sequencing):** the Observe Engine's events (`lesson_started`,
> `exercise_failed`, `domain_completed`, …) *reference the content hierarchy*. If the hierarchy changes
> after the event schema is set, the schema — and all learner history recorded against it — must be
> migrated. Mentor OS is only safe to build **on a stable content hierarchy**; building it first buys
> guaranteed rework.
>
> **Implementation order when unfrozen** (per-phase detail in the
> [design doc](../plans/learner-intelligence-mentor-engine-design.md)):
> **Infrastructure → Skill Graph → Mastery Engine → Observe Engine (`learner_events`) → Coach (Lucy) →
> Notifications → Mentor Memory.**
>
> Decision 2026-07-21: approved & frozen. Tracked in [backlog.md → Mentor Engine](../backlog.md).
>
> **Lifespan:** living — append to it as we learn. When it graduates to real work, the *what/why*
> stays here and the *how* moves to an OpenSpec change + `features/`.

## 1. The thesis (Jayant, 2026-07-21)

For the learner, **content is not the product — mentorship is.** A course is *input*; job-ready
skill is *output*. The 10-year framing:

> **"An AI Mentor that continuously measures a learner's skills, identifies weaknesses, adapts the
> curriculum, enforces consistency, and guides them until they become job-ready."**

The platform splits into two conceptual systems:

```
Authoring System            Mentor System
      │                           │
      ▼                           ▼
Knowledge Graph (Courses)   Learner Intelligence
```

**The central entity is `Skill`** — not lesson, not course, not exercise. Rationale: *companies
hire skills, not courses.* Everything the mentor does hangs off a per-learner skill graph.

> ### 🔒 North-star principle — LOCKED 2026-07-21
>
> **One learner model, no parallel stores.** The learner skill graph is the *single spine* of
> everything the mentor knows about a learner. Every future capability — goal planning, coaching,
> motivation, confidence, adaptive curriculum, career readiness, mentor memory — **attaches its
> signals to that spine** (to skill nodes, or to the learner) and reads/writes learner state
> *through* it. **No mentor feature may create a parallel learner model or a private store of
> learner state.** The Skill Engine is the *foundation*, not the product; if a new capability needs
> a new signal, the signal hangs off the skill graph — it does not fork it.
>
> *Why this wording (vs. "everything consumes the skill graph"): reflections, goals, and raw
> observations do not live **inside** skill nodes — they **attach** to them. This phrasing both
> forbids parallel learner models and tells you where a new signal goes.* Enforceable in review: a
> new learner-state table that isn't keyed to `user_id` + (`skill_id` | `lesson_id` | `exercise`) is
> a red flag — same spirit as the `slot_key` identity contract test.

> ### 🔒 North-star framing #3 — LOCKED 2026-07-25 ([ADR 0020](../decisions/0020-lucy-mentor-os-integration-contract.md))
>
> **Lucy is not a chatbot. Lucy is the visible personality of Mentor OS. Mentor OS is the invisible
> intelligence behind Lucy.** The product moat is neither alone — an engine alone is invisible, a
> persona alone is copyable — it is the **combination**:
>
> ```
> Mentor OS (intelligence) + Lucy (persistent presence) = Personal AI Mentor
> ```
>
> Lucy has **three layers**: **(1) Chat** (learner asks — live today), **(2) Presence** (ambient on
> every page: greeting, today's plan, observations — no chat needed; Phase-A UI is Presence v1),
> **(3) Proactive** (engine-sanctioned outreach — Spec 7, OFF in Phase A, ON in Phase B). Tone
> contract for every presence/proactive message: **"Lucy notices me, never pesters me"** — value
> ("a 15-min revision will help today; your SQLAlchemy retention is dropping"), never guilt ("you
> missed yesterday"). Presence must always be useful, never distracting; every proactive interaction
> is engine-justified and obeys Article VII restraint.
>
> **Future presence capabilities (roadmap candidates — un-specced, Phase B+, each needs its own
> proposal):** Weekly Review · Monthly Assessment · Interview Readiness Test · Quarterly Benchmark.

> ### 🔒 North-star principle #2 — LOCKED 2026-07-21
>
> **Everything is an event; never store current state without its history.** All *learner state* —
> mastery, certainty, confidence/self-efficacy, goals, reflections, mentor memory, habits — is
> derived from an **append-only event stream**. A current-state table (e.g. `learner_skill_state`) is
> a **materialized projection** of that stream — a cache you can rebuild by replay — **never the
> source of truth.** Storing a bare `confidence = 62` is forbidden; the truth is the sequence
> `42 → 48 → 53 → 61 → 62`, and `62` is only its latest projection. Goals, memory, reflection, and
> habit follow the same rule.
>
> **Scope:** this governs *learner / mentor state*. Content-catalog data has its own versioning
> (immutable `ExerciseRevision`, `slot_key` identity) and is a separate concern — this is not a
> mandate to event-source every table in the product.
>
> **Phase-A reconciliation (why the current design already honors this):** `ExerciseAttempt` and
> `ChallengeAttempt` are *already* an append-only event log; `learner_skill_state` is *already* a
> projection of it — the design doc's "backfill by replaying attempts" step proves the current state
> is rebuildable from the event stream. So **attempts ARE the mastery event source in Phase A**, and
> Phase A satisfies this principle **without** pulling the Phase-B `learner_events` log forward. When
> Phase B adds confidence/goals/reflection, each must be recorded as its own event stream (e.g.
> `confidence_changed`, `goal_set`, `reflection_submitted`), never as a bare mutable value.

## 2. The daily mentor loop

The system re-evaluates every learner every day:

```
Goals → Current Skills → Knowledge Gaps → Learning Plan → Daily Tasks
  → Practice → Assessment → Reflection → Updated Skill Graph → (repeat)
```

## 3. Envisioned components

Faithful capture of the original vision — each becomes a work item later, not all at once.

- **Learner profile — static:** career goal, experience level, time/day, preferred style, deadline,
  confidence. Set once, changes rarely.
- **Learner profile — dynamic:** per-skill mastery %, updated daily. **Comes from assessment, NOT
  lesson completion.** (e.g. Python 82%, Loops 100%, Classes 41%, Decorators 0%, REST 15%.)
- **Skill graph:** a prerequisite graph (e.g. Python → Variables → Loops → Functions → OOP →
  Modules → Exceptions → File Handling → Async → Testing). **Each node carries:** mastery,
  confidence, last-practiced, decay, attempts, average time.
- **Weakness detection (memorized vs understood):** don't score on final correctness alone. Track
  the path — `wrong → wrong → hint → correct` = *memorized, not understood* → lower the score.
  Three states per concept: strong / weak / unknown (skipped).
- **Mentor dashboard:** today's goal (e.g. 2 lessons + 1 practice + 1 revision), estimated time,
  completion probability, and a nudge when incomplete ("Kal Functions weak the — aaj wahi revise").
- **Adaptive learning path:** per-learner curriculum mutation — insert extra practice + a mini
  project before advancing when a prerequisite is weak. Every learner's path differs.
- **Forgetting curve / spaced repetition:** per-skill last-practiced → retention → decay; surface
  short revisions when retention drops (e.g. "SQL last practiced 40 days ago, retention 52% → 5-min
  revision today").
- **Motivation engine:** streak, learning velocity, consistency, burnout risk. Positive framing
  ("You are one session away from finishing Python Basics"), never guilt.
- **Mentor score = a radar, not one number:** Knowledge / Speed / Problem-solving / Consistency /
  Confidence.
- **Project evaluation:** grade real projects on a rubric (folder structure, naming, security, API
  design, testing) — real-world feedback, weighted above quizzes.
- **Career-readiness score = the final output.** Not "Python: completed" but "Backend Engineer:
  72% ready" with a per-skill breakdown telling the learner exactly what's next.
- **Mentor memory:** remembers across time ("3 weeks ago Functions were weak; today, much
  improved" / "you always struggle with recursion — let's visualize today").
- **Daily AI mentor greeting:** a *mentor*, not a chatbot — a personalized brief on every login
  (yesterday's minutes, what completed, current weak spots, today's plan + time estimate).

### The layered architecture the vision implies

```
Knowledge Layer → Assessment Layer → Skill Engine → Recommendation Engine
  → Mentor Engine → Analytics Engine → Career Engine
```

## 4. Design constraints & risks (identified 2026-07-21 — resolve before building)

These are the load-bearing cautions. Read them before any design work begins.

1. **The two systems are NOT independent — they share one hard contract.** Every `ContentItem` and
   every `Exercise` must be **tagged to a skill node**, or the mentor engine has no signal (a wrong
   SQL answer → *which* node's mastery drops?). **The skill taxonomy + prerequisite graph is Step
   0**, before any mentor feature. Skipping it kills the project in retrofitting.
2. **The whole system rests on measurement validity.** skill graph → plan → career score is only
   valuable if the mastery numbers are *true*. **Today the platform is MCQ-only** (`fill_blank` /
   `calculation` retired) — MCQ cannot reliably separate *memorized* from *understood* (25% guess
   floor, recognition ≠ recall). Assessment must move beyond MCQ (free-recall, predict-the-output,
   find-the-bug) or the skill graph becomes a *confident-looking lie*, and learner trust breaks on
   the first wrong "82% Python."
3. **Don't blindly trust an LLM number for project eval / career score.** "Security 4/10" from an
   LLM is a confident guess and carries the highest cost of being wrong (learner fails a real
   interview). Use explicit rubrics + static analysis / tests where possible; LLM for narrative only.
   Consistent with the house pattern — deterministic where possible, LLM only where necessary.
4. **Don't hand-roll spaced repetition.** Use a proven scheme (FSRS / SM-2 family) for the decay
   model.
5. **Keep plan generation deterministic.** The daily plan should be a *scheduler* over
   (skill graph + decay + goal); use the LLM only for the natural-language wrapper — otherwise cost
   and nondeterminism explode.

## 5. What we already have to build on (reuse, don't rebuild)

This is **not greenfield** — a surprising amount of the foundation exists:

- **`ExerciseAttempt`** already records every submission — the raw longitudinal signal the skill
  graph needs.
- **[ADR 0010](../decisions/0010-exercise-identity-slot-key-vs-uuid.md)** makes attempts survive
  regeneration (`exercise_attempts.exercise_id` is `ON DELETE SET NULL`; `slot_key` is the durable
  business identity). This is exactly the durable per-skill history a mastery model builds on.
- **Lucy (the AI Teacher) is already a proto-mentor** — her LangGraph tools `recent_mistakes`,
  `current_progress`, `find_practice_exercise`, `search_curriculum` already touch learner progress.
  The daily-mentor greeting is largely a matter of composing what Lucy can already see.
- **`LessonProgress` / progress service** already computes completion %, accuracy, streak.

## 6. Recommended first slice (when we start — do NOT boil the ocean)

Do not build all 7 layers at once. Smallest vertical slice that delivers the "wow" and reuses the
above:

1. **Skill taxonomy + prerequisite edges** (new, shared) — and tag existing exercises to nodes.
2. **Derive per-node mastery** from existing `ExerciseAttempt` data + a decay model (FSRS).
3. **One skill-state view (the radar)** + **one deterministic daily plan**.
4. **Plug the plan into Lucy's daily greeting** (Lucy already exists).

New tables for the slice are ~3 (`SkillNode`, `SkillEdge`, `LearnerSkillState`). Career engine,
motivation engine, and project eval all sit *on top of* this skill-state and come after.

## 7. Open questions — RESOLVED (2026-07-21)

The R&D pass answered these against the live codebase. **Decisions + rationale + a
development-ready design (Phase 0–2: skill graph → mastery engine → daily plan) now live in
[`docs/plans/learner-intelligence-mentor-engine-design.md`](../plans/learner-intelligence-mentor-engine-design.md)**
(§10 maps each question to its decision). Headlines:

- **Taxonomy source:** hybrid, LLM-first — reuse syllabus + exercise generation and *persist the
  `skills` metadata the planner already extracts and currently discards*; admin can edit.
- **Cold start:** backfill by replaying existing `exercise_attempts` into the mastery model; new
  learners start `unknown`. No separate placement test in the slice.
- **Mastery math:** **BKT** (learned-state, works on the binary correct/incorrect we actually have,
  models MCQ guessing explicitly) **× exponential decay** (retrievability). FSRS is the upgrade path.
- **Assessment validity:** ship *provisional* mastery from MCQ + the stronger coding-challenge
  signal, labelled provisional; non-MCQ item types deferred.
- **Career rubrics / project eval:** deferred (new authored content type / separate build).
- **Authoring↔Mentor split:** `Skill` is a **shared core**, not two independent trees — the single
  hard contract is "content tagged to skill nodes."

Two constraints the code forced into the open (both handled in the design):
1. **No skill taxonomy exists** — but its raw material (`LessonMetadata.skills`, `Exercise.objective`)
   is already generated; the graph is derived, not hand-authored.
2. **`ExerciseAttempt` stores no hints/time/attempt-number and the backend doesn't grade MCQs** — so
   true memorized-vs-understood needs instrumentation (Phase 3); a weaker *first-try-correct-rate*
   proxy ships in Phase 1 with zero schema change.

## 9. Long-term Mentor OS architecture (added 2026-07-21)

The Phase 0–2 design (§6, [design doc](../plans/learner-intelligence-mentor-engine-design.md)) is the
*brain* — it can **measure** a learner. The full mentor is a loop that **observes, infers, decides,
coaches, and learns from its own coaching.** This section locks that longer arc so Phase 0–2 is built
as its foundation, never rewritten around it.

### 9.1 The mentor as five engines (all reading one learner model)

A human mentor doesn't just test — they continuously observe and adapt. Five engines, every one of
them reading/writing the **same spine** (per the LOCKED principle):

```
Observe ──► Understand ──► Decide ──► Coach ──► Measure ──┐
   ▲                                                       │
   └───────────────────────────────────────────────────────┘
```

| Engine | Job | Substrate | Status |
|---|---|---|---|
| **Observe** | Capture raw signals — lesson time, rewatch, skips, reading/typing speed, coding, searches, Lucy questions asked, daily consistency, reflections, projects | **`learner_events` append-only log** (net-new; see 9.2) | Phase B |
| **Understand** | Infer *state* from signals — mastery, and "memorized vs understood" from *multiple* signals, not one quiz | Skill graph (BKT today) + the event log | Phase A (BKT) → Phase B (multi-signal) |
| **Decide** | Choose the intervention — continue / review / visualize / analogy / project / one probing question — per learner + **goal** | Deterministic planner + strategy selection | Phase A (planner) → Phase C (strategy) |
| **Coach** | Deliver it with emotional intelligence — same weakness, *different* message for the consistent learner vs. the 7-days-inactive one | **Lucy** (the voice), reading skill graph + goal + event history | Phase A (greeting) → Phase C (personalized) |
| **Measure** | Did the intervention *work*? Did the skill state move after it? If yes, reinforce the strategy; if no, try another | Skill-state deltas + the event log | Phase C |

**Critical dependency (engineering, not philosophy):** *Understand* cannot become multi-signal until
*Observe* exists — and the signals it needs (time-on-task, hints, searches, rewatch) are **exactly
the instrumentation the current schema lacks** (design doc §1.2). So **Phase B leads with the Observe
Engine (the `learner_events` log), not with multi-signal inference.** The log is also what *Measure*
and *Mentor Memory* read. It is the backbone the whole loop hangs on.

### 9.2 The observation log — the backbone this vision needs

`learner_events` (append-only, keyed to `user_id` + optional `skill_id`/`lesson_id`/`exercise_id`, per
the LOCKED principle): `{event_type, payload JSONB, occurred_at}`. Event types grow over time
(`lesson_time`, `search`, `lucy_question`, `challenge_attempt`, `reflection`, …). This single log
feeds Understand (inference), Measure (did it move?), and Mentor Memory (6-months-ago recall). It is
*not* a parallel learner model — it hangs off the same keys as the skill graph.

### 9.3 New engines the vision adds (beyond Phase A)

- **Goal Engine (Phase B):** the planner must be **goal-aware** — same Python, but Backend-Job vs
  College-Exam vs AI-Engineer = different priorities. Once goals map to a role's required skills,
  **a *lite* job-readiness gap list falls out for free** ("you need Docker before GraphQL") — so
  job-readiness-as-roadmap arrives in **Phase B**, not delayed to D. Full *scored* career readiness
  (interview sim, project eval) stays in D.
- **Reflection Engine (Phase B):** after a lesson, one question — "What confused you?" / "Explain
  functions in your own words." / "Where would you use this?" This free-text is a **richer signal
  than BKT** and a key input to multi-signal Understanding. Stored as `reflection` events.
- **Confidence / self-efficacy (Phase B):** a learner can *know* the answer but freeze in an
  interview. This is a **distinct axis from mastery** and from the estimator's `certainty` — it is a
  trainable human quality (grown via reflection + interview sim). **Naming lock:** the design doc's
  statistical field is renamed `certainty`; `confidence`/`self_efficacy` is reserved for this human
  axis. Do not conflate them.
- **Mentor Memory (Phase C):** "Remember when SQL joins were hard? You've improved — let's do query
  optimization." Reads skill-state history + the event log. A real personalization moat.
- **Adaptive curriculum / Coaching strategy / Burnout (Phase C):** the Decide+Coach engines maturing
  — per-learner path mutation, strategy selection, and consistency/burnout signals from the event log.

### 9.4 Locked phase roadmap

Phase A is the current design and **does not change**; B/C/D are the mentor "heart" growing on top of
it, each consuming the same spine.

- **Phase A — Skill foundation (the [design doc](../plans/learner-intelligence-mentor-engine-design.md), building now-ready):**
  Skill Graph · Mastery Engine (BKT × decay) · Daily Plan · Lucy integration.
- **Phase B — Signals & goals:** **Observe Engine (`learner_events` log) FIRST** · Goal Engine
  (+ lite job-readiness gap list) · Reflection Engine · Confidence/self-efficacy tracking ·
  multi-signal weakness detection (depends on Observe).
- **Phase C — Adaptivity & memory:** Adaptive curriculum · Mentor Memory · personalized Coaching
  (strategy selection) · Burnout detection · Measure Engine (close the loop).
- **Phase D — Career mentor:** scored Career Readiness · Interview simulation · Project evaluation ·
  hiring readiness — an AI mentor that behaves like a real career coach.

### 9.5 Refinements applied to the Phase A design as a result of this section

1. `learner_skill_state.confidence` → **`certainty`** (statistical estimator confidence), freeing
   `confidence`/`self_efficacy` for the Phase-B human axis.
2. The Phase A skill-graph schema must not preclude the `learner_events` log — the log keys off the
   same `user_id`/`skill_id`, so no rework is needed, but it is noted now so nobody builds a parallel
   store later.

## 8. Information-gathering log

Append dated notes, research, competitor findings, and decisions here as we accumulate them.

- **2026-07-21** — Vision captured from Jayant. Decision: record & defer behind content
  architecture. Design constraints (§4) and first-slice recommendation (§6) added in the same
  session.
- **2026-07-21** — R&D pass: mapped the live codebase (progress/assessment data layer, Lucy runtime +
  content taxonomy, learner surfaces) and produced a **development-ready design** for the foundational
  slice (Phase 0 skill graph → Phase 1 mastery engine → Phase 2 daily plan + Lucy greeting):
  [`plans/learner-intelligence-mentor-engine-design.md`](../plans/learner-intelligence-mentor-engine-design.md).
  §7 open questions resolved there. Key code findings: no skill taxonomy exists (but its raw material
  is generated-then-discarded); `ExerciseAttempt` lacks hint/time/attempt-number instrumentation and
  the backend doesn't grade MCQs. Next step when picked up: `/opsx:propose` for Phase 0 + Phase 1.
- **2026-07-21** — Architecture session with Jayant (Product Architect lens). **Locked the north-star
  principle** ("one learner model, no parallel stores" — §1 callout). Added the **five-engine mentor
  loop** and the **`learner_events` observation log** as the backbone the loop hangs on (§9), plus the
  **Goal / Reflection / Confidence / Mentor-Memory** engines and the **Phase A→B→C→D** roadmap. Three
  engineering refinements applied: (1) the mastery estimator field renamed `confidence` → **`certainty`**
  to free `confidence`/`self_efficacy` for the Phase-B human axis; (2) **Observe Engine must precede
  multi-signal Understanding** — so Phase B leads with the event log, not inference; (3) **lite
  job-readiness (gap roadmap) arrives in Phase B** for free via the goal-aware planner, not delayed to
  Phase D. Design doc (§2, §5.3, §9) updated to conform. Phase A design itself unchanged.
- **2026-07-21** — **Mentor OS FROZEN (approved vision only), no implementation until Content
  Architecture V2 Phase 5 is complete** (Jayant's call — lowest-risk sequence; the Observe Engine's
  events reference the content hierarchy, so a hierarchy change after the fact = event-schema + learner-
  history migration). **Locked north-star principle #2: "everything is an event; never store current
  state without history"** (§1) — learner state is event-sourced, current-state tables are rebuildable
  projections. Reconciled with Phase A: `ExerciseAttempt`/`ChallengeAttempt` are already the mastery
  event log, so Phase A honors it without pulling the Phase-B `learner_events` log forward. Focus now
  returns to Content Architecture V2 (Phase 2 backend, branch `feat/content-domain-hierarchy`).
- **2026-07-25** — Vision session with Jayant: **the "always-on mentor" experience declared the
  product pillar**, and the moat clarified as the **combination** — Mentor OS (intelligence) + Lucy
  (persistent presence) — locked as **north-star framing #3** (§1) via
  [ADR 0020](../decisions/0020-lucy-mentor-os-integration-contract.md) (Lucy as the persistent,
  event-driven mentor delivery layer — which also initiates Phase B: ambient presence free/unlimited,
  every proactive push Restraint-gated). Lucy framed in three layers (Chat / Presence / Proactive),
  mapping 1:1 onto the frozen design (`Respond()` / presence cards / Spec 7). Tone contract locked: *"Lucy notices me, never pesters me"* — value-framed, never
  guilt-framed (consistent with the motivation engine's "never guilt" above and Article VII).
  Future presence capabilities recorded as un-specced roadmap candidates: Weekly Review, Monthly
  Assessment, Interview Readiness Test, Quarterly Benchmark. Revised vision statement: *"Praxis924
  is not an AI course platform — every learner is assigned a personal AI mentor (Lucy) that
  continuously observes progress, adapts learning, proactively reaches out, conducts assessments,
  and stays with the learner until they achieve their goal."* No Constitution/Spec change — INV-64
  (Lucy replaceable) stands; see the ADR's reconciliation note.
