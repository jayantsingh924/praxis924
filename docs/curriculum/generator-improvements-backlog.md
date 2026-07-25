# Generator Improvements Backlog

Systemic (Category B) observations about the **content generator** — NOT lesson-specific fixes.
Lesson-specific errors (wrong example/explanation/MCQ) are fixed immediately during review and do
NOT go here. Collect entries across many lessons; act only when there is enough evidence an issue is
systemic (target: **batch a generator-improvement pass at ~15–20 observations**, never tweak the
prompt per-lesson — that never converges). Precedent: Python Fundamentals froze the generator and
tracked exercise-diversity as future work rather than re-tuning mid-course.

| # | Observation | Type | First seen | Confirmed | Notes / proposed fix |
|---|-------------|------|-----------|-----------|----------------------|
| B1 | **Section overlap** — the 4 sections re-teach the same flow. `practical_explanation` ≈ the back half of `main_explanation`; `main_explanation` even ends with its own "Summary" duplicating the `summary` section. | prompt / rubric | FastAPI P1·L1 | **6/6 lessons.** Worst: L1 (same 3 code blocks in all 4 sections), L6 (main ≈ practical ~80%, identical endpoint table + identical "Conclusion" paragraph). | Give each section a *distinct* role in the prompt (main = concept/why, practical = hands-on walkthrough only, key_principles = rules/cheat-sheet, summary = short recap) and forbid re-teaching. **Root cause:** each section is generated independently from the same `source` with no view of its siblings — pass already-generated sections into each subsequent section's prompt. |
| B2 | **Uses `pip` + `python -m venv`, not `uv`** — the lesson seed said "install with uv" (project tooling); the model defaulted to pip/venv and ignored it. | prompt | FastAPI P1·L1 | **6/6 lessons**, ~10 occurrences of `pip install fastapi uvicorn`, plus `python -m venv env` / `source env/bin/activate` in L1. | Enforce project tooling (uv) in the generation prompt, or post-process install snippets. **Must also reach the exercise planner** — L1·MCQ#1 *tests* `python -m venv env` as the correct answer, so fixing prose alone leaves wrong questions behind. |
| B3 | **MCQs skew recall-heavy** — mostly "which command/URL"; few conceptual/applied ("what does the decorator do?", "why async?"). | exercise planner | FastAPI P1·L1 | **6/6 lessons.** ~55 of 60 are lookup-style. Almost none require reading a code block and predicting behavior. | Bias the exercise planner toward concept/application over factual recall. Same class as the Python Fundamentals MCQ-semantic-diversity note. |
| B4 | **In-section summary duplication** — `main_explanation` includes its own "### Summary" subsection, which is the `summary` section's job. | prompt / rubric | FastAPI P1·L1 | **5/6 lessons** (L1–L5 main; L4 practical also ends in `### Summary`; L6 uses `### Conclusion` in both main *and* practical). | Instruct `main_explanation` not to include a trailing summary block. Ban `### Summary` / `### Conclusion` headings in every non-`summary` section. |
| B5 | **Duplicate MCQs inside one lesson** — the planner spreads 10 slots over 3–4 objectives, so each objective is asked 2–3× and the model re-asks the same fact, sometimes verbatim. | exercise planner | FastAPI P1·L2 | L1 #0≈#9 (install cmd), L2 #3≡#7 (both "URL path for the OpenAPI schema" → `/openapi.json`), L6 #1≡#5 (both "health check endpoint" → `/health`), L1 #3≈#7 (docs URL). | Feed already-generated questions for the lesson into the prompt for the remaining slots so it can avoid repeats. ⚠️ **Do NOT "fix" this by lowering `target_count`** — per [ADR 0010](../decisions/0010-exercise-identity-slot-key-vs-uuid.md) `target_count` (10) is a contract; changing it re-keys every `slot_key` and needs a migration strategy. |
| ~~B6~~ | ~~**Exercise options are never validated**~~ — nothing checked that options are distinct, or that they are even syntactically valid. | validation (deterministic) | FastAPI P1·L3 | L3 #7 had **two byte-identical options**; L5 #3 had four options that are all invalid Python (no `def`). | ✅ **DONE** — `services/exercise_validators.py`. Zero-token gate on duplicate options, one-answer-two-spellings (module qualifiers, localhost/127.0.0.1), unparseable Python, and near-duplicate questions. Two call sites: rejects + re-rolls during generation, and reports via `ExerciseQualityValidator` in the review layer. Caught **13 defects** across the shipped Path 1 corpus. |
| ~~B7~~ | ~~**Exercise answers are never reviewed**~~ — sections got a scored review loop, exercises got **no review pass at all**, so factually wrong answers shipped silently. | review loop | FastAPI P1·L3 | L3 #0 marked Flask/Starlette converter syntax `{item_id:int}` correct and the genuinely correct FastAPI form wrong — **contradicting its own lesson body**. L3 #9 marked `datetime` correct for a question asking about a `date`. | ✅ **DONE** — `llm_service.review_exercises` + `_review_exercises_step`. ONE audit call per lesson (never per exercise — that would 10× every lesson's quota cost); slots flagged `wrong`/`ambiguous` regenerate once. Non-fatal by design: a failed audit keeps the exercises rather than failing the lesson. |
| B8 | **Cross-exercise contradiction within one lesson** — two MCQs in the same lesson assert opposite facts. | exercise planner | FastAPI P1·L4 | L4 #1 answers "**None** of the params are required" (correct — all three have defaults); L4 #4 then asks which URL "correctly includes a **required** query parameter" and marks one correct. | Follows from B5's fix (sibling-aware generation) — a slot that can see its siblings can't contradict them. |
| B9 | **Hotlinks third-party images** into curriculum content. | prompt | FastAPI P1·L2 | L2 practical embeds `https://fastapi.tiangolo.com/img/index/index-03-swagger-ui.png`. | Ban external image URLs in the generation prompt — they rot, and they are someone else's bandwidth. |

