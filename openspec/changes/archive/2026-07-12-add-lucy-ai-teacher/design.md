## Context

Today's AI Teacher chat (`ChatSession`/`ChatMessage`, `backend/app/api/v1/chat.py`) is deliberately simple: one persona string per session (`role`), no curriculum linkage, and all DB access + LLM orchestration inline in the route handlers (no `chat_service.py`/`chat_repository.py` — an outlier vs. the rest of the codebase's thin-router → service → repository convention). It calls `llm_service.build_chat_messages` / `stream_chat` / `chat_response`, which fail over across providers (NVIDIA → Groq → Gemini → HF).

A structurally separate path, the lesson-tutor (`services/tutor_chain.py`, `core/lc_setup.py`), already does curriculum grounding — but via a LangChain LCEL chain with its own provider singleton (Groq → Gemini → HF, no NVIDIA, **no runtime failover**) and lives on `/content/items/{id}/tutor[/stream]`, embedded per-lesson via the `lesson-tutor.tsx` drawer. Lucy must not be built on this path: reusing it would inherit no-failover behavior and couple Lucy to a single lesson rather than a full learner-driven conversation.

"Lucy" reuses the AI Teacher chat's tables, routes, and SSE wire format (`{"t": "..."}` / `[DONE]`, via `frontend/src/services/stream.ts`, unchanged) and layers four new concerns on top: style selection, curriculum grounding, error-correction, and safety/audit/GDPR. Because this fans out to 8 sequential build steps per the proposal, the design below is organized around the seam each step introduces, so `tasks.md` can implement them in order without rework.

## Goals / Non-Goals

**Goals:**
- Preserve the existing `/chat/sessions/*` contract (schemas stay backward compatible — new fields additive) while moving message-handling logic out of the route into `lucy_service.py` + `chat_repository.py`.
- Auto-select one of 4 response styles per AI turn from signals already available or cheaply derivable (declared learner background, lightweight stress/frustration detection on the incoming message) — no manual style toggle in the UI.
- Ground replies in curriculum (technology/lesson section content) and in a specific wrong `ExerciseAttempt` when relevant, reusing existing read models (`content.py`, `progress.py`) without altering them.
- Add safety (guardrail check before persisting/returning a reply), audit logging (flat type+payload, notification-style), and GDPR export/delete for a learner's own Lucy data.
- Ship all of this behind the existing NVIDIA→Groq→Gemini→HF-failover `llm_service`, not the tutor's non-failover LangChain singleton.

**Non-Goals:**
- Not replacing or modifying the embedded lesson-tutor drawer (`lesson-tutor.tsx`, `tutor_chain.py`) — it remains a separate surface.
- Not building real-time voice/video, not building admin-side Lucy configuration UI (persona/style tuning is code-defined for v1, not admin-editable).
- Not implementing org-wide GDPR tooling (e.g. admin bulk export) — only the learner's self-service export/delete of their own Lucy data.
- Not building a general-purpose content-moderation service reusable elsewhere — the safety pass here is scoped to Lucy's conversations.

## Decisions

**1. Extend `chat.py`'s tables in place rather than create parallel `lucy_*` tables.**
`ChatSession`/`ChatMessage` already model exactly what Lucy needs (a user-owned, ordered conversation). Alternative considered: new `LucySession`/`LucyMessage` tables to avoid touching a shipped spec. Rejected — it would duplicate 90% of the schema and fragment a learner's chat history across two systems for no behavioral gain. Instead: add nullable columns (`ChatSession.style_hint` learner-background enum, `ChatSession.technology_id`/`framework_id` FK for curriculum scope; `ChatMessage.style_used`, `ChatMessage.grounding_source`, `ChatMessage.exercise_attempt_id` FK) via one Alembic migration (`alembic revision --autogenerate`). Additive/nullable columns keep existing rows and the existing `chat` spec's requirements valid.

