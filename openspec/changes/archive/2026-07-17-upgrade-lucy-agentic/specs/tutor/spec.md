# Lesson Tutor — Delta

The entire `tutor` capability is retired. All five of its requirements are removed.

## REMOVED Requirements

### Requirement: Lesson-anchored tutor question
**Reason**: The LangChain lesson-tutor is dead code. `backend/app/services/tutor_chain.py`, `backend/app/core/lc_setup.py`, and `frontend/src/components/lesson-tutor.tsx` exist but are imported by nothing, while this spec still documents the capability as live (and `CLAUDE.md` says it was removed while `PROJECT_STATUS.md` says it is "Active"). Leaving `lc_setup._build_llm()` in the tree next to new LangGraph work also leaves a copy-paste-ready example of the exact build-time-provider-binding anti-pattern that killed it.

**Migration**: Lucy owns lesson-anchored tutoring. A learner opens a `ChatSession` scoped with `lesson_id` (via `/chat?lesson_id=...` from the lesson viewer's "Ask Lucy" link), and `lucy_service.build_grounding_context` folds that lesson's section content into her system prompt — the same "ground in this lesson" capability, over the failover-preserving `LLMService` path. See the `chat` capability's "Optional curriculum grounding scope on a session" requirement.

### Requirement: Answers grounded in the lesson's own sections, capped
**Reason**: Part of the dead LangChain lesson-tutor (`tutor_chain.py`), which nothing imports.

**Migration**: Lucy caps lesson grounding at `_LUCY_MAX_CONTEXT_CHARS` (~3000) in `lucy_service.build_grounding_context`, replacing `_TUTOR_MAX_CONTEXT_CHARS`. Covered by the `chat` capability's grounding-scope requirement.

### Requirement: Token-by-token SSE streaming
**Reason**: Part of the dead LangChain lesson-tutor; its `POST /content/items/{content_id}/tutor/stream` endpoint and the "Ask the Tutor" drawer are removed.

**Migration**: Streaming is provided by `POST /chat/sessions/{session_id}/message/stream`, which in this change emits AG-UI structured events rather than the tutor's `data: {"t": ...}` shape. See the `chat` capability's streaming requirement.

### Requirement: Non-streaming tutor variant
**Reason**: Part of the dead LangChain lesson-tutor; its `POST /content/items/{content_id}/tutor` endpoint is removed.

**Migration**: Use `POST /chat/sessions/{session_id}/message` on a lesson-scoped session for a blocking reply.

### Requirement: Provider selection and unavailability handling
**Reason**: This requirement specified `get_lc_llm()` selecting a single LangChain ChatModel at build time — precisely the non-failover path that made the tutor a liability and that the `llm-providers` capability now explicitly bans outside `llm_service.py`.

**Migration**: All LLM access, including Lucy's, routes through `LLMService._chat` / `stream_chat`, which fails over Groq → Gemini → HF per call; graph/LangChain code reaches it only via the `Runnable` adapter. See the `llm-providers` capability's "LangChain access to the LLM goes through a Runnable adapter over LLMService" and "Native LangChain provider classes are banned outside llm_service" requirements.
