# 0004. DBOS for durable per-lesson generation workflows

**Status:** Accepted
**Date:** 2026-06
**Correction (2026-07-11):** this ADR originally stated DBOS is "backed by Postgres + Redis."
That was wrong — verified against `backend/app/core/dbos_instance.py`, DBOS's system database is
Postgres only (`DBOS_SYSTEM_DATABASE_URL`); it has no Redis dependency. Redis sat completely unused
in this stack (0 keys) until [0007](0007-redis-llm-response-cache.md) gave it an actual job. Left
the body below as originally written rather than silently editing it — treat every "+ Redis"
mention past this point as incorrect.

## Context
Generating a single lesson is a multi-step, multi-minute pipeline: build grounded source →
generate 4 sections (each with a review-and-improve loop, up to 2 rounds) → generate exercises →
persist + citations. Any step can fail transiently (LLM provider down/quota'd, network blip), and
admins may trigger bulk generation across an entire framework's lessons. A crash or restart
mid-pipeline shouldn't corrupt a lesson's state or force starting over from step one silently.

## Decision
Run lesson generation as a **DBOS durable workflow** (`generation_workflow.py`), backed by
Postgres + Redis. Each attempt is tracked in a `generation_runs` row (status
`queued→generating→generated|failed`, attempt count, timestamps). On an LLM outage, the workflow
raises `LLMUnavailableError`, which leaves the lesson in a re-runnable state rather than marking it
permanently `failed`.

## Alternatives considered
- **Plain FastAPI background task** — simplest, but no durability: a backend restart or crash
  mid-generation loses all progress and leaves the lesson stuck in `generating` with no recovery
  path.
- **Celery/RQ-style task queue** — adds another broker/worker topology to operate; DBOS gives
  workflow durability semantics (resumable steps, exactly-once-ish execution) with less new
  infrastructure since it layers onto Postgres + Redis already in the stack.

## Consequences
- Generation attempts are inspectable and re-runnable via `generation_runs`, which also powers the
  admin UI's per-lesson generation history.
- Redis in this stack is currently *only* used for DBOS workflow state, not as a general
  application cache — don't assume Redis is available for arbitrary caching without checking this
  usage first.
- Bulk "generate-all" across a framework is just multiple per-lesson durable workflows, not a
  separate bulk-specific code path, which keeps failure isolation per-lesson.
