# Plan: AI content quality gate + Technology/Framework taxonomy check

Status: **approved for implementation** after 3 external review rounds. Round 3 (final)
confirmed the architecture and added 3 small structural boundaries — service/repository
separation, pluggable validators, and a hard taxonomy/curriculum isolation boundary. See
"Round 3 review synthesis" below. No further review rounds planned; next step is code.

## Problem

Two related gaps in how Praxis924 generates its curriculum, both boiling down to
"an AI generates something, and nothing independently checks whether it's *right*":

1. **Content quality.** Lesson generation already has a self-review loop
   (`llm_service.score_section` → if score < 7, `improve_section`, up to 2 rounds —
   see `backend/app/services/content_generation.py` / `generation_workflow.py`). But
   it's the *same model* grading its own work, so it shares its own blind spots. In
   practice, pasting generated lesson content into ChatGPT manually surfaces gaps the
   self-review missed. That manual step doesn't scale across many technologies.
2. **Taxonomy correctness.** The content model is `Technology → Domain → Framework → Lessons`
   (V2, ADR 0011 — this plan predates the Domain tier; the shape below still applies, with
   Domain sitting between Technology and Framework).
   Nothing stops an admin from creating "FastAPI" or "Flask" as top-level Technologies
   when they should logically be Frameworks nested under a "Python" Technology. Today
   there are only 2 Technologies in the DB (`AI Engineering`, `C Programming`), so this
   hasn't bitten yet — but nothing would catch it when it does.

Both are the same shape of problem: **an independent check**, advisory not a hard
gate — a human (the admin) stays in the loop and decides what to do with the finding.
The difference between them (per the external review, and correct): **Feature A is
genuinely judgment-heavy and needs an LLM; Feature B is mostly a lookup problem that
should reach for an LLM only as a fallback**, not on every call.

---

## External review synthesis

A full architecture review (see conversation) proposed a much larger design: a
4-layer review pipeline (deterministic validation → AI reviewer → pedagogical score →
suggestions) with reviewer personas, a `REVIEW_MODEL`/`GENERATOR_MODEL`/
`CLASSIFIER_MODEL` config split, a full CI-style "Review Run" history, a taxonomy
knowledge base with a 9-level hierarchy (Domain → Technology → Framework → Library →
Tool → Platform → Cloud Service → Protocol → Concept), and several new curriculum-level
checks (prerequisite ordering, difficulty progression, learning-outcome coverage).

**Adopted into this plan:**
- Deterministic (zero-token) validation *before* any LLM call.
- Review history modeled the same way generation attempts already are
  (`GenerationRun`) — not a single overwritable "the report", a sequence of runs.
- Explicit model-role config (`REVIEW_LLM_PROVIDER` env var) instead of a hardcoded
  "just try Gemini" heuristic.
- Taxonomy-lookup-first, LLM-only-on-miss, with the human-approved answer written
  back into the lookup table (self-learning) for Feature B. This is the single
  strongest point in the review — classifying every new Technology name with an LLM
  call is real, avoidable cost and latency for what's usually a solved lookup problem.

**Deliberately trimmed for v1 (see reasoning inline below), revisit in Phase 2/3:**
- Running the reviewer as 3-4 *separate* LLM calls (facts, pedagogy score, suggestions
  each as their own call) — v1 asks for all three in one structured-JSON call. Cost
  triples for marginal early value; revisit only if evidence shows a single pass misses
  things a split pass wouldn't.
- Reviewer personas (professor / engineer / writer / student) — the architecture
  should allow adding more prompts/perspectives later without a rewrite, but building
  4 parallel reviewers now is 4x the cost of v1 with no current evidence it's needed.
