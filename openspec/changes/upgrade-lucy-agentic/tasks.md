Phases follow design.md's Migration Plan and are ordered so every LangGraph-independent win ships
before any graph work. Each phase is independently shippable and revertible.

## 0. Clear the ground (no behavior change)

- [x] 0.1 Delete the dead LangChain tutor backend: `app/services/tutor_chain.py`,
      `app/core/lc_setup.py`, and the tutor endpoints in the learner content API (verify with a
      repo-wide grep that nothing imports them first)
      — NOTE: there were **no tutor endpoints**. The spec claimed "two backend endpoints"; in fact
      no tutor route existed at all. Only a dead `_tutor_system_prompt` / `_lesson_context` /
      `_TUTOR_MAX_CONTEXT_CHARS` leftover in `content.py`, defined and never called — removed.
      `_sse` was KEPT: explain-code streaming still uses it.
- [x] 0.2 Delete the dead frontend drawer `frontend/src/components/lesson-tutor.tsx` (unimported;
      note it defines its own floating button and is a trap for anyone grepping for a launcher)
- [x] 0.3 Drop the now-unused LangChain provider packages from `backend/pyproject.toml`
      (`langchain-groq`, `langchain-google-genai`, `langchain-huggingface`) — keep `langchain-core`
      only if the Runnable adapter in 2.1 needs it; rebuild the backend image to confirm
      — also dropped `langchain` and `langchain-community` (equally unused). `langchain-core` kept
      for 2.1. Backend image rebuilt: 0 import errors, `/docs` 200, chat routes alive.