| B10 | **The B7 audit's verdicts are not yet trustworthy enough to drive automated regeneration.** The gate works; the reviewer's judgement is the weak link. On the Path 1 corpus (`REVIEW_LLM_PROVIDER` unset → `openai`/`gpt-4o-mini`) it produced true positives *and* confident false positives with visibly confused reasoning. | review model / prompt | FastAPI P1 audit, 2026-07-24 | **False positive:** L4 `mcq.std.00` — "Only 'sort' has a default value" is simply untrue (`skip: int = 0`, `limit: int = 10`); the marked answer was correct. **Self-contradiction:** L3 `mcq.std.00` — flagged `wrong`, then its note restates the marked answer as correct. **True positives in the same run:** L3 `mcq.std.09` (`date` vs `datetime`), L4 `mcq.std.04` (no required params exist). | ✅ **Enforced structurally, not by convention.** `EXERCISE_AUDIT_AUTOREGENERATE` defaults **False**: the pipeline logs `ADVISORY (no change made)` and mutates nothing; the repair tool needs an explicit `--trust-audit`. A test asserts the shipped default. To calibrate: (a) a stronger reviewer via `REVIEW_LLM_PROVIDER`, (b) make the auditor quote the lesson line it relies on, (c) two-of-three agreement. Flip the flag only after measuring precision/recall against a human-labelled set — never because the output "looks good". |

**Count: 10 observations — 2 closed (B6, B7), 8 open.**

## Why B6 + B7 jumped the queue

The ~15–20 threshold exists so the *prompt* is not re-tuned per lesson — a loop that
never converges. **B6 and B7 are not prompt changes.** B6 is a deterministic
post-generation guard (no prompt, no tokens); B7 is a new quality gate, the same shape
the sections have had since day one. Neither re-tunes the generator, so neither is
subject to the batching rule.

The deciding argument is correctness, not count. The open items (B1–B5, B8, B9) make the
course *better*; the two closed ones stop it teaching learners **wrong answers**. That
ordering is deliberate:

```
wrong facts > wrong answers > ambiguous MCQs > duplicate options
------------------------------- (ship gate) -------------------------------
section overlap > pip vs uv > stylistic repetition
```

**Still explicitly untouched:** B1, B2, B3, B4, B5, B8, B9. No generator prompt has been
edited. Those wait for the batch.

## FastAPI Path 2 — "Building REST APIs with FastAPI" — FROZEN (2026-07-24)

6 lessons, 24 sections, 60 exercises. Blueprint (human-designed): Pydantic request bodies → POST →
PUT/PATCH → DELETE → validation/response_model/errors → CRUD recap, over an in-memory Task API
(persistence deferred to Path 3). Sections scored 8–10; deterministic exercise gate **0 flagged**
on the whole path (Path 1 had 13 — the generator is producing cleaner exercises now).

**Human technical review found 5 domain-specific correctness issues, all hand-patched** (not
regenerated — see the policy below). These are the FastAPI-knowledge mistakes an LLM reliably makes
and prompt randomness will not fix:
- **PATCH used a required model** (L3, L6) — every field mandatory, so a real partial `{"completed": true}`
  body 422s before the handler runs. Fixed to a separate all-optional `TaskUpdate` model + `dict(exclude_unset=True)`.
- **DELETE returned a body with 204** (L4 code + MCQ) — a 204 No Content must be bodyless. Fixed.
- **Idempotency conflated "same state" with "same status code"** (L4) — second delete returns 404, not 204.
  Reframed honestly: idempotency guarantees the same final *state*, not the same code.
- **L3 MCQ tested `request.method = 'PATCH'`** — nonsense in FastAPI (the decorator sets the method). Rewritten.
- **L6 used the URL id as a Python list index** for PUT/DELETE — writes to the wrong element. Fixed to id-lookup.

Applied via `app.scripts.patch_fastapi_path2` (update-only; slot_key/section identity preserved,
60 exercises / 0 orphan attempts after). Seeded via `app.scripts.seed_fastapi_path2`.

### Generator policy (established here, durable)

```
AI  →  draft (structure + ~95% content)
Human →  framework-specific correctness, best practices, edge cases, pedagogy
```

**The generator knows FastAPI; it is not a FastAPI teacher.** Every framework will need ~4–5
domain-specific corrections a human author makes to the draft — exactly like publishing a technical
book. That is content authoring, NOT an engine defect: do **not** tweak the generator prompt,
validator, or engine to chase these. Domain technical review is a mandatory, permanent step in the
per-path workflow (Lesson 1 → review → generate rest → domain review → hand-patch → freeze → next path).