- The full 9-level taxonomy hierarchy — with 2 Technologies in the database today,
  building `Domain → Technology → Framework → Library → Tool → Platform → Cloud
  Service → Protocol → Concept` is speculative infrastructure. v1 ships a flat
  `kind` field (`technology` / `framework` / `library`) + `parent` reference, which
  covers the actual Python/FastAPI/Flask case and can grow into more levels later
  without a redesign (it's an additive column, not a structural rewrite).
- Curriculum alignment / difficulty progression / learning-outcome coverage — all
  genuinely valuable (the coverage one especially, since it directly extends the
  MCQ/objective-alignment work already done this session), but they're a different,
  bigger unit of work: reviewing a *framework's lesson sequence*, not a single lesson.
  Captured as Phase 2 below, not folded into the first slice.
- A generalized "AI Evaluation Engine" module (Reviewers/Validators/Classifiers/
  Scorers/Rubrics/Knowledge Base as its own subsystem) — right, eventually, at 2 call
  sites it's premature abstraction (CLAUDE.md's own guidance). Revisit once Phase 2
  adds a 3rd and 4th consumer and the shared shape is actually proven out.

---

## Round 2 review synthesis

A second review pass, after v2, raised 6 concrete points plus one optional feature and
one UX suggestion — all schema/reproducibility refinements, not architecture changes.
All adopted, with one deliberately simplified:

1. **Extract key review metrics into real columns**, not just buried inside a JSON
   blob — so "lessons with pedagogy < 6" or "average accuracy by technology" are plain
   SQL, not JSON-path queries. Adopted — see `LessonReviewRun` columns below.
2. **Store `prompt_version`, `review_model`, `review_provider` on every run** — so a
   score change six months from now is traceable to "the prompt changed" instead of
   "the AI got weird." Adopted.
3. **Don't hardcode the overall-score formula inline** — keep it in one named,
   easy-to-change place. Adopted, but simplified: a single `REVIEW_SCORE_WEIGHTS`
   constant (not a runtime-admin-editable settings table — no evidence yet that
   non-engineers need to tune this without a deploy; a one-line constant change is
   proportionate for v1).
4. **Add `confidence` to each finding** — lets the UI visually de-emphasize low-
   confidence findings, cutting reviewer fatigue. Adopted, trivial JSON schema addition.
5. **Taxonomy relations should use IDs, not names** (a `parent_name` string goes stale
   the moment something gets renamed). Adopted — `TaxonomyEntry.parent_id` (self-FK)
   instead of `parent_name`.
6. **Add a `review_status` field directly on `GenerationRun`** (`pending` / `completed`
   / `failed` / `skipped`) so the admin UI knows review state from the same fetch it
   already does for generation status, no second lookup. Adopted.

**Optional feature — review trigger policy** (skip review during bulk `generate-all`,
run it for single-lesson generate): adopted the *concept*, simplified the
*implementation*. The review proposed a 6-value `review_mode` enum
(`OFF`/`SINGLE_LESSON`/`FILL_GAPS`/`REGENERATE`/`BULK_SKIP`/`ALWAYS`); v1 ships a
single boolean parameter (`run_review: bool`, defaulting `True`) threaded through the
generation call, with `generate-all` explicitly passing `False`. Only two real cases
exist today (single-lesson generate vs. bulk generate-all) — a 6-state machine for two
real states is the same premature-abstraction call as the "AI Evaluation Engine" one
above. Easy to grow into a richer enum later if a third real case shows up.

**UX suggestion — quality badge tiers** (Excellent/Good/Acceptable/Needs Review/Major
Issues mapped from the numeric score): adopted as-is, trivial score→label mapping
function in the admin UI, alongside the raw numbers (not instead of them).

---

## Round 3 review synthesis (final — approved for implementation)

Third and final review pass confirmed the architecture (9.5/10 across the board) and
raised 3 structural points, all adopted, plus one optional metric:

1. **Separate "review execution" from "review persistence"** (strong recommendation).
   `llm_service.review_lesson(...)` computes a `ReviewResult`; a new
   `review_repository.py` (`backend/app/repositories/`) persists it as
   `LessonReviewRun`. The `_review_lesson_step` in `generation_workflow.py` becomes
   `result = review_service.review_lesson(...); review_repository.save(result)` —
   compute and store never mixed in the same function. **This isn't new complexity
   for Praxis924** — it's the exact `services/` (logic) vs `repositories/` (DB access)
   split CLAUDE.md already mandates and every other model in this codebase already
   follows (`content_repository`, `progress_repository`, `user_repository`). Adopted
   as a straightforward application of the existing convention, not a new pattern.
