# 0007. Redis-backed LLM response cache

**Status:** Accepted
**Date:** 2026-07-11

## Context
Redis has run in this stack since the beginning (`docker-compose.yml` service `redis`,
`REDIS_URL` in `config.py`) on the assumption it backed DBOS's durable workflows (see
[0004](0004-dbos-durable-generation-workflow.md)). That assumption was checked and found wrong:
`backend/app/core/dbos_instance.py` configures DBOS with only `system_database_url` (Postgres) —
no Redis reference anywhere in its config. A live check on the production box confirmed it:
`redis-cli DBSIZE` returned `0`, `INFO clients` showed no persistent app connections. Redis was
running on a memory-constrained (1.9 GB) EC2 instance and doing nothing.

Separately, the prior day's incident ([Play 7 in the SRE playbook](../ops/sre-troubleshooting-playbook.md#play-7-llm-generation-is-slow-provider-quota-cascade))
highlighted that provider quota is the scarce resource here (Groq's free-tier daily token cap,
Gemini's near-zero free quota) — any way to avoid paying for an identical completion twice has
real value, especially for admin-triggered retries (`fill-gaps`, manual "regenerate") that resend
an unchanged prompt.

## Decision
Give Redis an actual job: cache `LLMService._chat()` completions, keyed on a SHA-256 hash of
`(messages, temperature, max_tokens)`, with a 1-hour TTL. A cache hit returns immediately without
calling any provider — the full priority chain (Groq → NVIDIA → Gemini → HF) and its cooldown
logic ([0003](0003-llm-provider-priority-and-failover.md)) is skipped entirely.

The cache is a **pure optimization, never a hard dependency**: `LLMService.__init__` pings Redis
once at construction and disables caching (logs a warning, sets `self._redis = None`) if it's
unreachable; every `_get_cached`/`_set_cached` call is wrapped so a Redis hiccup mid-request
degrades to "call the provider," never to a broken response.

## Alternatives considered
- **Remove the unused Redis service entirely** — the simpler fix, and legitimate if nothing needed
  it. Rejected in favor of using it, since a real caching use case existed (see Context) and the
  service was already provisioned and paid for.
- **Cache in Postgres instead of Redis** — would work, but adds write load and table bloat to the
  system-of-record database for what is explicitly disposable, short-TTL data. Redis's `EX` TTL is
  the right primitive for "forget this automatically."
- **Cache at the DBOS workflow-step level instead of inside `LLMService`** — DBOS already
  checkpoints completed steps within a single workflow run (which is why the [previous day's stuck
  workflow](../ops/sre-troubleshooting-playbook.md#play-8-dbos-lesson-generation-workflow-stuck-in-generatingpending)
  resumed without redoing finished steps). That
  doesn't cover the case this ADR targets: a *fresh* workflow invocation (a new admin-triggered
  regenerate/fill-gaps) with the same input as a previous, separate run. Caching inside
  `LLMService` catches both.

## Consequences
- Identical repeated prompts (same messages/temperature/max_tokens) within an hour cost zero
  provider tokens — directly mitigates the class of problem from the 2026-07-10 quota-exhaustion
  incident for the specific case of retried/repeated generation calls.
- Cache correctness depends entirely on prompt content actually being identical when the same
  result is desired. Anything that intentionally wants *different* output on retry (e.g., "regenerate
  for variety" flows, if ever added) must vary the prompt or bypass the cache — there is currently
  no cache-bypass flag, since no caller needs one yet.
- `redis` is now a direct, explicit dependency (`pyproject.toml`) rather than an incidental
  transitive one — previously nothing in the app imported it, despite `REDIS_URL` being configured.
- Every place that documented Redis as "DBOS's backing store" was wrong and has been corrected
  (`CLAUDE.md`, `docs/architecture/database-design.md`, and a correction note on
  [0004](0004-dbos-durable-generation-workflow.md) itself).
