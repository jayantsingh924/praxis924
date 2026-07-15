# Design — Error-correction answer cache

## Context

Lucy's error-correction path lives in `lucy_service.py`: when a message carries an `exercise_attempt_id`, `build_error_correction_context` loads the exercise (`question`, `options`, `answer`, `solution`) plus the learner's submitted answer, `build_error_correction_instruction` folds that into the system prompt, and the turn is sent to the LLM like any other. There is already a Redis response cache in `llm_service._chat`, but it keys on the *exact* message array (system prompt + full history + user text), so it effectively never hits for chat — history and phrasing differ per learner and per turn.

The insight this change exploits: the *content* of a correct explanation for "you answered X, the answer is Y" is a pure function of the **exercise** and the **submitted answer** — not of who asked, when, or the surrounding chat. That makes it a clean cache key.

## Goals / Non-Goals

**Goals:**
- Eliminate the repeat LLM call when the same exercise + same (normalized) wrong answer is asked about again.
- Keep the cache correct: never serve an explanation for an exercise whose question/answer/solution has since changed.
- Keep it bounded (TTL + invalidation) and fully best-effort (a cache outage never breaks a reply).
- Preserve Lucy's per-turn personality and safety behavior exactly.

**Non-Goals:**
- Semantic/embedding-based caching of free-text questions (that's the separate, later "semantic FAQ cache" idea — explicitly out of scope here).
- Caching ordinary (non-error-correction) chat turns.
- Any change to the chat API request/response shape or the frontend.

## Decisions

### 1. Store in PostgreSQL, not Redis
The explanation is deterministic and worth keeping indefinitely, and the volume is tiny (bounded by exercises × distinct answers; an MCQ has ~4 options). Postgres gives durability across restarts and an easy `DELETE WHERE exercise_id = ?` for invalidation. Redis was considered (already available, auto-TTL) but its value here — ephemerality — is the opposite of what we want, and the existing Redis LLM cache already covers the "identical bytes" case. **A new table via `Base.metadata.create_all`** (per the repo's schema rule: new *tables* need no Alembic migration; just define the model and import it in `main.py`).

### 2. Cache key = `(exercise_id, is_correct, normalized_submitted_answer)`
- `exercise_id` scopes to the exact question.
- `normalized_submitted_answer` = trimmed, lowercased, whitespace-collapsed submitted answer, so "Option A" / "option a " collapse to one entry. Distinct wrong answers stay distinct (they deserve distinct explanations).
- `is_correct` is part of the key because the existing spec says a *correct* referenced attempt is framed differently from a wrong one — the two must not share a cache entry.
- The stored value is the explanation text only. We do **not** key on `attempt_id` (that's per-learner and would defeat sharing).

### 3. Personality/safety stay per-turn; only the explanation body is cached
This is the correctness subtlety. Today the LLM produces one blob that mixes the *explanation* with the *style*. If we cached that blob, a `motivator`-style learner could get a `tech_grad`-style cached answer.

Decision for v1: **cache the raw error-correction explanation and treat it as the grounded answer, without re-applying persona styling on a hit.** The error-correction reply is fundamentally factual ("here's the mistake, here's the fix"), and the value of a correct, instant, free explanation outweighs style uniformity on this specific reply type. The **safety guardrail still runs** on the cached text before it is returned (it is a pure function over the text — cheap), so a cached reply can never bypass safety. Style variance on error-correction replies is accepted as a known, minor trade-off (see Risks). A future iteration could cache a style-neutral core and re-skin, but that is not worth the complexity now.

### 4. Hit/miss flow, best-effort
- On an error-correction turn: compute the key → `get()`.
- **Hit:** run the safety check on the cached text; return it; **no LLM call**. Still persist the AI message + audit-log row exactly as today (with a flag/marker that it was cache-served, for observability).
- **Miss:** generate live as today → on a successful, non-empty, non-fallback reply, `put()` it → return. Never cache an empty/error/placeholder reply.
- Any exception from the cache repository is caught and logged; the path continues as if the cache were absent (mirrors how the Redis LLM cache degrades).

### 5. Invalidation on exercise change
When an exercise is edited or regenerated (admin revise-exercise, fill-gaps, or a full lesson regenerate that recreates exercises), delete that exercise's cache rows. This is the primary staleness defense. A TTL (e.g. 60–90 days) is a secondary backstop for anything missed, and enables a simple periodic cleanup.

## Risks / Trade-offs

- **Stale explanation after content edit** → Mitigated by delete-on-edit/regenerate (primary) + TTL (backstop). The invalidation hook must cover every path that mutates an exercise; missing one is the main correctness risk, so the tasks enumerate them explicitly.
- **Style mismatch on a cache hit** (a stressed learner might get a non-`motivator` phrasing) → Accepted for v1; error-correction replies are factual and the safety layer still runs. Documented, not fixed.
- **Table growth** → Bounded by design (exercises × distinct normalized answers) and further capped by TTL/cleanup; realistic ceiling is tens of MB, far smaller than the already-stored chat history.
- **Caching a bad generation** → Only cache successful, non-empty replies that aren't the provider-unavailable fallback string; never cache on the miss-then-error path.

## Migration Plan

- New table auto-creates on startup via `create_all` (no Alembic migration; model imported in `main.py`). No backfill — the cache warms naturally as learners ask.
- **Rollback:** feature is additive and best-effort; disabling the lookup (or dropping the table) reverts to today's always-generate behavior with no data loss beyond the cache itself.

## Open Questions

- Exact TTL value (60 vs 90 days) and whether cleanup runs as a startup sweep, a DBOS scheduled job, or is deferred until table size actually warrants it. Leaning: ship with the TTL column + invalidation now, defer the automated sweep until needed (the table won't be large early on).