**2. Move logic out of the route into `lucy_service.py` + `chat_repository.py`, following the `content_repository.py` pattern.**
`chat.py` today violates the repo's own layering convention. Rather than let Lucy's added complexity (style selection + grounding + error-correction + safety + audit) pile onto the route further, extract a `ChatRepository` (CRUD on sessions/messages, mirroring `ContentRepository`'s `db`-param-per-method style) and a `lucy_service.py` module that: assembles context (curriculum + exercise attempt), builds the system prompt (style + grounding), calls `llm_service`, runs the safety pass, and writes the audit log entry. The route becomes thin: auth → call service → return/stream. Alternative considered: keep logic inline and just add more branches — rejected, it's already the flagged outlier and stacking 4 more concerns into route functions would make `chat.py` unreviewable.

**3. Style selection is a pure function over signals, not a separate LLM call.**
`select_style(experience_level, topper_opt_in, message_text, recent_attempts) -> Style` runs in `lucy_service.py` before the main LLM call. **Resolved (product decision, was an open question):** Praxis924 has no tech-vs-business learner axis to key off of — it's a technology-only learning platform (Technology → Framework → Lessons), so every learner is already a "tech" learner and a `User.background` field would carry no real signal. Instead, reuse the existing `User.experience_level` enum (`fresher`/`1-3_years`/`3-5_years`/`senior`, already collected at registration — no migration needed): `fresher`/`1-3_years` → `default` (example-first, more scaffolding), `3-5_years`/`senior` → `tech_grad` (rule-first, less hand-holding). Stress/frustration detection is a small keyword/heuristic check (e.g. negation + frustration markers, short angry messages, repeated wrong attempts) — not a second LLM round-trip, to keep latency and cost down. The "topper" Socratic style is opt-in per learner (a preference flag), since forcing all learners into "never answer directly" would be actively bad UX for most. Alternative considered: ask the LLM itself to pick a style via a router prompt — rejected for v1 as an extra network call and an extra failure mode; revisit only if heuristics prove too coarse.
Once selected, the style maps to a system-prompt fragment (analogous to `chat_templates.py`'s `CHAT_ROLE_SYSTEM_PROMPTS`) that is concatenated with the persona (`role`) prompt and any grounding context.

**4. Curriculum grounding reuses the tutor's context-capping approach, not its LangChain chain.**
`lucy_service.build_grounding_context(session)` — if the session (or an explicit per-message override) has a `technology_id`/`framework_id`/lesson reference, concatenate relevant `ContentItem.sections` (or the specific lesson if the learner is on a lesson page when opening Lucy) capped at a constant analogous to `_TUTOR_MAX_CONTEXT_CHARS` (~3000 chars), same reasoning as the tutor: keep prompts within provider token/TPM limits. This context is folded into the `system_prompt` string passed to `llm_service.build_chat_messages`, keeping `llm_service` itself domain-agnostic (per its existing design).

**5. Error-correction is triggered by an explicit link, not inferred from free text.**
When a learner opens Lucy from an exercise result (e.g. "ask Lucy about this" button after a wrong `ExerciseAttempt`) or references an `exercise_attempt_id` in the message payload, `lucy_service` loads `Exercise.question/options/answer/solution` + the attempt's submitted `answer`, and asks the LLM to explain the specific diff. Alternative considered: have Lucy infer "the learner seems to be describing a wrong answer" from free text — rejected as unreliable and unnecessary; a concrete `exercise_attempt_id` field is cheap to add to `ChatMessageCreate` and the frontend already has this attempt's id available at the moment it's wrong.

**6. Safety pass and audit log are lightweight and synchronous, not a separate service/queue.**
A guardrail check runs in-process before persisting/streaming a reply (simple pattern: reject/flag on self-harm, harassment, or academic-integrity red flags like "just give me the exam answer" phrased as a direct cheat request — start with a keyword/heuristic + prompt-instruction combination, not a separate ML classifier, consistent with "no new external dependency" scope). Every Lucy turn writes one audit row via a `chat_audit_log` table (flat `type`+`payload` JSON, modeled on `notification.py`/`notification_repository.py`'s pattern) — new table, no migration needed (`create_all` picks it up once imported in `main.py`). Alternative considered: send flagged content to a third-party moderation API — deferred; no such provider is configured today (`.env`/`llm_service` has none), and adding one is out of scope for this change.

**7. GDPR export/delete are new endpoints scoped to Lucy's own data, reusing cascade-delete.**
`GET /chat/me/export` returns a JSON dump of the caller's `ChatSession`+`ChatMessage`+`chat_audit_log` rows (repository method, not raw SQL in the route). `DELETE /chat/me/data` deletes the same scoped rows (sessions cascade-delete their messages via existing `ondelete="CASCADE"`; audit log rows deleted explicitly by `user_id`). Both routes use `get_current_user` (same auth pattern as existing chat routes) — no admin route needed since this is self-service. Alternative considered: bundle this into whatever future "delete my account" flow the product eventually builds — rejected; the proposal explicitly scopes GDPR to Lucy's own data now, and a future account-deletion feature can call the same repository method rather than the other way around.

**8. Streaming/UI stays on the existing SSE contract; only the payload set grows.**
No changes to `stream.ts` or its `{"t": ...}` / `[DONE]` framing. The `/message/stream` route gains: (a) reading grounding/style inputs before starting the generator, (b) running the safety check on the fully-accumulated reply before the final persist (already the pattern used for the "no response" sentinel), (c) an extra terminal SSE event or trailing message field carrying which style was used, so the frontend can show "Lucy (encouraging mode)" or similar without a second round-trip.

## Risks / Trade-offs

- **[Heuristic style/stress detection misfires]** → keep detection conservative (default to "default" style on ambiguous signals) and log `style_used` per message (via decision #1's `ChatMessage.style_used` column) so misfires are observable and tunable without a schema change.
- **[Curriculum grounding context could push prompts over provider TPM limits when combined with style + persona + history]** → keep the same ~3000-char cap as the tutor and trim history length in `lucy_service` before concatenation; if quota errors still increase, fall back to no-grounding rather than failing the turn (consistent with existing "LLM unavailable → 503" handling, which stays as the final fallback).
- **[Adding FK columns to `ChatSession`/`ChatMessage` requires a migration on a live table]** → additive nullable columns are low-risk ALTERs; still run `alembic revision --autogenerate` + review + `check_migration_drift.sh` (CI already gates this) before merging, per repo convention.
- **[Safety heuristics are weak by design (no ML classifier, no third-party moderation)]** → explicitly a v1 non-goal to add heavier moderation; mitigate by logging all flagged interactions to `chat_audit_log` for manual review, and keep the guardrail rules in one place (`lucy_service.py`) so upgrading to a real classifier later is a localized change.
- **[GDPR export/delete scoped only to Lucy, not full account]** → document clearly in the endpoint description/API docs that this does not delete the learner's account or non-Lucy data, so it isn't mistaken for full account deletion.
- **[Moving `chat.py` logic into a service mid-flight risks regressing the already-shipped `chat` spec's behavior (atomic commit semantics, disconnect-safe persistence)]** → the existing `chat` spec's scenarios (rollback on LLM failure, persist-on-disconnect) become regression-test scenarios for the new `lucy_service`; tasks.md should port them as tests before/while moving the code, not after.

## Migration Plan

1. Add nullable columns to `ChatSession`/`ChatMessage` + new `chat_audit_log` table (model + Alembic migration for the ALTERs; `create_all` covers the new table).
2. Extract `chat_repository.py` + `lucy_service.py` from `chat.py`'s inline logic, preserving existing route behavior 1:1 (verified against the current `chat` spec's scenarios) before adding any new behavior — a pure refactor commit.
3. Layer in style selection, then grounding, then error-correction, then safety/audit, then GDPR endpoints, then frontend UI — matching the proposal's 8-step order, each independently testable and deployable.
4. Rollback: each step is additive/backward-compatible; if a step misbehaves in prod, the prior step's code path can be re-enabled via a feature flag on `lucy_service` (e.g. `LUCY_GROUNDING_ENABLED`) without a DB rollback, since no destructive schema change occurs at any step.

## Open Questions

- ~~Where does "learner background" (tech vs. business) come from?~~ **Resolved (product decision):** there is no tech-vs-business axis on this platform — reuse `User.experience_level` instead (see decision #3). No new field, no migration.
- Should the "topper" Socratic style be opt-in (a learner preference) or something Lucy infers from consistently-correct exercise history? Decision #3 assumes opt-in for v1; revisit if product wants it adaptive.
- ~~Should curriculum grounding auto-attach based on "what page the learner was on when they opened Lucy," or only when explicitly selected?~~ **Resolved (product decision):** yes — an "Ask Lucy" entry point on the lesson/module viewer opens (or continues) a Lucy session pre-scoped to that lesson's `technology_id`/`framework_id`/lesson reference, with no manual explanation required from the learner. This makes Lucy reachable from *inside* a learning module, not only from the sidebar/dashboard link, so a stuck learner doesn't have to navigate away and re-describe what they're stuck on. See Step 4, task 4.7.