2. **Make the deterministic validators pluggable** — a `VALIDATORS` list of small
   validator callables/objects (each taking the lesson data, returning a list of
   findings) that `lesson_validators.py`'s entry point iterates over, instead of one
   function with a hardcoded sequence of checks. Adding a 5th validator later (code
   compilation, link checks, accessibility) becomes "append to the list," not "edit
   the pipeline function." Adopted — genuinely minimal added complexity for the
   extensibility it buys, per the review's own framing ("tiny design improvement with
   almost no extra complexity").
3. **Keep taxonomy fully isolated from Technology/Framework/curriculum** — hard
   boundary: `taxonomy_service.py` must never import the `Technology`/`Framework`
   models or query them directly. `classify(name, description, existing_names:
   list[str])` takes the existing-names list as a plain argument (fetched by the
   *caller* in `admin.py` via the existing `GET /technologies`, not by
   `taxonomy_service` itself) and only ever answers "what is this" — `{"kind":
   "framework", "parent": "Python", "confidence": 0.98}`. The admin API layer, not
   the taxonomy service, decides what that answer means for Technology/Framework
   rows. Adopted — keeps taxonomy classification reusable later for search/
   recommendations/content-pool import, none of which should need to know
   `admin.py`'s create-Technology flow exists.

**Optional — cost/latency observability:** add `review_duration_ms` (wall-clock
around the `review_lesson` call — trivial, provider-agnostic, adopted outright) to
`LessonReviewRun`. `token_usage` is **not** adopted for v1: checked
`llm_service.py` and confirmed none of the four provider methods (`_query_groq`/
`_query_gemini`/`_query_huggingface`/`_query_nvidia`) currently extract usage/token
counts from their responses — capturing it would mean new per-provider plumbing,
not a free column add. Revisit if/when usage tracking is added to `llm_service`
for other reasons; not worth blocking this plan on.

**Confirmed as-is, no changes:** single review LLM call, queryable score columns +
raw JSON retained side-by-side, prompt versioning, per-finding confidence,
`review_status` on `GenerationRun`, `run_review=False` for bulk generation,
ID-based taxonomy relations, lookup-first/AI-fallback classification. No reviewer
personas, no "AI Evaluation Engine," no 9-level taxonomy, no Phase-1 curriculum
review, no auto-applying findings.

---

## Feature A — Lesson quality review pipeline

### Goal
After a lesson finishes generating, run it through: (1) free deterministic checks,
then (2) one independent, structured-output LLM review — producing a per-generation
**Review Run** (findings + a rubric-based score + actionable suggestions), stored as
history and surfaced to the admin. Never auto-applied.

### Design

**1. Layer 1 — Deterministic validators (zero tokens), pluggable**
New `backend/app/services/lesson_validators.py`, pure Python, runs against the
already-persisted `LessonSection`/`Exercise` rows right after generation. Shaped
as a `VALIDATORS` list rather than one function with a hardcoded check sequence:
```python
class Validator(Protocol):
    def run(self, lesson: ContentItem) -> list[Finding]: ...

VALIDATORS: list[Validator] = [
    DuplicateContentValidator(),
    ExerciseAnswerValidator(),
    MarkdownStructureValidator(),
    ReadingTimeValidator(),
]

def run_validators(lesson: ContentItem) -> list[Finding]:
    return [f for v in VALIDATORS for f in v.run(lesson)]
```
Adding a 5th validator later (code-block compilation, link/image checks,
accessibility) is "append to `VALIDATORS`," not "edit the entry-point function."

Checks worth building now (cheap, directly catch real classes of bugs we've
already hit this session):
- `DuplicateContentValidator` — duplicate-paragraph / near-duplicate-sentence
  detection across the 4 sections (the exact repetition bug fixed earlier this
  session — this is a regression guard for it, not a one-time fix).
