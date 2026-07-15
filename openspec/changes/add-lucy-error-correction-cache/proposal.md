# Add a database-backed error-correction answer cache for Lucy

## Why

Lucy calls an LLM on **every** "why did I get this wrong?" turn, but the explanation for a given exercise + a given wrong answer is deterministic — Learner A and Learner B who both pick option `c` on the same MCQ get the same explanation. Wrong answers cluster hard (most learners miss the same one or two distractors), so we re-pay for the same generation repeatedly. Provider free tiers (Groq/Gemini) run out under this load. Caching the explanation per `(exercise, submitted answer)` turns a high-volume repeated LLM call into a cheap database lookup.

## What Changes

- Add a persistent cache of error-correction explanations keyed by `(exercise_id, is_correct, normalized_submitted_answer)`.
- On an error-correction turn, look the key up first: a **hit** returns the stored explanation with **zero LLM call**; a **miss** generates once, stores the result, and returns it.
- Normalize the submitted answer before keying (trim/lowercase/collapse whitespace) so trivially different spellings of the same wrong answer share one cache entry.
- Invalidate (delete) an exercise's cache entries when that exercise is edited or regenerated, so a stale explanation is never served after the underlying question/answer/solution changes.
- Add an optional TTL + a cleanup path so the table stays bounded over time.
- Only cache the LLM-generated explanation content; **style/personality is not baked into the cache** — the personality layer and safety guardrail continue to run per turn (see Design for how this is kept correct).
- Caching is **best-effort**: any cache read/write failure degrades to the current behavior (generate live), never an error.

## Capabilities

### New Capabilities

_None._ (This is an optimization of existing behavior, not a new user-facing capability.)

### Modified Capabilities

- `lucy-error-correction`: add a requirement that identical error-correction explanations are reused from a persistent cache without a repeat LLM call, that cache entries are invalidated when the underlying exercise changes, and that a cache failure falls back to live generation.

## Impact

- **Backend code:** `services/lucy_service.py` (error-correction path — check cache before calling the LLM, populate on miss), a new cache repository, and the exercise edit/regenerate paths (`content_generation` / admin content routes) to bust entries on change.
- **New table:** an error-correction cache table (new-table-via-`create_all`, per the repo's schema rule — no Alembic migration needed for a brand-new table; must be imported in `main.py`).
- **No API contract change:** the chat endpoints' request/response shapes are unchanged; this is transparent to the frontend.
- **No new dependency:** reuses PostgreSQL. (Redis is a possible alternative store, weighed in Design.)
- **Risk:** serving a stale/incorrect explanation — mitigated by invalidation-on-edit and normalization scoping; called out in Design.
