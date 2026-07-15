## 1. Data model

- [ ] 1.1 Add an `ErrorCorrectionCache` model in `models/content.py` (or a new `models/lucy_cache.py`) with columns: `id`, `exercise_id` (FK → `Exercise`, indexed), `is_correct` (bool), `normalized_answer` (str), `explanation` (text), `created_at`, and a nullable `expires_at` for the TTL backstop. Add a unique constraint on `(exercise_id, is_correct, normalized_answer)`.
- [ ] 1.2 Import the new model in `main.py` so `Base.metadata.create_all` auto-creates the table (new table → no Alembic migration, per the repo schema rule). Confirm the copyright header is on any new file.
- [ ] 1.3 Verify the table is created on startup (`docker compose up -d --build backend`; check logs / `\dt` shows the table).

## 2. Cache repository

- [ ] 2.1 Add `repositories/error_correction_cache_repository.py` with `get(db, *, exercise_id, is_correct, normalized_answer)`, `put(db, *, exercise_id, is_correct, normalized_answer, explanation)` (upsert; ignore-on-conflict), and `delete_for_exercise(db, exercise_id)`.
- [ ] 2.2 Add a `_normalize_answer(text)` helper (trim, lowercase, collapse internal whitespace) used to build the key. Treat `None`/empty as a distinct explicit value (do not cache-collide "no answer" with a real answer).
- [ ] 2.3 Make all repository calls best-effort at the call site (see 3.4): the repo may raise, callers catch/log and continue.

## 3. Wire into Lucy's error-correction path

- [ ] 3.1 In `services/lucy_service.py`, in the error-correction branch (where `build_error_correction_context` resolves an owned attempt), compute the cache key from `exercise_id`, `is_correct`, and the normalized submitted answer.
- [ ] 3.2 On a cache **hit**: run `classify_safety`/`safety_fallback_for` on the cached text, then persist the AI message + audit-log row as usual — with a marker in the audit payload (e.g. `"cache": "hit"`) — and return WITHOUT any LLM call.
- [ ] 3.3 On a cache **miss**: generate as today; if the reply is non-empty and not the provider-unavailable fallback string, `put()` it into the cache before returning; record `"cache": "miss"` in the audit payload.
- [ ] 3.4 Wrap every cache read/write in try/except that logs and falls through to live generation — a cache outage must never break a reply (mirror the Redis LLM-cache degradation pattern in `llm_service`).
- [ ] 3.5 Apply the same hit/miss logic to BOTH the blocking (`send_message`) and streaming (`build_stream_messages` / `persist_stream_reply`) error-correction paths. For streaming, a cache hit can be yielded as a single chunk (same pattern as the existing non-streamed fallback).

## 4. Invalidation on exercise change

- [ ] 4.1 Call `delete_for_exercise` when an exercise is AI-revised (admin `revise_exercise` flow in `api/v1/admin.py` / `services/content_generation.py`).
- [ ] 4.2 Call `delete_for_exercise` wherever `fill_lesson_gaps` (`services/content_generation.py`) or a full lesson regenerate (`services/generation_workflow.py`) recreates/replaces exercises.
- [ ] 4.3 Audit every code path that mutates an `Exercise`'s `question`/`options`/`answer`/`solution` (grep for assignments + `Exercise(` construction in the files from the design's Impact list) and ensure each busts the cache. Missing a path is the primary staleness risk.

## 5. TTL / cleanup (backstop)

- [ ] 5.1 Set `expires_at` on write (e.g. now + 60–90 days) — pass the timestamp in from the caller since `datetime.now()`-style calls are fine in app code (unlike workflow scripts).
- [ ] 5.2 Have `get()` treat an expired row as a miss (and optionally delete it lazily).
- [ ] 5.3 (Deferred/optional) Note in code where a periodic sweep would live (DBOS scheduled job or startup sweep); do not build the sweep unless table size warrants it — the design defers this.

## 6. Tests

- [ ] 6.1 Unit-test `_normalize_answer` (whitespace/case collapse; distinct answers stay distinct; None/empty handling).
- [ ] 6.2 Repository test: `put` then `get` returns the explanation; a different `normalized_answer` or `is_correct` returns None; `delete_for_exercise` clears entries.
- [ ] 6.3 Service test: second identical error-correction turn is served from cache with NO LLM call (assert via a patched/mock LLM that it was not invoked on the second turn), and is still persisted + audit-logged with `cache: hit`.
- [ ] 6.4 Service test: provider-unavailable/empty reply is NOT cached (next turn retries generation).
- [ ] 6.5 Service test: editing/regenerating the exercise invalidates its cache (subsequent turn regenerates).
- [ ] 6.6 Service test: cache backend error falls back to live generation (no exception surfaces).
- [ ] 6.7 Confirm the existing `test_lucy_error_correction.py` scenarios (ownership, correct-attempt framing, explicit-only grounding) still pass unchanged.

## 7. Verify

- [ ] 7.1 Rebuild backend; run the affected tests (`uv run pytest -q` on the git-checkout machine — pytest isn't in the runtime image).
- [ ] 7.2 Manually drive the flow in the app: submit a wrong answer, ask "why did I get this wrong?", then repeat as a second learner with the same wrong answer — confirm the second reply is served from cache (check the audit `cache: hit` marker / backend logs show no LLM call).
