## Context

Lucy's turn today is a straight line in `lucy_service.py`: persist user turn → load history →
`select_style` (pure fn) → `_resolve_grounding` → build system prompt → **one** `llm_service` call
→ `classify_safety` (pure fn) → persist. No cycles, no tools, no branching. The transport is a
bespoke SSE emitting `data: {"t": token}` per chunk plus one trailing metadata event.

Three constraints dominate every decision below, and all three are load-bearing:

1. **Per-call provider failover is a hard requirement.** `llm_service._chat()` fails over
   Groq → Gemini → HF *on every call*. The previous LangChain attempt (`core/lc_setup.py`) instead
   picked one provider at build time (`if GROQ_API_KEY: return ChatGroq(...)`). That non-failover
   path is why the LangChain tutor was abandoned. It is now dead code that nothing imports — and
   its spec still claims it is live. Any new LangChain/LangGraph code that reaches for `ChatGroq`
   reintroduces the exact regression that killed its predecessor.
2. **Free-tier quota is the documented #1 failure mode**, not a hypothetical. Groq 429 TPM,
   Gemini `limit:0`, HF 402. An agent loop multiplies LLM calls per turn. A design that ignores
   this ships a Lucy that dies under her own tool calls.
3. **DBOS already exists** as the durable workflow engine (Postgres-backed, used by generation).
   A second orchestration engine must justify itself against it.

Existing assets this change must not break: the Redis LLM response cache (keys on
`sha256(messages)`), the append-only `chat_audit_log`, GDPR export/delete, ownership scoping on
`ExerciseAttempt`, and the untrusted-data fencing recently added to `chat_templates.py`.

## Goals / Non-Goals

**Goals:**
- Give Lucy an orchestration substrate that supports tools, cycles, and multi-step protocols.
- Preserve per-call failover, the response cache, and quota behavior *exactly* — verified by test,
  not by assertion.
- Replace the untyped token stream with a typed event contract that future interactive features
  (generative UI, tool calls, interrupts) can attach to.
- Close every audited gap: MCP exposure, quality eval, learning-phase tone, clickable citations,
  the full 7-step protocol, off-topic refusal, daily limits, bounded history, global launcher.
- Bound the per-turn LLM call count so the agent cannot exhaust a free-tier quota by design.

**Non-Goals:**
- Replacing DBOS. Lucy's turn is request-scoped; DBOS remains the durable-workflow engine for
  generation. LangGraph checkpointing is **not** adopted as a second durable store (see Decision 3).
- Replacing the keyword safety heuristic with an ML classifier. It stays a lightweight second
  layer; off-topic refusal is prompt-led plus a cheap check (see Decision 7).
- Multi-agent handoff, or Lucy writing to the curriculum. Read-only tools only, this change.
- Changing the LLM provider priority or adding providers.

## Decisions

### 1. LangGraph for orchestration — but only because of tools + the 7-step protocol
**Decision:** Adopt LangGraph as the turn orchestrator.
**Rationale:** Two roadmap items genuinely need cycles and branching: the 7-step correction
protocol (query error history → decide → offer exercise) and tool calling (call → observe →
decide). Today's linear function cannot express either without hand-rolling a state machine.
**Alternatives considered:**
- *Keep the linear function; add a ~40-line tool loop.* Cheapest, and honestly sufficient for 1–2
  tools. Rejected because the 7-step protocol plus four tools is 3+ branch points, and hand-rolled
  state machines rot.
- *DBOS.* It is durable-workflow-shaped (crash recovery across steps), not agent-loop-shaped
  (conditional cycles within one request). Wrong tool; also would make every Lucy turn a durable
  workflow, which it is not.
**Honest note:** LangGraph buys *nothing* for roadmap steps 1–4 and 6–8. Its value is entirely in
step 5 (the 7-step protocol) and the tool calls in Decision 10b. This decision therefore hangs
entirely on those two surviving — if step 5 is descoped and the tool set collapses toward one
read-only tool, this decision should be **reversed rather than defended**, and the 40-line loop
above is the fallback. As specified today the roadmap requires four tools and three of them need a
cycle, so it stands.