- `ExerciseAnswerValidator` — every `Exercise.answer` present and, for MCQ,
  matching one of `options` (this already exists as `is_valid_exercise_item` in
  `content_generation.py` — reuse it, don't reinvent).
- `MarkdownStructureValidator` — non-empty sections, at least one heading/list
  where the formatting guide in `llm_service.generate_section` asked for one.
- `ReadingTimeValidator` — sanity bound (too short to teach anything / absurdly
  long).

Explicitly **not** in v1 (would need infra we don't have yet, low value for the
effort right now): code-block compilation checks, image/link existence checks —
Praxis924 lessons don't currently embed external images/links in a way that makes
this urgent; revisit if/when that changes. The pluggable shape means adding them
later doesn't touch anything above this list.

**2. Layer 2 — Independent AI review (one structured call)**
Add `llm_service.review_lesson(*, title, topic, level, lesson_content) ->
LessonReview | None`. One call, one structured JSON response covering all three
of what the external review split into separate layers:
```json
{
  "score": {"accuracy": 8, "pedagogy": 7, "completeness": 8, "beginner_friendly": 9},
  "findings": [
    {"severity": "error|gap", "area": "...", "note": "...", "confidence": 0.82}
  ],
  "suggestions": [
    {"issue": "...", "recommendation": "...", "priority": "high|medium|low"}
  ]
}
```
This is the "professor" framing from the review (score pedagogy, not just
correctness) *and* the fact-check framing *and* actionable suggestions — merged
into one call instead of three, because for v1 the cost of 3 separate reviewer
personas isn't justified yet. Each finding carries a `confidence` (0-1) so the UI
can visually de-emphasize low-confidence ones — cuts reviewer fatigue at read time.

**Model config — adopting the review's point:** add `REVIEW_LLM_PROVIDER` to
`backend/app/core/config.py` (alongside the existing `GROQ_API_KEY`/
`GEMINI_API_KEY`/etc.), defaulting to empty (falls back to the normal `_chat()`
failover chain, i.e. "whatever generated the lesson"). If set, `review_lesson`
calls that specific provider directly. This replaces the earlier "just prefer
Gemini" heuristic with an explicit, documented choice the operator controls.

**Score weights — one named constant, not scattered magic numbers:**
`REVIEW_SCORE_WEIGHTS = {"accuracy": 0.35, "pedagogy": 0.30, "completeness": 0.20,
"beginner_friendly": 0.15}` at the top of the new review service module.
`overall_score` is computed from this at write time. Changing the weighting later
is a one-line edit, not a migration — deliberately *not* a DB-backed/admin-editable
setting for v1, since nothing today needs to tune it without a deploy.

**Prompt versioning:** a `REVIEW_PROMPT_VERSION = "v1"` constant next to the
weights, bumped by hand whenever the review prompt materially changes, and stored
on every run (see below). Without this, a score drift 6 months from now is
undiagnosable ("did the prompt change, or did the model get worse?").

**3. Storage — modeled on `GenerationRun`, with metrics as real columns**
New table `LessonReviewRun` (`backend/app/models/content.py`), FK'd to
`content_items.id` (`ondelete="CASCADE"`) and optionally to the `GenerationRun.id`
it reviewed. Every regeneration produces a new row — old runs stay as history,
exactly the way `GenerationRun` already accumulates across regenerations.

Columns — key metrics extracted for queryability (not buried in JSON), full raw
payloads kept alongside for anything not worth its own column:
- `id`, `lesson_id`, `generation_run_id` (nullable FK)
- `overall_score`, `accuracy_score`, `pedagogy_score`, `completeness_score`,
  `beginner_score` (Float) — so "lessons with pedagogy < 6" or "avg accuracy by
  technology" are plain SQL, not JSON-path queries
- `finding_count`, `error_count`, `gap_count` (Integer)
- `prompt_version`, `review_model`, `review_provider` (String) — reproducibility:
  which prompt version and which actual model/provider produced this run
- `validator_results` (JSON — Layer 1 output), `ai_review` (JSON — full Layer 2
  response, including per-finding `confidence` and the suggestions list)
- `review_duration_ms` (Integer) — wall-clock around the Layer 2 call; cheap,
  provider-agnostic, answers "how much does review add to generation time" without
  needing per-provider token-usage plumbing (which `llm_service` doesn't have yet)
- `status` (enum: `open` / `acknowledged` / `dismissed`), `created_at`

**4. Compute vs. persist — explicit service/repository split**
Following the same `services/` (logic) vs `repositories/` (DB access) convention
every other model in this codebase already uses (`content_repository`,
`progress_repository`, `user_repository` — CLAUDE.md's own backend convention):
- `llm_service.review_lesson(...)` (Layer 2) and `lesson_validators.run_validators(...)`
  (Layer 1) together produce a plain `ReviewResult` — pure computation, no DB access.
- New `backend/app/repositories/review_repository.py` — `save(lesson_id,
  generation_run_id, result: ReviewResult) -> LessonReviewRun`, `list_for_lesson(...)`,
  `update_status(...)`. All `LessonReviewRun` reads/writes go through here, nowhere
  else.
- The DBOS step (below) becomes `result = review_service.review_lesson(lesson);
  review_repository.save(lesson.id, run_id, result)` — compute and store are never
  mixed in the same function. Pays off the moment a second review consumer shows up
  (manual "Review now", a future framework-level review in Phase 2) — all of them
  produce the same `ReviewResult` shape and reuse the same repository.

**5. Pipeline hook — `backend/app/services/generation_workflow.py`**
New `@DBOS.step()` `_review_lesson_step`, called from `generate_lesson_workflow`
right after `_finish_run_step` (generation_workflow.py:~340), and equivalently
after a `fill_gaps_workflow` run. Calls Layer 1 + Layer 2 (compute), then
`review_repository.save(...)` (persist). Its own failure must never fail the
overall generation workflow — catch-and-log internally, same spirit as
`_notify_failure_step`, and sets `GenerationRun.review_status = "failed"` (see
below) rather than raising.

**`GenerationRun.review_status`:** add one column (`pending` / `completed` /
`failed` / `skipped`) directly to the existing `GenerationRun` model. The admin UI
already fetches `GenerationRun` rows for generation status — this means it knows
review state from that same fetch, no second lookup, which matters most during
bulk generation when an admin is scanning many rows at once.

**Review trigger control:** `generate_lesson_workflow`/`fill_gaps_workflow` take a
new `run_review: bool = True` param. The bulk `generate-all` admin action passes
`run_review=False` explicitly (sets `review_status="skipped"`); single-lesson
generate/regenerate leaves the default `True`. Admin can still trigger a review
later for a skipped lesson via a manual "Review now" action hitting the same step.

**6. Admin API — `backend/app/api/v1/admin.py`**
- `GET /content/{content_id}/review-runs` → `review_repository.list_for_lesson(...)`.
- `PATCH /content/{content_id}/review-runs/{id}` → `review_repository.update_status(...)`,
  mirroring the existing `IssueReport` status-update pattern.
- `POST /content/{content_id}/review-runs` → manually trigger a review run (for a
  lesson whose generation skipped it, e.g. after bulk generate) — same
  compute-then-persist call the pipeline hook makes.

**7. Admin UI — `frontend/src/app/admin/content/[contentId]/`**
Per the review's UI suggestion (a report-card, not a flat list): new
`_components/LessonQualityPanel.tsx` showing the latest run's scores as labeled
bars/numbers (accuracy/pedagogy/completeness/beginner-friendly) *plus* a simple
quality badge derived from `overall_score`:

| Score | Badge |
|---|---|
| 9-10 | Excellent |
| 8-9 | Good |
| 7-8 | Acceptable |
| 6-7 | Needs Review |
| <6 | Major Issues |

Findings below the score (dimmed if `confidence` is low), suggestions below that,
each dismissible. A collapsed "previous runs" list underneath using the same
history, so an admin can see the score trend across regenerations. Wire into
`_hooks/useLesson.ts` as a third parallel fetch alongside `getContentFull`/
`listRuns`.

### Tradeoffs / open questions (carried over, still open)
- **Cost/latency:** one extra LLM call per lesson generation/fill-gaps run,
  admin-side only (never learner-facing) — mitigated for bulk runs by
  `run_review=False` on `generate-all` (above).
- **False positives:** an LLM review can itself hallucinate a finding. This is
  exactly why it's advisory/dismissible, never auto-applied, and why `confidence`
  is tracked per finding.

---

## Feature B — Technology/Framework taxonomy, lookup-first

### Goal
When an admin creates a new Technology, tell them if it's more likely a Framework
under an existing Technology — using a maintained lookup table first, falling back
to an LLM only when the name is genuinely unrecognized. Suggest, never block.

### Design

**1. Taxonomy reference table — new, not the 9-level hierarchy**
New table `TaxonomyEntry` (`backend/app/models/content.py`): `id`, `name`,
`aliases` (JSON list — e.g. `["fast api", "fast-api"]`), `kind` (enum:
`technology` / `framework` / `library`), `parent_id` (nullable, self-referential
FK → `taxonomy_entries.id` — **not** a `parent_name` string: names get renamed
("Java" → "Java SE" is a real historical example), and a string reference would
silently go stale the moment that happens, while an ID survives the rename),
`source` (enum: `seed` / `ai_approved` — did this come from the initial curated
seed, or from an admin accepting an AI suggestion?), `created_at`. Deliberately
flat (`kind` + one `parent_id`, not a recursive N-level tree) — this covers the
real Python/FastAPI/Flask case; if a genuine need for deeper nesting shows up
later, it's an additive change, not a rewrite now.

Seed data: a small curated JSON (`backend/app/seed_data/taxonomy.json`, following
the existing `python_topics.json` seeding convention) covering the common cases —
Python (FastAPI, Flask, Django, Typer, Click), JavaScript/TypeScript (React, Vue,
Node.js, Express, Angular, Next.js), Java (Spring, Spring Boot), etc. This is
hand-maintained, not AI-generated, since it's the trusted ground truth the
fallback classifier's approved answers get added to. The seed script inserts
parent entries first (e.g. "Python"), then children referencing the resolved
`parent_id` (e.g. "FastAPI" → Python's id) — a two-pass insert, same shape as any
self-referential seed.

**2. Classification flow — `backend/app/services/taxonomy_service.py`, hard-isolated**
`classify(name: str, description: str, existing_names: list[str]) -> TaxonomyResult`.

**Isolation boundary (Round 3, adopted as a hard rule):** this module must never
import or query the `Technology`/`Framework` models, and must never know
`admin.py`'s create-Technology flow exists. It answers exactly one question —
"what is this thing" — and nothing about what to *do* with the answer.
`existing_names` is a plain list of strings the **caller** (`admin.py`, via the
already-existing `GET /technologies`) fetches and passes in; `taxonomy_service`
never queries `Technology` itself. This is what keeps it reusable later for
search, recommendations, or content-pool import — none of which should need to
know the admin console's Technology-creation form exists.

1. Normalize (lowercase, strip) and look up `name` against `TaxonomyEntry.name`
   and `.aliases` first. Hit → return immediately, **zero LLM calls**.
2. Miss → call `llm_service.classify_technology(name, description,
   existing_names)` (same shape as originally planned: returns
   `{"kind": "technology"|"framework"|"library", "parent_name": str|null,
   "confidence": float, "reason": str}` — the LLM naturally returns a *name*
   (it has no notion of our internal row IDs), adopting the review's "ask what
   is this, not is-this-a-technology" framing, since it's strictly more useful.
   `taxonomy_service` resolves `parent_name` to an existing `TaxonomyEntry.id`
   (or `null` if the parent itself isn't in the table yet) before this ever
   reaches storage — the LLM-facing shape stays name-based, the *stored* shape
   stays ID-based. This is the one place a name is allowed to appear, and only
   transiently in the response, never persisted as the relation itself.
3. If the admin accepts the AI suggestion, write it back into `TaxonomyEntry`
   with `source="ai_approved"` and the resolved `parent_id` — next time the same
   name (or an alias of it) is looked up, step 1 hits and no LLM call happens.
   This is the "self-learning knowledge base" from the review, scoped to what
   v1 actually needs.

**3. Hook point — `backend/app/api/v1/admin.py`**
`POST /technologies/classify` — a dry-run endpoint the frontend calls *before*
the create-Technology form submits, showing the suggestion first (checking
before creation avoids ever having a stray, wrong-taxonomy row if the admin takes
the suggestion). This is where the isolation boundary above actually gets
enforced: the endpoint handler fetches `existing_names` via the already-existing
`list_technologies` (admin.py:204-206) and passes it into
`taxonomy_service.classify(name, description, existing_names)` — `admin.py` knows
about Technologies, `taxonomy_service` never does. `POST /technologies` (existing,
`create_technology`, admin.py:195-201) is unchanged — still just creates.

**4. "Nest as a Framework" action**
If the admin accepts the suggestion, redirect into the existing "create
Framework" flow (`POST /technologies/{tech_id}/frameworks`, admin.py:292-308)
pre-filled with the name, rather than making them start over.

**5. Frontend — `frontend/src/app/admin/page.tsx`**
The create-Technology form (`handleCreate`, lines ~109-123) calls
`/technologies/classify` first; a confirmation step shows the suggestion (if any)
before the real create call fires.

### Tradeoffs / open questions
- **Seed maintenance:** the curated taxonomy file needs occasional upkeep as new
  frameworks emerge — acceptable, since it's exactly the same shape of effort as
  maintaining `python_topics.json` already is.
- **Not deterministic where it matters least:** the LLM fallback only runs for
  genuinely novel/obscure names, which is precisely where a wrong "confidence:
  0.6" suggestion is lowest-stakes (advisory, admin decides).
- **Retroactive audit** (re-classify existing Technologies against the taxonomy)
  is still deferred — cheap to add later since `Framework.technology_id` is a
  plain FK (`UniqueConstraint` on `(technology_id, slug)` handles collisions), but
  not needed while the catalog has only 2 Technologies.

---

## Phase 2 (explicitly deferred, not forgotten)

Real, high-value ideas from the review that are a different unit of work (framework-
level, not lesson-level) — worth committing to the roadmap, not to the first slice:
- **Curriculum alignment review**: does a framework's lesson *sequence* respect
  prerequisites (e.g. pointers taught before `malloc()` depends on them)?
- **Difficulty progression check**: flag jarring difficulty spikes/dips across a
  framework's ordered lessons (Easy → Easy → Advanced → Easy).
- **Learning-outcome coverage**: per lesson, does explanation → exercises → quiz
  actually cover every stated objective? (Directly extends this session's
  MCQ/exercise-relevance work — a natural Phase 2 for `LessonReviewRun`.)

These reuse `LessonReviewRun`'s storage shape (a "framework-level" review run
sibling to the lesson-level one) rather than needing new infrastructure — good
evidence the Phase 1 storage design is the right shape to build on, not a
sign it should already include them.

## Suggested implementation order
1. Feature A: pluggable deterministic validators (immediate value, zero cost, no
   LLM dependency to get right first).
2. Feature A: `review_lesson` (compute) + `LessonReviewRun` model +
   `review_repository.py` (persist) + pipeline hook, wired with the
   `run_review`/`review_status` trigger control.
3. Feature A: admin API + UI (quality panel + history).
4. Feature B: `TaxonomyEntry` table + seed data + isolated `taxonomy_service.classify`
   (lookup-first, LLM fallback) + `admin.py` hook (fetches existing names, calls in)
   + UI.
5. Phase 2 items, once Phase 1 is in use and its shape has proven out in practice.