## FastAPI Path 3 — "Persistence with PostgreSQL & SQLAlchemy" — FROZEN (2026-07-24)

6 lessons, 24 sections, 60 exercises. Blueprint: replace the Path 2 in-memory store with PostgreSQL
via SQLAlchemy, **keeping the public REST API byte-for-byte unchanged**. Sections 5–9; deterministic
gate 0 flagged; 0 Python-syntax errors across all code blocks; 60 exercises / 0 orphan attempts.

**Path 3 produced a new, higher-order lesson: a structural miss is a BLUEPRINT failure, not a
generator failure — and the fix is regenerate, not hand-patch.**

- **v1 (regenerated, not patched):** the first draft "taught SQLAlchemy" instead of evolving the app —
  POST took query params instead of the Pydantic JSON body, the Task schema drifted across lessons
  (`completed` dropped in 5 of 6), DI was used despite being excluded, 404 handling was lost. That is
  ~50% rewrite territory, so per the freeze rule below it was **rejected for hand-patch**. Root cause
  was the blueprint, not the engine: "replace storage" lived only in narrative.
- **The blueprint was strengthened into four NON-NEGOTIABLE invariants** (in the seed capstone):
  (1) the public REST API stays byte-for-byte compatible with Path 2; (2) only the storage/repository
  layer may change; (3) the canonical Task is exactly `{id, title, description, completed}` and never
  drifts; (4) each lesson extends, never replaces. DI was relaxed to allow **only** `Depends(get_db)`.
- **v2 (regenerated) hit the north star** — same routes/methods/JSON bodies/response_model/status
  codes, canonical Task intact, correct `Depends(get_db)`, repository replaces the memory list. The
  query-param regression and schema drift were both gone.
- **Then ~7 framework-specific polish items were hand-patched** (`patch_fastapi_path3`, update-only):
  SQLAlchemy model used as a Pydantic request/response schema → separate `TaskCreate`/`TaskUpdate`/
  `TaskResponse`; a second accidental `declarative_base` Base → reuse one; deprecated
  `sqlalchemy.ext.declarative` import → `sqlalchemy.orm`; `psycopg2` → `psycopg2-binary`; a PUT-wording
  nit; an invalid `# Your logic here` placeholder in a summary.

### Freeze rule (proven by Paths 2 & 3)

> If the blueprint and the four invariants are respected AND the structural architecture is correct,
> the remaining framework-specific issues MUST be hand-patchable. If freezing would require rewriting
> ~40–50% of the code, **reject the freeze and regenerate with a corrected blueprint** — do not hand-patch
> a structural failure.

Two review PHASES, not one: **structural review** (blueprint + invariants + architecture) gates
generate-vs-regenerate; **domain review** (framework correctness) drives the hand-patch. Path 2 passed
structural review and needed only domain patches; Path 3 v1 FAILED structural review → regenerate;
Path 3 v2 passed → domain patches → freeze.

## 🏁 MILESTONE — Curriculum Engineering v1 Stabilization Complete (2026-07-24)

State marker, not a methodology change. After three materially different experiment classes:

- ✅ Principles stable (16) · Methodology v1 stable · Validation Engine v1 frozen · Review discipline stable
- ✅ Three independent experiment classes completed — FastAPI (backend ecosystem), ASP.NET
  (cross-framework backend), JavaScript (concept-centric course)
- ✅ Future methodology changes require **repeated** evidence, not intuition

**Careful conclusion (not "proven"):** *the current methodology completed three materially different
curriculum-generation experiments without requiring structural redesign.* "Completed" (observed) +
"without requiring structural redesign" (specific) — no overclaim. The methodology's identity is the
**current best explanation of observed evidence** — guard against methodology-worship.

### 🚫 METHODOLOGY MORATORIUM (in force until after JavaScript Path 2 + React Path 1)

Do NOT touch the methodology / principles / engineering docs — no abstraction, no new principles, no
renaming, no refactoring. **Only bug fixes and wording fixes.** New ideas → `future-considerations.md`.
The center of gravity has shifted from *building* the methodology to *operating* it: the priority is now
**using the methodology to build curriculum**, not designing more methodology. Roadmap: JavaScript Path 2
(momentum) → React Path 1 (a product experiment: CCO = Component/Props/State, continuity medium likely a
component tree) → FastAPI Path 6.

## JavaScript Basics — "JavaScript Fundamentals" Path 1 — FROZEN (2026-07-24)

The **first concept (language) course** — the biggest methodology test yet: application-centric →
concept-centric. No evolving application, no API; the learning artifact is a `playground.js` workspace
and the CCOs are language concepts (Canonical Learning Objects). 6 lessons.

Reviewed in **attack mode** against a **frozen rubric** (locked before the run; ideas that surfaced
mid-run went to `future-considerations.md`, not the rubric):

- **A. Blueprint Integrity — PASS:** zero scope leak (no DOM / React / import / npm / TypeScript;
  `var` = 0 — no CCO flip); no methodology redesign.