- [x] 0.4 Fix the docs that disagree with reality: `CLAUDE.md` (says the tutor was removed) and
      `PROJECT_STATUS.md:147,173` (says it is "Active") — both must state Lucy owns lesson-anchored
      tutoring
      — `PROJECT_STATUS.md` done in phase 0 (all 3 lines). `CLAUDE.md` was deferred then (it held
      another author's uncommitted work, and editing it would have swept that into the commit) and is
      now done in the phase 6.6 documentation sweep. Its tutor claim was FALSE when written — the code
      was alive but unwired — and phase 0 made it true.
- [x] 0.5 Confirm the full backend suite is green after the deletions (`uv run pytest -q`)
      — 149 passed, 4 skipped. Nothing referenced the deleted modules.

## 1. LangGraph-independent wins (roadmap steps 3, 4, 6)

- [x] 1.1 Add a token-budgeted history window to `lucy_service`: cap the replayed transcript by
      token budget, not message count (a single long code paste blows a count-based cap at n=2)
- [x] 1.2 Add a stable running summary for overflowed turns, persisted on `ChatSession` —
      summarise ONLY on window overflow and reuse the stored text, so `sha256(messages)` cache
      lookups still hit; add a test asserting an unchanged prefix yields byte-identical messages
- [x] 1.3 Add a per-learner daily usage counter in Redis with a configurable limit, enforced at the
      chat routes before any LLM call; **fail open** if Redis is unreachable
- [x] 1.4 Return a real 429 on limit exhaustion, carrying a machine-readable code
- [x] 1.5 Add an off-topic scope instruction to Lucy's system prompt plus a lightweight post-hoc
      check consistent with the existing guardrail's posture (explicitly NOT a second LLM call)
- [x] 1.6 Make tone learning-phase aware: feed `user.learning_track` and a progress signal into
      `select_style` (today `learning_track` is never read by Lucy)
- [x] 1.7 Give `style_hint` a real API path (`ChatSessionCreate` + `chat_repository.create_session`,
      validated against the four styles) — today it is second-highest precedence in `select_style`
      and no code can set it. `select_style` MUST end with exactly ONE documented precedence chain:
      **stress → style_hint → topper opt-in → learning phase → experience_level → default**
- [x] 1.8 Mount a global floating Lucy launcher in the dashboard layout (today it exists only on
      `/roadmap`); offset it `bottom-24 md:bottom-6` to clear the `md:hidden fixed bottom-0 h-16`
      mobile nav — do NOT reuse `chat-dock.tsx`, which is direct-messaging only
- [x] 1.9 Backend tests: history stays within budget over a long session; limit refusal makes no LLM
      call; limit is per-learner; Redis down ⇒ request allowed; off-topic refusal; style precedence
      — 46 new tests; suite 195 passed, 4 skipped (was 149).
- [x] 1.10 Verify at 375px that the floating launcher clears the mobile nav and overlaps nothing
      — driven in a real headless Chromium at 375×812: the launcher renders on every dashboard
      page (dashboard/learn/roadmap/progress/messages), clears the h-16 mobile nav on all of them,
      causes no horizontal body overflow, and hides itself on /chat. /roadmap has exactly one
      (the old page-local copy is gone).
      FOUND, NOT MINE: `/roadmap` and `/progress` emit React #418 (hydration mismatch). Proven
      pre-existing by A/B — rebuilding with the launcher REMOVED still reproduces it, and
      `/progress` (untouched by this change) reproduces it too. Root cause matches the trap
      documented in CLAUDE.md: `progress/page.tsx` branches on `useAuthStore`'s `user`/`token`
      with NO `mounted` gate, so the server renders as guest while the client's first paint knows
      the real user. Tracked separately — out of scope for this phase.

## 2. AG-UI cutover (roadmap step 3) — atomic backend + frontend

- [x] 2.1 Create `app/services/llm_runnable.py`: a LangChain `Runnable` (plus a
      `BaseChatModel`-compatible shim if LangGraph requires one) delegating to
      `llm_service._chat()` / `stream_chat()`, preserving per-call failover, the Redis cache, the
      Groq `User-Agent` header, TPD handling, and the no-key placeholder path
- [x] 2.2 Add the AST-based import-guard test (modelled on `test_taxonomy.py`'s isolation check):
      fails if any module outside `llm_service.py` imports `ChatGroq` /
      `ChatGoogleGenerativeAI` / `HuggingFaceEndpoint`
- [x] 2.3 Add a failover test through the adapter: force the primary provider to fail and assert a
      reply still arrives via the next provider (this is the regression that killed `tutor_chain` —
      it must be caught by test, not by review)
      — DONE, and the guard was proven by deliberately breaking it: adding a module that
      imports ChatGroq turns 2.2 red, removing it turns it green again (task 6.2, done early).
- [x] 2.4 Add the AG-UI dependency and re-emit the streaming endpoint as typed AG-UI events:
      message lifecycle (start / content delta / end), structured references, typed errors,
      terminal completion. Retire the `{"t": token}` shape — no dual-emit window
      — `ag-ui-protocol` (python). NOTE a deliberate spec deviation: a DAILY-LIMIT refusal stays
      an HTTP 429 with a coded JSON body rather than a RUN_ERROR event, because it is refused
      BEFORE the run starts (no user turn committed, no stream to put an event on). RUN_ERROR
      carries mid-run provider failures. Both codes are distinct, which is what the requirement
      actually protects.
- [x] 2.5 Emit structured curriculum references from the grounding step (id + title + deep link).
      `grounding_source` is already a resolved label that reaches typed client state and is then
      dropped — do not ask the LLM to cite (the prompt says "Don't mention that this context was
      provided", and LLM-authored citations hallucinate)
- [x] 2.6 Infer the learner's current lesson from `LessonProgress` when a session carries no
      explicit scope (today Lucy is grounded only if the client passes `lesson_id`)
- [x] 2.7 Replace `frontend/src/services/stream.ts` with an AG-UI client — it currently discards
      `res.status`, which is why a 429 renders as "Sorry — I couldn't respond right now"
      — DEVIATION: `stream.ts` is NOT deleted. It has a second consumer, `components/markdown.tsx`
      (explain-code), which the backend still serves in the old `{"t": token}` shape via
      content.py's `_sse`. Lucy moves to the new `services/agui-stream.ts`; stream.ts stays for
      explain-code until that path is migrated too.
      Also: the client parses the AG-UI wire itself rather than depending on `@ag-ui/client` —
      the event NAMES are the contract worth adopting; a 0.0.x package is not.
- [x] 2.8 Render typed events in `chat/page.tsx`: streamed text, clickable curriculum references,
      and a distinct daily-limit state separate from provider failure
- [x] 2.9 Preserve partial-reply persistence and audit logging across disconnect / mid-stream error
      on the new transport (`persist_stream_reply` semantics must survive the cutover)
- [x] 2.10 Drive a real streamed turn in a browser: text streams, a reference is clickable, and an
      induced 429 renders as a limit state — `next build` passing proves nothing about this
      — ALL THREE VERIFIED in headless Chromium: reply streamed (881 chars); the citation chip
      rendered and clicking it navigated to /learn/lessons/<id>; an induced 429 rendered the
      daily-limit message, NOT the generic "couldn't respond" text. Zero page errors.
      This step caught a real bug unit tests could not: citations were stream-only, so the
      post-turn loadSession() replaced them with DB rows carrying none — they vanished
      milliseconds after appearing and never survived a refresh. Fixed by persisting them
      (migration c8e5f2b3a7d1), exactly as style_used already was.

## 3. LangGraph runtime (roadmap step 3's "future tool calls")

- [x] 3.1 Add the `langgraph` dependency
      — langgraph 1.2.9 (1.x stable, unlike ag-ui's 0.0.x). Pulls in no provider package.
      FORK FOUND, NOT ANTICIPATED BY THE DESIGN: llm_service has NO tool-calling plumbing, and
      its four providers do not share one (Groq/NVIDIA OpenAI-shaped, Gemini its own, HF varies).
      Native tools would let a turn start on a tool-capable provider and fail over to one that
      isn't — breaking the failover the adapter exists to protect. Resolved (user-approved) with
      a marker+JSON tool loop that works identically on all four, matching the house pattern
      (review_lesson / classify_technology / generate_syllabus all prompt strict JSON).
      One call, not two: Lucy answers OR asks for a tool — a separate 'decide' call would have
      doubled the quota cost of every message.
- [x] 3.2 Create `app/services/lucy_graph.py`: the turn as a graph over the 2.1 adapter, preserving
      the existing contract (persist user turn → style → grounding → reply → safety guardrail →
      persist assistant turn + audit entry)
- [x] 3.3 Refactor `lucy_service.send_message` / the streaming path to invoke the graph; keep
      `lucy_service` as the single entry point every caller uses
- [x] 3.4 Run the graph request-scoped with in-memory state — NO checkpointer. A checkpointer would
      add a fourth store of learner conversation content outside `export_lucy_data` /
      `delete_lucy_data`, i.e. a GDPR regression (design.md Decision 3)
- [x] 3.5 Implement `app/services/lucy_tools.py` with the four tools fixed in design.md Decision
      10b — curriculum lookup, error-history query, practice-exercise fetch, progress lookup — all
      read-only and learner-scoped; no tool may mutate curriculum or progress, and a practice
      exercise is SELECTED from existing curriculum, never authored
- [x] 3.6 Bind the tools to the graph and wire the progress lookup into current-module inference
- [x] 3.7 Enforce a hard per-turn LLM call budget (config, small default): on exhaustion stop
      looping, return the best reply so far, and record budget exhaustion in the audit log
- [x] 3.8 Backend tests: simple turn takes no tool; guardrail + audit still run on every graph turn;
      a learner-scoped tool cannot read another learner's data; the call budget holds
- [x] 3.9 Confirm GDPR export/delete still covers everything Lucy holds after the graph lands

## 4. Full 7-step error-correction protocol (roadmap step 5)

- [x] 4.1 (landed in phase 3 as the `recent_mistakes` tool) Add a learner error-history query (ownership-scoped, like the single-attempt lookup) —
      today the query is `filter(ExerciseAttempt.id == exercise_attempt_id)`, a SINGLE attempt, so
      "connect to past errors" is architecturally impossible
- [x] 4.2 (landed in phase 3 as the `find_practice_exercise` tool) Add a practice-exercise retrieval/offer step (no exercise retrieval exists in the Lucy
      path today)
- [x] 4.3 Extend `build_error_correction_instruction` to prompt all 7 steps — acknowledge, name the
      error, explain, correct, anchor, connect to past errors, offer a practice exercise (only
      name/explain/correct are prompted today)
- [x] 4.4 Wire the error-history and practice-exercise steps into the graph as branches
- [x] 4.5 Keep every new learner-data read inside the untrusted-data fence — the learner's own
      submitted answer already reaches the system prompt and is fenced; past answers are the same
      class of input
- [x] 4.6 Backend tests: all 7 steps prompted; error history is ownership-scoped; another learner's
      attempts never appear; a correct-answer turn is not framed as a correction

## 5. MCP exposure and evaluation (roadmap step 2's deferred items)

> **⏸ DEFERRED — not built, by decision (2026-07-17).** Phases 0-4 are shipped and live; this phase
> is held until there is a real need for it. Nothing below is started, and nothing else depends on it.
>
> **Why it was safe to stop here.** Phase 5 is the only part of the roadmap with no learner-facing
> surface: MCP serves *external agentic systems* (none exist yet), and DeepEval is a nightly/on-demand
> job, not a UI. Everything a learner actually experiences — bounded history, daily limits, off-topic
> refusal, learning-phase tone, citations, the AG-UI stream, the graph, the 7-step protocol — is done
> and in production.
>
> **What picking it up again requires.** The decisions are already made and recorded, so this is
> implementation, not design:
> * MCP auth is settled (design.md **Decision 10a**): a **service token** acting for a NAMED learner,
>   not a per-learner JWT — an external system holds no learner's JWT. The token can act for any
>   learner, so it is config-only and MCP turns must be marked in the audit log.
> * MCP must route through `lucy_service`, never the graph directly (**Decision 10**), so ownership,
>   safety, daily limits and audit apply identically. The spec is written:
>   `specs/lucy-mcp-server/spec.md`.
> * DeepEval is settled as **nightly/on-demand, never the PR gate** — CI holds no provider credentials
>   and metric eval burns real quota. Spec: `specs/lucy-evaluation/spec.md`.
> * One caveat worth re-checking first: Lucy's tools are **marker+JSON, not native tool-calls** (see
>   task 3.1's note). A DeepEval "tool-heavy scenario" must exercise that loop, not a native one.
>
> **Cost of the delay:** Lucy's answer *quality* stays unmeasured. Every current test asserts plumbing
> (persistence, ownership, event shape, budgets) with a stubbed LLM; nothing scores faithfulness to
> grounding, answer relevancy, or style adherence. That is a known, accepted gap — not an oversight.

- [ ] 5.1 Add an MCP service-token setting to `core/config.py` (per design.md Decision 10a: a
      service token acting for a NAMED learner, not a per-learner JWT — an external agentic system
      holds no learner's JWT). Secret lives in `.env` only, never committed
- [ ] 5.2 Add the MCP dependency and create `app/services/lucy_mcp.py` exposing Lucy as a
      discoverable skill whose declared inputs include the learner being acted for
- [ ] 5.3 Route MCP through the same `lucy_service` entry point as REST so ownership, safety, usage
      limits, and audit logging apply identically — the MCP path must not reach the graph directly
- [ ] 5.4 Record MCP-originated turns distinguishably in the audit log (the service token can act
      for any learner, so its use must be traceable)
- [ ] 5.5 Backend tests: invocation without a valid service token refused; invocation naming no
      learner refused; safety substitution applies; audit entry written and marked MCP-originated;
      daily limit enforced; a caller acting for learner A cannot reach learner B's data
- [ ] 5.6 Add `deepeval` as a dev dependency
- [ ] 5.7 Create a version-controlled scenario set with declared thresholds: ungrounded question,
      lesson-grounded question, error-correction turn, tool-heavy turn
- [ ] 5.8 Implement faithfulness-to-grounding, answer-relevancy, and style-adherence metrics
- [ ] 5.9 Assert the tool-heavy scenario respects the per-turn call budget
- [ ] 5.10 Keep evaluation OFF the PR gate — it needs real LLM calls and burns quota, and CI holds
      no provider credentials. Wire it as an on-demand/scheduled job and confirm the ordinary suite
      still passes with no provider credentials configured

## 6. Verification

- [x] 6.1 `cd backend && uv run pytest -q` — all new and existing tests green (baseline before this
      change: 149 passed, 4 skipped)
      — **256 passed, 4 skipped** (+107). NB the `pytest` entry point can be blocked by Windows
      Application Control on this machine; `uv run python -m pytest` works. Native runs need
      `PYTHONPATH=.`.
- [x] 6.2 Confirm the import guard actually fails when a native LangChain provider class is
      introduced (deliberately break it once, watch CI go red, revert)
      — DONE (during phase 2): a probe module importing ChatGroq turned it red, removing the probe
      turned it green. A guard nobody has watched fail is not a guard.
- [x] 6.3 `docker compose up -d --build backend frontend`, then drive Lucy in a browser: a grounded
      turn streams, references are clickable, an induced 429 shows a limit state, and the floating
      launcher works at 375px
      — ALL DONE in headless Chromium across phases 1-2: reply streamed (881 chars); the citation
      chip rendered and navigated to /learn/lessons/<id>; an induced 429 rendered the daily-limit
      message, NOT the generic crash text; the launcher renders on every dashboard page at 375x812,
      clears the h-16 mobile nav, and hides itself on /chat. Zero page errors.
      NOT re-driven after phases 3-4: neither changes any UI or the AG-UI contract. Phase 4's
      behaviour change was verified against a REAL provider (groq) instead — the reply structure
      visibly moves to acknowledge -> name (quoting the learner) -> explain -> correct.
- [x] 6.4 Verify GDPR export/delete still returns and removes everything Lucy holds
      — the graph adds NO new store (Decision 3: no checkpointer), so the three tables
      export_lucy_data/delete_lucy_data enumerate are still every store holding conversation
      content. `test_lucy_data_rights.py` green (4 tests) after the graph landed.
- [~] 6.5 Run the DeepEval suite once manually against real providers and record the baseline scores
      — N/A while phase 5 is deferred: there is no suite to run. Re-opens with phase 5.
- [x] 6.6 Update `CLAUDE.md`: Lucy's transport is AG-UI (not raw SSE), the Runnable adapter is the
      only sanctioned LLM path for graph code, and the tutor is gone
      — done, and wider: CLAUDE.md knew NOTHING of phases 1-4 (zero mentions of AG-UI, LangGraph,
      llm_runnable, limits, history truncation, off-topic, tools). Rewrote the Lucy section, added
      a LangGraph-runtime section, documented the provider-class ban + why native tool-calling was
      rejected, and corrected the 'two transports' gotcha (there are three now, and stream.ts is no
      longer Lucy's).
