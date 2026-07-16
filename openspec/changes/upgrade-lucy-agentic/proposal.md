## Why

Lucy works, but a code audit against the intended 8-step roadmap found roughly half of it
unbuilt — and the missing half is the half that makes Lucy an *agent* rather than a prompt
wrapper. Four findings drive this change:

1. **There is no substrate for interactive features.** Lucy's transport is a bespoke SSE stream
   carrying a single untyped field (`data: {"t": "token"}`). No event taxonomy, no message
   lifecycle, no tool-call or state channel. Every roadmap item past "stream text" — generative
   UI, tool calls, clickable citations, interrupts — has nothing to attach to.
2. **Lucy can't act, only answer.** One LLM call per turn, no tools, no cycles. "Connect this
   mistake to your past errors" and "offer a practice exercise" are impossible today: the
   error-correction lookup is `filter(ExerciseAttempt.id == id)` — a *single* attempt. The
   learner's error history is never queried. The 7-step correction protocol is 3/7.
3. **The safety layer is 1 of 4.** Only audit logging exists. Off-topic refusal and per-learner
   daily limits have zero code, and the content guardrail is a keyword-marker heuristic over the
   reply text that any paraphrase defeats. (The fourth gap — prompt injection via untrusted text
   folded into the system prompt — was closed ahead of this change as a live security fix; this
   change ratifies it in spec.)
4. **Lucy is invisible to other systems and unmeasured.** No MCP exposure, so no agentic system
   can call her. No LLM-eval harness, so every test stubs the LLM and asserts plumbing — nothing
   measures answer quality, faithfulness to grounding, or style adherence.

Two latent problems make this urgent rather than merely desirable. Lucy re-sends the **entire
transcript every turn with no truncation**, against providers this codebase already documents as
TPM/quota-fragile — a long conversation is a guaranteed 429. And `stream.ts` discards the HTTP
status, so that 429 reaches the learner as *"Sorry — I couldn't respond right now"*, indistinguishable
from a crash.

## What Changes

- Introduce a **LangGraph** orchestration layer for Lucy's turn, replacing the straight-line
  function. This is the enabler for tool calls, cycles, and the 7-step protocol — not a rewrite
  for its own sake.
- **BREAKING (internal):** Lucy's LLM access moves behind a LangChain `Runnable` that wraps
  `llm_service`, so per-call provider failover (Groq → Gemini → HF), the Redis response cache, the
  Groq `User-Agent` requirement, and quota handling are all preserved. LangChain's native chat
  models (`ChatGroq` et al.) are explicitly **not** used — binding one provider at build time is
  exactly the regression that made the previous LangChain tutor a liability.
- **BREAKING (API):** replace the ad-hoc `{"t": token}` SSE stream with an **AG-UI** structured
  event stream (typed events for message lifecycle, tool calls, state, and errors). The old shape
  is retired; the frontend stops hand-parsing SSE.
- Expose Lucy as an **MCP server/skill** so external agentic systems can call her.
- Add a **DeepEval** harness measuring faithfulness-to-grounding, answer relevancy, and style
  adherence — the first tests that assert Lucy's *quality* rather than her plumbing.
- Implement the full **7-step error-correction protocol**, including a learner error-history query
  ("connect to past errors") and a practice-exercise offer — both currently absent.
- Make tone **learning-phase aware**: `user.learning_track` and progress signals reach style
  selection. Give `style_hint` a real API path (today it is second-highest precedence in
  `select_style` and no code can set it — a dead column).
- Complete the **safety layer**: off-topic refusal, per-learner daily usage limits with a real 429
  path, and spec coverage for the prompt-injection fencing already shipped.
- Emit **clickable curriculum citations**: `grounding_source` currently round-trips to typed client
  state and is then dropped on the floor. Turn it into navigable references.
- **Truncate/summarise history** so a long session stops re-sending an unbounded transcript.
- Mount a **global floating Lucy button** (today it exists on `/roadmap` only), clearing the mobile
  bottom nav.
- **Remove the dead LangChain lesson-tutor** (`services/tutor_chain.py`, `core/lc_setup.py`,
  `components/lesson-tutor.tsx` — none imported anywhere) and retire its spec, which still
  documents it as live. Bringing LangGraph in beside the unburied corpse of the last LangChain
  attempt would guarantee confusion.

## Capabilities

### New Capabilities
- `lucy-agent-runtime`: LangGraph orchestration of a Lucy turn (nodes, conditional edges, tool
  calling) over a `Runnable` wrapper around `llm_service` that preserves per-call provider
  failover, caching, and quota behavior.
- `lucy-event-stream`: AG-UI structured event stream — typed message lifecycle, tool-call, state,
  and error events — replacing the untyped `{"t": token}` SSE shape.
- `lucy-mcp-server`: Lucy exposed as an MCP agent/skill callable by external agentic systems,
  reusing the same ownership, safety, and audit guarantees as the REST path.
- `lucy-evaluation`: DeepEval-based quality harness (faithfulness to grounding, answer relevancy,
  style adherence) run against a fixed scenario set.
- `lucy-usage-limits`: per-learner daily usage limits with a real 429 path, surfaced to the client
  as a distinct, actionable state rather than a generic failure.

### Modified Capabilities
- `chat`: streaming contract moves from ad-hoc SSE to AG-UI events; conversation history is
  truncated/summarised instead of re-sent whole; citations are returned as navigable references.
- `lucy-personality`: style selection additionally consumes learning phase/track and progress
  signals; `style_hint` gains a real API path instead of being an unreachable column.
- `lucy-error-correction`: expands from single-attempt grounding to the full 7-step protocol,
  adding a learner error-history query and a practice-exercise offer.
- `lucy-safety-logging`: adds off-topic refusal and ratifies the untrusted-data fencing
  (prompt-injection defense) now guarding curriculum text and learner-submitted answers.
- `llm-providers`: documents the LangChain `Runnable` adapter as the sanctioned way to reach
  `LLMService` from graph code, and that native LangChain provider classes are disallowed.

### Removed Capabilities
- `tutor`: the LangChain lesson-tutor drawer. Its code is already unreferenced dead weight while
  its spec still describes it as live; Lucy owns lesson-anchored tutoring.

## Impact

- **Backend:** new `services/lucy_graph.py` (LangGraph), `services/llm_runnable.py` (Runnable
  adapter), `services/lucy_tools.py`, `services/lucy_mcp.py`; `lucy_service.py` refactored to a
  graph invoker; `api/v1/chat.py` streaming endpoint re-emits AG-UI events; new usage-limit
  middleware/repository; `prompts/chat_templates.py` gains off-topic + 7-step instructions.
  Deletes `services/tutor_chain.py`, `core/lc_setup.py`, and the tutor endpoints.
- **Frontend:** `services/stream.ts` replaced by an AG-UI client; `chat/page.tsx` renders typed
  events, clickable citations, and a distinct rate-limit state; global floating Lucy launcher in
  the dashboard layout; delete `components/lesson-tutor.tsx`.
- **Database:** new per-learner usage-counter storage; error-history queries over existing
  `ExerciseAttempt` (no new table expected — reads only).
- **Dependencies:** add `langgraph` and an AG-UI client; add `deepeval` (dev). LangChain is already
  a dependency (6 packages) — this change makes it load-bearing rather than vestigial.
- **Cost/latency:** tool loops multiply LLM calls per turn against free-tier quotas that already
  fail. Budget guards are a first-class concern of the design, not an afterthought.
- **Docs:** `CLAUDE.md` and `PROJECT_STATUS.md` both currently misdescribe the tutor's status
  (one says removed, the other says active; it is in fact dead code) — both must be corrected.