- **B. Continuity — PASS (one quality-improvement candidate):** additive concepts; **dependency** (L6's
  `calculateArea` uses `pi` from the variables step and expressions from L3); **necessity** (remove L5
  Functions → L6 degrades — L5 is load-bearing); workspace continuity delivered at L6 (the file shown
  evolving from L1's line). Weakness (logged, not patched): per-lesson examples were fresh rather than the
  literally-accumulating file.
- **C. Educational Quality — PASS:** correct gradient; the **reorder test** breaks (L5 functions depend on
  L3 expressions, so they cannot swap) — a genuine learning gradient, not independent examples.

**Logged, not patched:** an *Authoring Pattern Candidate* — incremental workspace snapshots per lesson may
strengthen concept courses. NOT a bug/blueprint failure: the blueprint promised "the workspace evolves",
which L6 delivered — unlike ASP.NET's `List<string>` (a blueprint↔content contradiction, which was
patched). "Could be better" ≠ "does not match". In `future-considerations.md`; promote only on
cross-language evidence.

## JavaScript Fundamentals — "Working with Data" Path 2 — FROZEN (2026-07-24)

The **first path built end-to-end under the Curriculum Engineering Lead workflow** — blueprint →
generate whole path (6 lessons) → self-review → patch → validate → freeze, with **no intermediate
approvals**. Objective is React-prerequisite mental model: objects, arrays, `for...of`, `map`/`filter`,
function composition. Continues `playground.js` from Path 1.

Reviewed in **attack mode** against the same frozen A/B/C rubric, answering the three pinned questions:

- **A. Blueprint Integrity — PASS after patch:** CCOs present (`map` 5+ lessons, `filter`, `for...of`);
  `var` = 0 (no CCO flip). **One real blueprint violation found & patched:** L5 used `reduce()` inside a
  `calculateAverage` helper — the blueprint *explicitly* defers `reduce`. Replaced with a `for...of` sum
  (a path CCO; `let total` is correct — the "let only when reassigned" invariant). The React mentions
  (L3/L4/L6) are **prose forward-references** ("useful for React components later"), aligned with the
  North Star — not React code, not a leak.
- **B. Continuity — PASS after patch.** (1) *playground.js continued?* — Yes: mentioned across all 6
  lessons (19 total), assembled in L6 (the synthesis). (2) *Path 1 bridge delivered?* — **No, and this
  was the second patch:** zero lessons referenced Path 1, yet the blueprint literally says "continue the
  SAME playground.js from Path 1." A blueprint↔content mismatch (same class as ASP.NET `List<string>`,
  not the JS-P1 "could be better" candidate) → patched a one-line bridge into L1. (3) *data model grows
  richer?* — Yes (observe-only): user objects → arrays of objects → filtered/mapped derived lists.
- **C. Educational Quality — PASS:** correct gradient (objects → arrays → iterate → transform → compose →
  assemble); L6 is a genuine synthesis over an array of objects, the shape a React list render needs.

**Two patches, both blueprint↔content mismatches** (not preference): the `reduce` exclusion and the Path 1
bridge. Everything else handled without escalation. Engine: **0 gate / 0 warn / 2 advisory / PASS**.
This is the first path where the Lead workflow replaced per-lesson check-ins — build first, one final report.

## React Fundamentals — "Components & Rendering" Path 1 — FROZEN (2026-07-24)

The first **UI-thinking** path — subject is neither a language nor a backend but the React
component model. Continuity artifact is a **COMPONENT TREE** (App → +ProfileCard → +StatsCard →
+ActionButton → +state → +list), not a file or an app. Placed canonically at **JavaScript ▸
Frontend Development ▸ React** (see `docs/architecture/canonical-product-decisions.md`; it had
first been mis-created as its own Technology, then re-parented — content untouched, no regen).