### 2. `llm_service` behind a LangChain `Runnable` — native provider classes are BANNED
**Decision:** Implement `services/llm_runnable.py` exposing a `Runnable` (and a
`BaseChatModel`-compatible shim where LangGraph requires one) that delegates to
`llm_service._chat()` / `stream_chat()`. Graph nodes bind to it. `ChatGroq`,
`ChatGoogleGenerativeAI`, and `HuggingFaceEndpoint` must never be imported outside
`llm_service.py`.
**Rationale:** This is the single decision that separates this change from the abandoned
`tutor_chain`. Wrapping keeps failover, the Redis cache, the Groq `User-Agent` header, TPD
handling, and the no-key placeholder path — all of which live inside `llm_service` and none of
which LangChain knows about.
**Alternatives considered:**
- *Native LangChain models.* Idiomatic, less glue. Rejected: binds one provider at build time and
  silently loses failover — the documented cause of the previous removal.
- *`with_fallbacks()` over native models.* Closer, but re-implements a failover chain LangChain
  would own, duplicating `llm_service`'s logic and drifting from it. Two sources of truth.
**Enforcement:** an import-guard test (AST-based, like `taxonomy_service`'s isolation test) fails
CI if any module outside `llm_service.py` imports a LangChain provider class.

### 3. No LangGraph checkpointer — the graph stays request-scoped and stateless
**Decision:** Run the graph per request with in-memory state. Conversation state stays in
Postgres (`chat_sessions`/`chat_messages`), read at turn start.
**Rationale:** Persistence already exists and is GDPR-wired (`export_lucy_data`/`delete_lucy_data`
enumerate exactly three tables). A LangGraph checkpointer would add a *fourth* store of learner
conversation content — silently outside the GDPR export/delete path, i.e. a compliance regression
disguised as a feature. It would also duplicate DBOS.
**Trade-off:** no resume-mid-turn. Acceptable: a turn is seconds long, and a failed turn is
retried by the learner.

### 4. AG-UI as the wire contract; the old `{"t": token}` shape is retired, not versioned
**Decision:** The streaming endpoint emits AG-UI events. No dual-emit compatibility window.
**Rationale:** Lucy's stream has exactly one consumer (`services/stream.ts` → `chat/page.tsx`),
shipped in the same repo and deployed atomically by the same `docker compose up`. A compatibility
layer would cost more than the cutover.
**Why AG-UI and not "just add a `type` field":** the roadmap wants tool calls and generative UI.
Those need an event taxonomy with lifecycle semantics that a homegrown `{type, ...}` would
reinvent badly. AG-UI also pairs natively with LangGraph, so graph events map to wire events
rather than being hand-translated.
**Sequencing (important):** AG-UI is a *transport* decision and is independent of LangGraph. It is
sequenced first (Phase 2) so citations and the rate-limit state — both blocked on having a typed
channel — can ship before any graph work lands.

### 5. Bounded history: token-budgeted window + summarisation of the overflow
**Decision:** Cap the replayed transcript by token budget (not message count). Older turns beyond
the window collapse into one running summary held on `ChatSession`.
**Rationale:** Today's unbounded replay is a latent 429 against providers documented as
TPM-fragile. Message-count caps are the obvious fix and are wrong — one long code-paste blows the
budget at n=2.
**Cache interaction:** summaries must be *stable* for a given prefix, or the summary text changes
every turn and every `sha256(messages)` cache lookup misses. Summarise only on window overflow and
persist the result; never regenerate per turn.

### 6. Per-turn LLM call budget is a hard cap enforced in the graph
**Decision:** A turn gets a fixed maximum LLM calls (config, default small). Exceeding it ends the
loop and returns the best answer so far, plus an audit-log entry.
**Rationale:** Constraint 2. Without a cap, one tool-happy turn burns a free-tier minute quota and
takes the whole platform's chat down, not just that learner's. This is a budget guard, not a
correctness guard.

### 7. Off-topic refusal: prompt-led, cheaply checked, never a second LLM call
**Decision:** Add a scope instruction to the system prompt; keep a lightweight post-hoc check
consistent with the existing guardrail's posture.
**Rationale:** A classifier call per turn doubles the quota cost of every message to defend
against a low-severity failure (answering an off-topic question). Wrong trade under Constraint 2.
**Trade-off:** a determined learner can still get an off-topic answer. Accepted — matches the
existing, deliberately lightweight guardrail (`lucy_service.py:157-161`).

### 8. Daily usage limits in Redis, fail-open
**Decision:** Per-learner daily counter in Redis (already a dependency), enforced at the chat
routes, returning a real 429 with a typed AG-UI error event. **If Redis is down, requests are
allowed**, not blocked.
**Rationale:** Redis here is a cache/backplane, not a system of record. Failing closed would turn
a Redis blip into a total Lucy outage to enforce a soft quota.
**Frontend:** `stream.ts` currently discards `res.status`, so a 429 is indistinguishable from a
crash. The AG-UI error event carries the state, and the client renders it distinctly.

### 9. Citations: return structured references; do not ask the LLM to cite
**Decision:** The grounding step already knows exactly which lesson/section it folded in. Emit
those as structured references (id + title + deep link) on an AG-UI event. The model is not asked
to produce citations.
**Rationale:** `grounding_source` is *already* a resolved label (`f"lesson:{lesson.title}"`) that
reaches typed client state and is then dropped. The data exists; only the plumbing and a link are
missing. Asking an LLM to cite invites hallucinated references — and the current prompt explicitly
says "Don't mention that this context was provided", so in-answer sourcing would contradict it.
**Also:** Lucy today only knows the lesson if the client passes `lesson_id`. Infer the learner's
current lesson from `LessonProgress` when unscoped.

### 10. MCP exposure reuses the service layer, never the graph directly
**Decision:** The MCP server calls the same `lucy_service` entry point as the REST route, so
ownership scoping, safety, usage limits, and audit logging apply identically.
**Rationale:** An MCP path that bypassed the guardrails would be an unaudited, unlimited,
unauthenticated Lucy — precisely the surface an external agentic system would hammer.

### 10a. MCP auth: a service token that acts *for* a named learner
**Decision:** MCP callers authenticate with a **service token**, not a per-learner JWT, and pass the
learner they are acting for as an explicit parameter. Lucy then resolves that learner and applies
per-learner grounding, ownership scoping, daily limits, and audit logging exactly as on REST.
**Rationale:** The requirement is that Lucy be *"callable by any agentic system"* — an external
system holds no learner's JWT, so a learner-scoped token would make the stated goal unreachable.
Naming the learner per call keeps every per-learner guarantee expressible, which Decision 10
depends on.
**Alternatives considered:**
- *Learner-scoped JWT.* Preserves the REST auth model exactly, but an external agentic system has
  no way to obtain one without impersonating a learner. Rejected as incompatible with the goal.
- *Anonymous/unauthenticated MCP.* Rejected outright — an unaudited, unlimited Lucy.
**Trade-off:** the service token is a high-value credential that can act for any learner. It MUST be
treated as a secret (`.env` only, never committed) and its use is audited per turn like any other
path. Scoping a token to a *subset* of learners is deliberately out of scope for this change.

### 10b. Lucy's tool set is fixed at four read-only tools
**Decision:** Lucy gets exactly these tools, all read-only and learner-scoped where applicable:
1. **curriculum lookup** — resolve/search lessons, backing the clickable references (roadmap step 4).
2. **error-history query** — the learner's past wrong attempts, backing "connect to past errors"
   (roadmap step 5, currently architecturally impossible).
3. **practice-exercise fetch** — select an existing exercise to offer (roadmap step 5's final step).
4. **progress lookup** — the learner's current module/phase, backing tone and current-lesson
   inference.
**Rationale:** This settles Decision 1's dependency. The roadmap requires all four independently, and
three of them (2, 3, 4) require *acting then deciding* within a turn — a cycle. Four tools with
branching is past the point where a hand-rolled loop stays honest, so **Decision 1 stands**; the
"if it collapses to one read-only tool, revisit" escape hatch does not fire.
**Non-goal:** no write tools. Lucy never authors an exercise, mutates progress, or edits curriculum
— she selects from what exists.

### 11. Delete the dead LangChain tutor before adding LangGraph
**Decision:** Remove `services/tutor_chain.py`, `core/lc_setup.py`, `components/lesson-tutor.tsx`,
the tutor endpoints, and retire `specs/tutor/`.
**Rationale:** All three files are unreferenced. `CLAUDE.md` says the tutor was removed;
`PROJECT_STATUS.md:173` says it is "Active"; reality is dead code. Landing LangGraph next to a
half-buried LangChain corpse — with `lc_setup._build_llm()` sitting there as a copy-paste-ready
example of the *exact* anti-pattern Decision 2 bans — guarantees someone reintroduces it.

## Risks / Trade-offs

- **Failover silently lost in graph code** → Decision 2's AST import-guard test, plus a test that
  forces the primary provider to fail and asserts the graph still answers via the next provider.
  This is the highest-severity risk in the change: the failure is invisible until an outage.
- **Quota exhaustion from tool loops** → Decision 6's hard per-turn cap; DeepEval scenarios include
  a tool-heavy turn asserting the cap holds.
- **Cache hit-rate collapse** → the summary (Decision 5) and any fencing/prompt text must be
  deterministic for a given input. Add a test asserting identical inputs produce byte-identical
  prompts (the injection fix already ships one).
- **AG-UI cutover breaks chat entirely** (single consumer, no compat layer) → Phase 2 ships
  transport + client together; a browser-driven check of a real streamed turn gates the phase.
- **Scope is large enough to stall** → phased tasks; every phase is independently shippable and
  ordered so the cheap, high-value, LangGraph-independent wins (citations, limits, history,
  launcher) land before the graph work.
- **LangGraph turns out not to earn its keep** → the honest note in Decision 1. Phases 1–2 deliver
  most of the roadmap's user-visible value with zero graph code; if Phase 3+ is cancelled, nothing
  built earlier is wasted.
- **MCP surface bypasses guardrails** → Decision 10 routes it through the service layer; tests
  assert limits/audit/ownership apply on the MCP path too.
- **Learner conversation content escaping GDPR** → Decision 3 (no checkpointer). Any new store of
  conversation content must be added to `export_lucy_data`/`delete_lucy_data`; the data-rights
  tests must be extended if that ever changes.

## Migration Plan

Phased; each phase is independently shippable and reversible.

1. **Phase 0 — clear the ground.** Delete the dead tutor code + spec; fix `CLAUDE.md` /
   `PROJECT_STATUS.md`. No behavior change.
2. **Phase 1 — LangGraph-independent wins.** History truncation, daily limits, off-topic refusal,
   learning-phase tone, `style_hint` API path, global floating launcher. Ships real value with no
   graph and no transport change.
3. **Phase 2 — AG-UI cutover.** Runnable adapter + import guard land here (needed by streaming);
   transport and client swap together; clickable citations and the distinct rate-limit state ride
   along. **Rollback:** revert the endpoint + client together — they deploy atomically.
4. **Phase 3 — LangGraph runtime.** Graph replaces the linear turn behind the now-stable event
   contract. Tool calling + per-turn budget cap.
5. **Phase 4 — 7-step protocol.** Error-history query + practice-exercise offer, on the graph.
6. **Phase 5 — MCP + DeepEval.** External exposure and the quality harness last, so they measure a
   settled Lucy.

Rollback for phases 1, 4, 5 is a plain revert. Phase 2 is the only atomic frontend+backend cutover.
No destructive DB migration is expected (usage counters live in Redis; error history is read-only).

## Resolved Questions

Kept for the record — these were open during drafting and are now decided.

- **MCP auth model** → Decision 10a: a service token acting for a named learner. A learner-scoped
  token was rejected as incompatible with "callable by any agentic system".
- **Which tools does Lucy get?** → Decision 10b: four read-only tools (curriculum lookup,
  error-history query, practice-exercise fetch, progress lookup). This is what keeps Decision 1
  (LangGraph) standing.
- **Does `style_hint` survive?** → Yes. `specs/lucy-personality` gives it a real API path and pins
  ONE precedence chain: stress → `style_hint` → topper opt-in → learning phase → `experience_level`
  → default. Deleting the column was the alternative; the proposal commits to giving it an API path.
- **DeepEval in CI or nightly?** → Nightly / on-demand, never the PR gate (`specs/lucy-evaluation`).
  Not really a judgement call: CI holds no provider credentials and metric eval burns real quota,
  so the PR gate must stay runnable without keys.

## Open Questions

- **Summary regeneration policy** (Decision 5): when the window overflows repeatedly, does the
  summary get re-summarised (drift risk) or appended to (growth risk)? Deferrable — the chat delta
  only requires the summary be stable *until the next overflow*, so Phase 1 can ship the simpler
  policy and revisit if drift shows up.
