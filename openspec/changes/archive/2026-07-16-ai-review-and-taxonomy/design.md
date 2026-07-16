## Context

This design was already through 3 rounds of external architecture review before this OpenSpec
change was opened; the full review history and reasoning lives in
`docs/plans/ai-content-qa-and-taxonomy-check.md` (status: "approved for implementation"). This
document summarizes the settled design for implementation; see that plan doc for the rejected
alternatives and the reasoning behind each trim.

Two independent gaps share one shape — "an AI generates/creates something, nothing independently
checks it, only a human catches problems if they happen to look":
1. Lesson generation self-reviews (same model scores its own section), with no independent,
   whole-lesson check.
2. Nothing stops an admin creating a Technology that should really be a Framework nested under
   an existing Technology (e.g. "FastAPI" as top-level instead of under "Python").

Both fixes are advisory, never a hard gate — the admin stays in control.

## Goals / Non-Goals

**Goals:**
- Independent (not self-graded) quality signal per generated lesson: cheap deterministic checks
  first, then one structured LLM review call.
- Review history persisted per lesson (every regeneration produces a new run, nothing overwritten
  in place), queryable by score without JSON-path queries.
- Bulk generation (`generate-all`) stays cheap by default; single-lesson generate/regenerate gets
  reviewed by default. Admin can manually trigger a review later either way.
- A taxonomy lookup that resolves the common Technology-vs-Framework cases from a maintained table
  with zero LLM calls, escalating to an LLM only for genuinely unrecognized names, and learning
  from admin-approved answers over time.
- Taxonomy classification stays a generic "what is this" service, fully decoupled from the
  Technology/Framework models and from `admin.py`'s create flow — reusable later for search,
  recommendations, or content-pool import.

**Non-Goals (explicitly deferred to Phase 2, see plan doc):**
- Multiple reviewer "personas" (professor/engineer/writer/student) as separate LLM calls — v1 is
  one structured call covering all score dimensions.
- A full N-level taxonomy hierarchy (Domain → ... → Concept) — v1 is flat `kind` + one `parent_id`.
- Curriculum-level review (prerequisite ordering, difficulty progression across a framework's
  lesson sequence, learning-outcome coverage) — a different unit of work than reviewing one lesson.
- A generalized "AI Evaluation Engine" abstraction over Reviewers/Validators/Classifiers — premature
  with only 2 consumers today.
- Per-provider token-usage/cost tracking on review runs — `llm_service.py`'s provider methods don't
  currently extract usage from responses; not worth new per-provider plumbing for this change alone.
- Retroactive re-classification of existing Technologies against the new taxonomy table.

## Decisions

**Two-layer review, one LLM call, not three.** Layer 1 (`lesson_validators.py`) is pure Python,
zero tokens, pluggable (`VALIDATORS: list[Validator]`, each a small callable) — adding a 5th check
later is "append to the list." Layer 2 (`llm_service.review_lesson`) is a single structured-JSON
call scoring accuracy/pedagogy/completeness/beginner-friendliness plus findings (with per-finding
`confidence`) and suggestions, merged into one call instead of one call per dimension — tripling
review cost for marginal early value isn't justified without evidence a single pass misses things.

**Compute/persist split follows the existing repository convention.** `review_lesson` (Layer 2)
and `run_validators` (Layer 1) together produce a plain `ReviewResult` with no DB access; a new
`review_repository.py` is the only thing that reads/writes `LessonReviewRun`. This is the same
`services/` vs `repositories/` split every other model in this codebase already follows
(`content_repository`, `progress_repository`, `user_repository`) — not a new pattern.

**`LessonReviewRun` stores key metrics as real columns, not just JSON.** `overall_score`,
`accuracy_score`, `pedagogy_score`, `completeness_score`, `beginner_score`, `finding_count`,
`error_count`, `gap_count` are queryable columns; `validator_results` and `ai_review` keep the full
raw payload alongside for anything not worth its own column. Modeled on how `GenerationRun`
already accumulates history across regenerations — every review is a new row, nothing overwritten.

**Reproducibility metadata is mandatory on every run.** `prompt_version`, `review_model`,
`review_provider` are stored per run so a score change months later is traceable to "the prompt
changed" vs. "the model got worse," rather than being a mystery.

**Score weights and prompt version are named constants, not scattered magic numbers.**
`REVIEW_SCORE_WEIGHTS = {"accuracy": 0.35, "pedagogy": 0.30, "completeness": 0.20,
"beginner_friendly": 0.15}` and `REVIEW_PROMPT_VERSION = "v1"` live at the top of the review
service module — a one-line edit to retune, not a migration, and deliberately not a DB-backed
admin-editable setting since nothing today needs runtime tuning.

**Review trigger is a boolean, not an enum.** `run_review: bool = True` threaded through
`generate_lesson_workflow`/`fill_gaps_workflow`; `generate-all` passes `False` explicitly. Only two
real cases exist today (bulk vs. single-lesson) — a richer state machine is speculative until a
third real case shows up.

**Review failures are caught-and-logged, never fail generation.** The review step sets
`GenerationRun.review_status = "failed"` and returns, the same failure posture as
`_notify_failure_step` elsewhere in the workflow — an admin's lesson generation must never break
because the independent review call (a nice-to-have) errored.