Self-review (frozen A/B/C rubric, three pinned questions):
- **A. Blueprint Integrity — PASS after patch.** Zero scope leak: no `useEffect`/router/Context/
  fetch/reducer/class-component/Next.js/Tailwind anywhere (the `interface` hits were all "user
  **interface**" prose, not TypeScript). CCOs present and persisting: App/ProfileCard/StatsCard/
  ActionButton, `useState`, `props`, `onClick`.
- **B. Continuity — PASS.** (1) *Component tree grows?* Yes — ProfileCard born L1, reused via props
  L2, StatsCard added L3, ActionButton+state L4, list of ProfileCards L5, and **L6 assembles the
  full tree** (diagram shows App → ProfileCard, StatsCard, ActionButton together). (2) *map() bridge
  to JS Path 2?* — **was missing → patched:** L5 introduced `map()` as "a powerful tool" as if new;
  the blueprint says use it as JavaScript the learner ALREADY KNOWS and not re-teach it. Added a
  bridge to JavaScript Path 2 (blueprint↔content mismatch, same class as the JS-P2→P1 bridge). (3)
  *Same UI, not fresh mini-apps?* Yes — one growing tree, ProfileCard is the recurring anchor (156
  mentions).
- **C. Educational Quality — PASS.** Correct gradient Component → Props → Composition → State →
  Lists → assembly; "thinking in components" framing dominates over JSX-syntax drilling.

**Two patches** (both real defects, not preference): a **GATE** — L6's `main_explanation` was
wrapped in an outer ```` ```markdown ```` fence (renders as a code block) → unwrapped; and the L5
map() bridge above. **Logged, not patched:** L4 teaches `useState` on ActionButton fairly in
isolation (the existing ProfileCard/StatsCard tree isn't re-drawn until L6) — a "could be richer",
the same focused-example class as JS Path 1's fresh examples, so logged for consistency with the
freeze rule rather than patched. Engine: **0 gate / 0 warn / 1 advisory / PASS.**

## FastAPI Path 6 — "Relationships & Ownership" — FROZEN (2026-07-24)

Per-user task ownership — the `user_id` FK deferred from Path 5. Invariant-first blueprint (owner-scoping
enforced at the query layer, cross-user access → 404, owner resolved from `get_current_user`, never a
client body). Extends the secured Task API from Path 5; same endpoints, now owner-scoped.

Self-review (invariant checks read, not just counted):
- **Invariants honored.** L1 `user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'),
  nullable=False)`; L2 relationship BOTH directions (`User.tasks` ↔ `Task.owner`, `back_populates`); L3/L4
  scope at the **query layer** (`.filter(Task.user_id == current_user.id)` on reads AND on update/delete),
  not just the route; L4 create sets `user_id=current_user.id` from the token; cross-user access returns
  **404 not 403** (403 count = 0). L5 Alembic migration uses `op.create_foreign_key(..., ondelete='CASCADE')`.
- **Zero scope leaks:** no RBAC/roles/permissions, admin override, sharing/teams, refresh tokens, async, or
  soft-delete anywhere.

**Two patches (both real defects):** a **GATE** — L3's `main_explanation` had `def get_tasks(self, db,
skip=0, limit=10, current_user)` (a non-default param after defaults → SyntaxError); reordered to match the
already-correct `practical_explanation` version. And **Invariant 1** — the *model* FK `ForeignKey('users.id')`
omitted `ondelete='CASCADE'` in 6 places (L1/L2/L3/L6) while the prose and the L5 migration had CASCADE;
added it so the model matches the migration (repo rule: declare DB behaviour on the model, not only the
migration). Engine: **0 gate / 0 warn / 2 advisory / PASS.** First path built end-to-end under the stabilized
Lead workflow with an owner-drafted-then-approved blueprint.

> **Correction (framing, not content):** the blueprint labelled `ON DELETE CASCADE` as part of "INVARIANT 1
> … NON-NEGOTIABLE". That was wrong — `ondelete='CASCADE'` is a **persistence strategy, one valid
> implementation choice**, not a curriculum invariant. The real ownership invariant is *"every task belongs
> to exactly one user"* (`user_id` FK, `NOT NULL`). Future paths must NOT treat CASCADE as a conceptual
> invariant (soft-delete/audit could change the delete behaviour without changing ownership). The frozen
> content is fine (CASCADE is a valid choice); only the seed's *framing* was corrected. See
> `[[invariants-vs-implementation-choices]]`.

## React Fundamentals — "Interactive UIs: State, Forms & Lifting State" Path 2 — FROZEN (2026-07-24)

Continues React Path 1's **component tree** and makes it interactive (adds `ProfileForm`). First path whose
blueprint the owner **refined before approval** — notably adding the fundamental invariant *"UI is a
function of state"* (placed first) and the *compose → communicate* Path 1 bridge. Invariants are all
conceptual React truths (applying the [[invariants-vs-implementation-choices]] correction from Path 6).

Self-review:
- **Invariants honored (read):** controlled inputs `value={name}` + `onChange={handleChange}` (single source
  of truth); L4 lifts state to `App` (owns the profiles list) with props-down/callbacks-up; L3 form uses
  `onSubmit` + `preventDefault`; UI-as-function-of-state narrative present. No class components (the two
  `class` hits are "**avoid** class components" exclusion prose; `extends` = 0).
- **Continuity:** Path 1 tree persists — `App`/`ProfileCard`/`StatsCard`/`ActionButton` reused, `ProfileForm`
  added, `App` now owns state; L6 assembles the interactive tree. Zero scope leaks (no `useEffect`/Context/
  reducer/`useRef`/memo/fetch/router/Next.js/Tailwind/TypeScript/form-libraries).

**One patch:** the owner-added *compose → communicate* **Path 1 bridge** was absent from the generated
content (`Path 1` = 0, `compose` = 0) — added it to L1 (blueprint↔content gap, same class as the JS-P2→P1
bridge). Engine: **0 gate / 0 warn / 2 advisory / PASS.**

### Three experiments, one result: the methodology never needed a redesign

FastAPI (backend ecosystem) · ASP.NET (second, substantially different backend) · JavaScript
(concept-centric course). All three: structural review held, only framework/language-level domain nits,
no change to blueprint structure / review flow / freeze rule / authority model. The next move is **use**,
not more abstraction — apply to new technologies; promote methodology changes only on repeated evidence.
(Also: during the JS review the automated scan gave a false signal that reading corrected — the third
"verifiers need verifying"; the review revising its own conclusion is evidence against confirmation bias.)

## ASP.NET Core Path 1 — "Getting Started with ASP.NET Core Web API" — FROZEN (2026-07-24)

The **first cross-framework validation** of the methodology. 6 lessons, new Technology (.NET) + Domain
(ASP.NET Core), Controllers (not minimal APIs). Read-only Todo API on an in-memory `List<TodoItem>`.

**The four experiment questions all answered positive:**
1. Blueprint methodology survived unchanged (same seed → generate → engine → review → freeze).
2. Universal invariants inherited naturally.
3. The Validation Engine **degraded gracefully** — 0 gate / 0 warn across 6 lessons of C#; the
   Python/SQLAlchemy gates found nothing (no false positives). Universal checks (fence, exercise,
   cco_presence, continuity) ran and passed.
4. Domain review stayed framework-specific.

**Domain review — one nit, hand-patched:** L1's first controller returned `List<string>` instead of the
canonical `List<TodoItem>` (Architecture/CCO category — the entity present in prose but not used as a
type). The blueprint pinned `TodoItem` correctly, so this was an *implementation* drift, not a
*methodology* problem. Patched (`patch_aspnet_path1`) to define a plain `TodoItem` class and use it from
lesson 1 — no DB/DTO complexity, pure conceptual continuity. Re-validated by the engine (not a script).
Honest note: my own ad-hoc scan false-flagged `app.MapControllers()` as a minimal-API leak; reading
caught it — **verifiers need verifying** at every layer.

### Cross-framework verdict (evidence-backed, no overclaim)

> **Methodology v1 has survived independent application across two substantially different backend
> ecosystems (Python/FastAPI and C#/ASP.NET) without requiring methodological changes.** Changing
> frameworks changed only the domain review — the process, blueprint structure, review flow, freeze
> rule, validation philosophy, and authority model were untouched (Principle #16).

Not "proven" — *survived*. The next real test is a **frontend** framework (JavaScript → React), whose
educational topology (components, state, rendering, hooks, build tools) is a genuinely different
dimension. If the methodology holds there with only new framework invariants, that is the strongest
validation. Also surfaced: **CCOs are conceptual, not lexical** (`Task` → `TodoItem`, because C#
reserves `Task`), and the L1 nit is exactly the semantic gap a future **Framework Adapter** (v2, not
yet built) would catch — a check the string-based `cco_presence` cannot: "canonical entity present in
prose but not used as a type."

**Strategic:** ASP.NET is now a **Preview track** (Path 1 only; publishing + the "Path 2–7 coming soon"
UI are the user's calls). Curriculum priority reorders to: finish FastAPI (backend track) → JavaScript →
React → Next.js → React Native (the frontend ecosystem that mirrors Praxis's own stack) → complete
ASP.NET later.

## FastAPI Path 5 — "Securing the Task API with JWT Authentication" — FROZEN (2026-07-24)

6 lessons, 24 sections, 59 exercises. Auth-only (per-user ownership is Path 6). **The first path taken
end-to-end through the Curriculum Validation Engine** — its acceptance test.

- **Structural review PASSED** — every invariant honored: task endpoints unchanged except a 401 when
  unauthenticated; the auth system self-contained and consumed via `get_current_user` (Authentication
  Boundary); passwords never leaked (only `pwd_context.verify`); stateless JWT via `oauth2_scheme`;
  canonical Task unchanged, canonical User added; NO ownership/FK.
- **Validation Engine caught the one GATE automatically** (an `if` whose body was only a comment) —
  the exact bug previously found by a hand-written `verify_p5.py`. All 9 L1-only `cco_presence` WARNs
  resolved once the full path was generated (complete CCO coverage, zero drift). Re-verification after
  the hand-patch was done **by the engine, not a throwaway script** → 0 gate / 0 warn / advisory.
- **Domain hand-patch** (`patch_fastapi_path5`, update-only): the syntax stub; SQLite → PostgreSQL in
  L1 (reference-architecture drift); one JWT library across L4 (python-jose); an honest note framing
  L5's in-memory token-flow demo against the real UserRepository; a Path 4 → Path 5 bridge line.

### Evidence: "Reference Architecture Drift" is now a STRONG candidate (still not built)

Path 5 showed the same class twice — SQLite (L1) and an in-memory `users_db` (L5) — a within-path
recurrence. Lifecycle: `observed → repeated within a framework (STRONG candidate) → seen in another
framework (promote to validator)`. Storage drift is a subtype of the broader **Reference Architecture
Drift** (a path silently switching backend / ORM / JWT lib / DI from the established stack). Held per
"stabilize before expanding": the engine is proven; use it on Path 6 / React / ASP.NET before adding a
generic architecture-drift check. Logged in the [validation-engine spec](validation-engine-spec.md).

### The freeze workflow is now canonical

```
update-only patch → dry-run (assert every edit) → commit → Validation Engine → PASS → freeze
```

## FastAPI Path 4 — "Database Evolution with Alembic" — FROZEN (2026-07-24)

6 lessons, 24 sections, 58 exercises. Blueprint: evolve the Path 3 schema (add a `priority` column)
via Alembic **without changing the public API** — the first path authored with the invariant-first
structure (North Star / Invariants / pinned field / Lesson Sequence / Exclusions). Sections 8–9,
deterministic gate 0 flagged, 0 Python-syntax errors, 58 exercises / 0 orphan attempts.

**Structural review PASSED on the first generation** (schema evolves, API + repository unchanged,
migrations-only, additive field with default). Then a targeted domain hand-patch (`patch_fastapi_path4`,
update-only):
- **`task` → `tasks` table-name drift** (14 refs across L1/L2/L3/L5) — Path 3's model is
  `__tablename__ = 'tasks'`; the migrations targeted a non-existent `task`. The dominant fix.
- **Model `default='medium'` → `server_default='medium'`** (L4) — the repo's own CLAUDE.md gotcha
  (DB-level default must be on the model, not only the migration).
- **`TaskUpdate.priority` default `'medium'` → `None`** (L4) — a PATCH field omitted means "unchanged".
- **Repository continuity** (L4) — restored Path 3's `TaskRepository` class (`self.db`) in place of a
  bare global-`db` function, and made the point that it is *unchanged*.

### This path is the EVIDENCE that Critical Continuity Objects work

The Path 4 seed **pinned the field name `priority`** but NOT the table name `tasks`. Result:
`priority` had **zero drift** across all six lessons; the unpinned table name **drifted** to `task` in
four of them (the generator defaulted to the class name). Not an anecdote — a controlled result. So the
CCO section is **mandatory from Path 5 on**, and the blueprint order is now fixed and evidence-driven:

```
North Star → Invariants → Critical Continuity Objects → Lesson Sequence → Exclusions
```

We are not training the generator; we are **engineering constraints**. Path 2 gave the review
framework, Path 3 gave invariants, Path 4 validated CCOs — a reusable curriculum-authoring methodology
that will carry to React, ASP.NET Core, LangGraph, and beyond.

## Blueprint is a first-class engineering artifact (established Path 3→4, 2026-07-24)

Path 4 Lesson 1 passed **structural review on the first generation** — the invariant-first blueprint
worked. This confirmed the causal chain the paths kept demonstrating:

```
Better architecture → better blueprint → better invariants → better generation
```

**Prompt tuning is secondary; the blueprint is where quality is decided.** Every path blueprint, from
Path 5 onward, must be authored in this fixed structure (not planning prose):

1. **North Star** — one sentence.
2. **Non-negotiable Invariants** — numbered, explicit, testable.
3. **Critical Continuity Objects** — the exact names the generator must NOT touch or rename, e.g.
   `Task`, table `tasks`, field `priority`, `TaskResponse`, `TaskRepository`, the `/tasks` routes.
   (New in Path 4: pinning names is *more concrete* than a structural invariant and prevents the
   `tasks`→`task` class of continuity bug directly.)
4. **Lesson Sequence.**
5. **Explicit Exclusions.**

Structural review then has a single dominant question per path (e.g. Path 4: "did the schema evolve
without changing the app's public behaviour?"); domain review runs the path's hotspot checklist.

## Internal QA — FastAPI Paths 1–3 continuity review (2026-07-24)

A cross-path **learner-journey** audit (NOT a generator/per-path review), run at 18 lessons — the last
point it is cheap. Verdict: the journey is continuous; the **P2→P3 seam is strong** (built under the
invariants), the **P1→P2 seam was soft** (P1 predates the invariants). No contradictions; the canonical
Task `{id,title,description,completed}` and the `/tasks` surface hold from P2 onward.

**Three seam repairs applied** (`patch_fastapi_continuity`, update-only, dry-run→commit):
1. **P2 opening bridge** — P2 L1 now names the Path 1 read-only Task API it evolves ("the same
   application, the same `/tasks` endpoints").
2. **Collection endpoint `/tasks/` → `/tasks`** normalized across P2 (a real FastAPI routing
   difference). Item URLs like `/tasks/1` are correct and were left untouched (7 preserved).
3. **P1 last-lesson bridge** — the P1 recap now tells the learner the next path continues *this same*
   Task API rather than starting a new project.

**Deliberately NOT done** (freeze rule + consistency-over-preference):
- **No P1 rewrite** — P1's example leans on `/items` before the `/tasks` recap; that is generic
  pedagogy, not a structural defect, and rewriting a frozen path to chase it is exactly what the freeze
  rule forbids. The two bridge paragraphs close the mental gap without a rewrite.
- **No `uv` migration** — the whole curriculum is consistently on `pip`; consistency beats preference.
  If the ecosystem ever moves to `uv`, migrate all paths at once. (Still tracked as B2.)
- **No terminology cleanup** — "endpoint"/"route" are used interchangeably; a future *authoring style
  guide* (canonical: endpoint; secondary: route) will settle it. Not a course patch.

**Milestone: Internal QA gate (Paths 1–3) reached.** Next is Path 4 (blueprint: user; likely Alembic
migrations per the roadmap Path 4→Auth→Testing→Advanced).

## Deferred maintenance — Python Fundamentals content pool (NOT a Path 2 blocker)

Running the validators over the canonical pool (`content_pool/python/fundamentals/`) surfaced
**23 deterministic findings across 15 of 62 lessons** (12 duplicate questions, 11 option issues).
These are in *already-frozen* Python Fundamentals content, **not** in the FastAPI work, and they do
**not** block FastAPI Path 2. Parked here deliberately so chasing them cannot derail curriculum
development — the whole point of the engine was to stop polishing and start building.

When picked up as its own maintenance pass:
- Repair at the **pool** layer, not the DB — the pool is canonical, the DB is its projection
  ([ADR 0015](../decisions/0015-content-pool-is-the-canonical-faithful-curriculum-store.md)). Either
  add a pool-level repair mode to `regenerate_flagged_slots`, or repair the DB then `export_pool`.
- Dry-run → regenerate flagged slots only → spot-check a sample → re-freeze.

Separately: **21 `failed` lesson rows** exist in the dev DB (LLM-unavailable during a later re-plan).
Their pool counts already match the generated counts, so they are **not** missing from production —
they are residue of a failed expansion whose titles overlap existing frozen lessons. Archive/delete
them; do **not** regenerate (that would duplicate frozen content). Also not a Path 2 blocker.

## Authority model (the rule B10 encodes)

```
Generation → Deterministic validation → LLM review (ADVISORY) → Human review
                    │                          │
              can reject/retry            can only flag,
              and mutate content          explain, prioritize
