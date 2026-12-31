# Langfuse — LLM tracing, cost and prompt versions

> **Section 08 of the [documentation book](../README.md).** How every LLM call is traced to
> [Langfuse](https://langfuse.com), what the admin AI-usage panel shows, and how to turn it on.
> How prompts themselves are stored and overridden from Langfuse: **[prompts.md](prompts.md)**.
>
> **Last reviewed:** 2026-12-20 · Code: [`integrations/observability/tracing.py`](../../backend/app/integrations/observability/tracing.py),
> [`usage.py`](../../backend/app/integrations/observability/usage.py),
> [`integrations/ai/llm_service.py`](../../backend/app/integrations/ai/llm_service.py)

---

## In one paragraph

Langfuse is **off unless both keys are set**. When it is on, each lesson generation, admin planning
call, Lucy turn and code explanation becomes a **trace**, and every LLM call inside it becomes a
**generation** with the model, tokens, latency, failover attempt and the prompt version it used.
The admin dashboard reads cost and usage back from Langfuse. When it is off, every tracing call is a
no-op: no SDK client is built, nothing is sent, nothing can fail.

---

## Turn it on

Add to `.env`, then `make build`:

```bash
LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_SECRET_KEY=sk-lf-...
# LANGFUSE_BASE_URL=https://cloud.langfuse.com            # default (EU cloud)
# LANGFUSE_BASE_URL=http://host.docker.internal:3100      # self-hosted Langfuse on your machine
```

| Setting | Default | Meaning |
| --- | --- | --- |
| `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY` | empty | Tracing is on only when **both** are set |
| `LANGFUSE_BASE_URL` | `https://cloud.langfuse.com` | Use `https://us.cloud.langfuse.com` for the US region, or your self-hosted URL |
| `LANGFUSE_SAMPLE_RATE` | `1.0` | Fraction of traces kept (0.0–1.0) |
| `LANGFUSE_CAPTURE_LEARNER_CONTENT` | `false` | Keep learner text in traces. **Always off in production**, whatever the value. |
| `LANGFUSE_PROMPTS_ENABLED`, `LANGFUSE_PROMPT_LABEL`, `LANGFUSE_PROMPT_CACHE_SECONDS` | `false`, `production`, `300` | Prompt management — see [prompts.md](prompts.md) |

All of them are forwarded to the backend container by `docker-compose.yml` and listed in
[`.env.example`](../../.env.example). Each trace is tagged with the environment (`ENV`) and the
release (`GIT_COMMIT`, or `APP_VERSION` when the commit is unknown).

---

## What gets traced

### Root traces

| Trace | Started by | Content |
| --- | --- | --- |
| `generate-lesson` | DBOS lesson-generation workflow | authoring |
| `fill-lesson-gaps` | DBOS workflow | authoring |
| `revise-lesson` | DBOS workflow (input includes the admin's instruction) | authoring |
| `plan-skill-build`, `generate-curriculum-roadmap`, `plan-curriculum`, `plan-lessons` | admin curriculum endpoints | authoring |
| `lucy-chat-turn` | Lucy chat, blocking and streaming | **learner** |
| `explain-code` | "Explain this code" on a lesson | **learner** |
| `explain-differently` | "Explain in simpler words" on a lesson | **learner** |

The three workflow traces use the generation **run id** as a fixed seed, so the admin dashboard can
link each generation run straight to its trace. Their output is a summary read back from the DB —
status, section scores, exercise and citation counts, review score — never the lesson text.

### Inside a trace

Every call through `llm_service._chat` produces:

- **one generation per provider attempt.** If Groq fails and Gemini answers, you see two
  generations: the failed one at WARNING level, the answering one with its model and token usage.
  Metadata: `feature`, `provider`, `attempt`, `failover`, and — when it can be identified — the
  `prompt_name` / `prompt_version` (see [prompts.md](prompts.md#how-a-trace-knows-which-prompt-it-used)).
- **a span, not a generation, on a Redis cache hit**, marked `cache_hit: true` (no tokens were spent).

Streaming calls (`stream_chat`) produce one generation for the whole stream, with the time to the
first token and the usage reported at the end. A client that stops reading is logged as a WARNING.

### Learner content is redacted

Traces are marked **authoring** (admin work) or **learner** (a learner's own words or code).

- Authoring traces keep inputs and outputs.
- Learner traces keep the **shape** of the data but replace every string with
  `[redacted: N chars]`. They still carry model, latency, tokens, `user_id` and `session_id`.
- LLM calls made outside any trace are redacted too.

Why: Langfuse is a store outside Lucy's data export/delete tooling, so learner text must not end up
there by default. `LANGFUSE_CAPTURE_LEARNER_CONTENT=true` lifts this for local debugging only; it is
ignored in production.

---

## Cost and usage in the admin dashboard

The **AI usage** panel on `/admin/dashboard` calls `GET /api/v1/admin/analytics/ai-usage?days=7`
(admin only, 1–90 days). All numbers come from the **Langfuse Metrics API** — nothing is stored or
computed locally.

| Tile / table | Source |
| --- | --- |
| AI cost, AI calls, tokens | Sum over all generations |
| Cost per lesson, time per lesson | `generate-lesson` traces |
| By feature | Root traces grouped by name: runs, average time, cost |
| Most expensive prompts | Generations grouped by Langfuse prompt name + version, top 8 by cost. **Empty unless `LANGFUSE_PROMPTS_ENABLED=true`**, because only prompts served from Langfuse are linked by name. |

Results are cached for 5 minutes. If Langfuse is off the panel says which keys to set; if Langfuse
doesn't answer it shows an error instead of failing the page. Each generation run row on the
dashboard links to its trace, and the panel has a link that opens Langfuse.

**Cost comes from Langfuse, not from us.** We send the model name and token counts; Langfuse
prices them with its model price table. A model it has no price for shows a cost of 0.

---

## Using it in code

Never import the Langfuse SDK directly — `tracing.py` is the only module that does.

```python
from app.integrations.observability import tracing

# A whole endpoint or workflow as one trace
@tracing.traced("plan-lessons", content=tracing.AUTHORING)
def plan_lessons(...): ...

# Or as a context manager, e.g. for a learner request
with tracing.trace("lucy-chat-turn", content=tracing.LEARNER,
                   user_id=user.id, session_id=session_id):
    ...
```

LLM calls inside the block are picked up automatically. Give each call a stable `feature=` name —
it becomes the generation's name in Langfuse:

```python
llm_service._chat(messages, feature="generate-code-explanation")
```

For streaming responses, wrap the token iterator in `tracing.iterate_within(handle, tokens)` so each
chunk stays inside the trace (Starlette runs every step of a streaming generator in a fresh context).

Tests: [`test_langfuse_tracing.py`](../../backend/app/tests/test_langfuse_tracing.py) (tracing,
redaction, failover, streams) and [`test_ai_usage.py`](../../backend/app/tests/test_ai_usage.py)
(the dashboard payload).

---

## Known gaps

Measured from the code on 2026-12-20. Fix them in the code, then delete the row.

| Gap | Effect |
| --- | --- |
| Most authoring calls pass no `feature`, so they default to `"chat"` | In a `generate-lesson` trace most generations are named `chat`. The prompt name in their metadata still tells them apart. |
| Basic-engine streaming Lucy calls `stream_chat` without a `feature` | Shows as `stream-chat`, not `generate-lucy-reply` |
| `explain-code` streams with the default temperature/max tokens | The `CODE_EXPLAINER` prompt's own settings, including any tuned in Langfuse, are not applied |
| Lucy's system prompt is assembled from plain strings, not a prompt spec | Lucy turns are never linked to a prompt version |
| Streamed generations record the service's default model name, not the answering provider's | Cost for streams may be priced against the wrong model |
| `opentelemetry` is imported by `tracing.py` but not declared in `pyproject.toml` | Works today only because `langfuse` pulls it in |