**Taxonomy is a flat `kind` + `parent_id`, not a deep hierarchy.** `TaxonomyEntry(id, name,
aliases: JSON list, kind: technology|framework|library, parent_id: nullable self-FK, source:
seed|ai_approved, created_at)`. `parent_id` is an ID, not a `parent_name` string — names get
renamed ("Java" → "Java SE" happened historically) and a string reference would silently go stale;
an ID survives the rename. Flat is enough for the real Python/FastAPI/Flask case and is additive to
extend later.

**Taxonomy classification is lookup-first, LLM-fallback, self-learning.** `classify()` normalizes
and checks `TaxonomyEntry.name`/`.aliases` first (zero LLM calls on a hit); a miss calls
`llm_service.classify_technology`, which returns a *name*-based parent (the LLM has no notion of
internal row IDs) that `taxonomy_service` resolves to an ID before it's ever stored. If the admin
accepts the suggestion, the answer is written back with `source="ai_approved"` — next lookup of
that name or alias hits the table with no LLM call.

**Taxonomy service is hard-isolated from Technology/Framework.** `taxonomy_service.py` must never
import or query `Technology`/`Framework`, and never knows `admin.py`'s create-Technology flow
exists. `classify(name, description, existing_names: list[str])` takes `existing_names` as a plain
argument fetched by the *caller* (`admin.py`, via the existing `GET /technologies`). This keeps the
service reusable for search/recommendations/content-pool import later without those callers needing
to know about the admin console's specific create-flow.

**`POST /admin/technologies/classify` is a dry run before creation, not a hook inside creation.**
Checking before create avoids ever having a stray wrong-taxonomy Technology row if the admin takes
the suggestion; accepting redirects into the existing create-Framework flow, pre-filled, rather
than making the admin start over. `POST /admin/technologies` itself is unchanged.

**Model/provider config is explicit, not a hardcoded heuristic.** New `REVIEW_LLM_PROVIDER` setting
(empty by default → falls back to the normal `_chat()` failover chain, i.e. whatever generated the
lesson); if set, `review_lesson` calls that provider directly. Replaces an earlier "just prefer
Gemini" heuristic with an operator-controlled, documented choice.

## Risks / Trade-offs

- **[Risk] One extra LLM call per single-lesson generation/fill-gaps run adds cost and latency.**
  → Mitigation: admin-side only, never learner-facing; `generate-all` explicitly skips review by
  default; manual "Review now" exists for anything skipped.
- **[Risk] The independent AI reviewer can itself hallucinate a finding.** → Mitigation: advisory
  only, never auto-applied; every finding carries `confidence` so the UI can de-emphasize
  low-confidence ones; findings are individually dismissible/acknowledgeable.
- **[Risk] `review_status`/`LessonReviewRun` schema needs to be right the first time to avoid a
  second migration soon after.** → Mitigation: schema already carries 3 rounds of external review
  refinement (queryable columns, reproducibility metadata, pluggable validators) — see plan doc.
- **[Risk] Taxonomy seed data goes stale as new frameworks emerge.** → Mitigation: same maintenance
  shape as the existing `python_topics.json` seed convention; self-learning from admin-approved
  answers reduces reliance on the seed alone over time.
- **[Trade-off] Taxonomy LLM fallback is non-deterministic exactly where names are novel/obscure.**
  Accepted: this is the lowest-stakes place for it to be non-deterministic (advisory, admin
  decides), and it's precisely the case a fixed lookup table can't cover.

## Migration Plan

1. `TaxonomyEntry` and `LessonReviewRun` are new tables — picked up by `Base.metadata.create_all`
   on next backend startup, no Alembic migration needed (hybrid-schema convention).
2. `GenerationRun.review_status` is a new column on an existing table — requires an Alembic
   migration (`alembic revision --autogenerate` + `alembic upgrade head`), per CLAUDE.md's
   hybrid-schema rule for ALTERs. Existing rows get `review_status = NULL`/a default of `skipped`
   so old `GenerationRun` rows read sensibly without needing a backfill script.
3. Seed `backend/app/seed_data/taxonomy.json` and its loader run as a two-pass insert (parents
   before children, resolving `parent_id` after parent rows exist) — same shape as the existing
   `python_topics.json` seeding convention, safe to re-run (idempotent on `name`).
4. Rollout order matches "Suggested implementation order" in the plan doc: validators → review
   compute/storage/pipeline hook → admin API/UI → taxonomy table/service/hook → taxonomy UI.
   Each stage is independently shippable and testable; nothing in a later stage is required for an
   earlier one to work correctly.
5. Rollback: both new tables and the new column are additive and unused by any existing code path,
   so reverting the code change alone (leaving the schema in place) is safe; no data migration to
   reverse.

## Open Questions

None outstanding — the design went through 3 external review rounds and is marked "approved for
implementation" in `docs/plans/ai-content-qa-and-taxonomy-check.md`. Phase 2 items (curriculum-level
review, retroactive taxonomy audit) are deferred by design, not open questions blocking this change.