```

A deterministic validator is correct *by construction* — "these two options are the same
string" admits no doubt. An LLM reviewer is correct only on average, and a confident wrong
verdict is indistinguishable from a confident right one at the point of use. So **final
authority over content changes stays with the deterministic rules and human review.** An
LLM's role here is to direct attention, never to rewrite.

The next generator batch must not quietly erode this: a future prompt improvement to the
auditor raises its average quality but never makes it correct-by-construction, so it still
does not earn mutation rights. Only measured reliability does.

_Last updated: FastAPI Path 1 — full batch review (6 lessons, 24 sections, 60 exercises),
then B6 + B7 implemented._

## content_pool capture (ADR 0015) — status & blockers (2026-07-24)

**Correction to "freeze":** per [ADR 0015](../decisions/0015-content-pool-is-the-canonical-faithful-curriculum-store.md)
a path is only truly *frozen* once captured into `content_pool` as faithful JSON (the pool is the record,
the DB is a projection). Earlier "FROZEN" records above were premature — the content lived only in the DB +
these docs, never in the pool. `export_content_pool` (not the lossy `pool_service`) is the canonical exporter.

Capture run 2026-07-24 (`export_content_pool <tech> <domain>`, manifest counts cross-checked vs DB, JSON
structural faithfulness checked: every exercise has `slot_key`+`solution`, lessons have `exclusions`,
sections have `score`):

**COMPLETE (2026-07-24).** All curriculum is now in `content_pool` as faithful JSON — the whole pool
was validated by a **from-scratch rebuild in a scratch DB**: every scope imports with exact counts, the
two v2 scopes round-trip byte-identical, and dual-format import (v1+v2) works. The live DB was never
touched (scratch DB used throughout; `python` tech left soft-deleted).

- ✅ `dotnet/aspnet-core` — ASP.NET P1 (1 path / 6 / 24 / 58), **v1**
- ✅ `javascript/react` — React P1+P2 (2 / 12 / 48 / 117), **v1**
- ✅ `python/fundamentals` — Python Fundamentals (7 / 62 / 248 / 619), **v1** (pre-existing, faithful)
- ✅ `python/fastapi` — FastAPI P1–6 (6 / 36 / 144 / 354), **v2**
- ✅ `javascript/javascript-fundamentals` — JS P1+P2 (2 / 12 / 48 / **113**), **v2**

**How the two blockers were resolved:**
1. **JS Fundamentals data-loss (FIXED) → pool schema v2.** Lesson slug is unique only *within* a framework;
   JS P1 & P2 both end with "Evolving playground.js" (`evolving-playgroundjs`), so v1's flat lesson-slug
   keying dropped 10 exercises + one lesson's sections. **`export_content_pool` now nests sections/exercises
   by path→lesson (`schema_version` 2)**, and `import_content_pool` reads both v1 (flat) and v2 (nested), so
   the 3 committed v1 pools stay valid untouched. JS Fundamentals now captures all 113 exercises. Also made
   the exporter robust to a few FastAPI rows whose `options` were Python-repr (not JSON) — normalised to a
   clean list, faithful round-trip preserved.
2. **FastAPI on the soft-deleted `python` tech (WORKED AROUND).** Exported under the canonical `python`
   slug (matching the existing `python/fundamentals` pool) via a **guarded temporary un-delete** of the
   `python` tech — reverted immediately in a `finally`, verified still-deleted afterwards. The pool is now
   canonical (all Python under `python`); the live-DB **python/python-2 duplication remains a separate infra
   cleanup** (see [hierarchy-canonical-migration-plan](../plans/hierarchy-canonical-migration-plan.md)) — a
   rebuild *from the pool* would collapse it to one `python` tech.

**Still open (separate task, NOT blocking):** the flat `<tech>/<domain>/` layout drops the domain tree —
React exports flat to `javascript/react/`, losing its `Frontend Development` parent; `import_content_pool`
assumes a single top-level leaf. Own ADR/fix later.

**Deployment:** the pool is a **manual** `import_content_pool <dir> --status draft` step on prod (per
owner decision — no automated prod import). The importer is ADR-0015-validated (faithful from-scratch rebuild).

## 📋 Deferred: FastAPI V1 authoring-pipeline retrospective (documentation task, not urgent)

Owner decision 2026-07-25: FastAPI V1 is frozen (`fastapi-v1`, releases.md); the retrospective is
deliberately DEFERRED so execution shifts to curriculum authoring while the pipeline is warm. When
picked up (fine in ~2 weeks), cover: what worked in the authoring pipeline; where manual intervention
was needed (bridges ×3, slot repairs, concurrent-session CI collisions); automation candidates
(bridge-presence as an engine WARN, gen-status poll tooling, scripted release sequence); candidate new
B6/audit rules; generation quality stats. Until then: methodology/CCSS untouched absent repeated evidence.
Active workstream: React → Next.js → React Native → Docker → Kubernetes → AWS, each via
authoring-lifecycle.md unchanged.
