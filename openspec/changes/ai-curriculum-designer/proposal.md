## Why

Admins currently build the curriculum tree almost entirely by hand: creating each Technology, then each Framework ("Learning Path") with its `learning_level`, `display_order`, `difficulty`, `path_type`, `estimated_duration`, and `icon` typed in one at a time, before the existing AI syllabus/lesson generation ever runs. The two AI entry points that do exist (`POST /admin/frameworks/{fw_id}/syllabus` and lesson `generate`/`generate-all`) use a single generic prompt ("generate lessons") with no persona framing and produce only titles/order — none of the new structured Framework metadata, and no per-lesson objectives/prerequisites. This makes Praxis924 read as a content-hosting tool the admin populates, not a platform where AI does the curriculum design. Introducing goal-driven, persona-prompted AI generation at the Learning Path and Technology-roadmap levels — with the admin reviewing/editing AI output rather than typing every field — is a differentiating capability worth building now, while the Framework metadata fields it will populate are still new and unused.

## What Changes

- Add `POST /admin/frameworks/{fw_id}/generate-metadata`: given a short goal string (plus the Framework's existing `technology_id` and `learning_level`), an LLM call with a "Senior Curriculum Designer" persona prompt returns a structured draft — `name`, `description`, `estimated_duration`, `difficulty`, `path_type`, `learning_outcome`, suggested `icon`, suggested `display_order` — which the admin can edit before saving (does not persist the Framework itself; returns a draft payload the existing create/update-framework calls then use).
- Add `POST /admin/technologies/{tech_id}/generate-curriculum`: given a goal profile (`target_role`, `experience_level`, `target_duration_weeks` or similar), an LLM call designs a full multi-level roadmap — a list of proposed Learning Paths, each with `learning_level`, `display_order`, and the same metadata fields as above. Returns a draft list for admin review; a separate confirm step (reusing `create_framework`) persists the ones the admin approves. No Framework rows are created by the generation call itself.
- Upgrade the existing syllabus-generation prompt (`content_generation.create_syllabus` / `llm_service.generate_syllabus`) and per-lesson generation prompts to use persona framing ("You are a Senior Computer Science Professor...") and, where the schema already supports it, richer structured output — this is a prompt/output-shape change to already-shipped behavior, not new endpoints.
- Frontend: add a "✨ Generate with AI" entry point on the create-Framework form (calls `generate-metadata`, pre-fills the form fields, admin still clicks Create) and a new "✨ Generate Curriculum" flow on the Technology page (goal-profile modal → review list of proposed paths with per-item edit/remove → confirm creates the approved ones).
- Explicitly additive: manual Framework/lesson creation continues to work unchanged; AI generation is an assist layer, never a required step.

## Capabilities

### New Capabilities
- `curriculum-generation`: goal-driven AI generation of Framework ("Learning Path") metadata and multi-path Technology roadmaps, returned as admin-reviewable drafts rather than auto-persisted records.

### Modified Capabilities
- `content-generation`: the syllabus-generation and per-lesson generation prompts gain persona framing and (where schema permits) richer structured output; behavior of the generation lifecycle (statuses, review loop, exercise plan, grounding cap) is unchanged.

## Impact

- Backend: new `services/curriculum_generation.py` (or extend `content_generation.py`) for the two new LLM calls; two new admin router endpoints in `api/v1/admin.py`; new Pydantic schemas for the goal-profile request and draft-metadata response; `llm_service.py` gains one or two new structured-generation methods following the existing provider-fallback pattern (Groq → Gemini → HF) and dev-fallback-placeholder convention.
- No new database tables or columns — this reuses the Framework fields added in the learning-roadmap change; nothing is persisted by the generation calls themselves (drafts only), so no migration is needed.
- Frontend: `admin-service.ts` gains two new API calls; the Technology and create-Framework admin pages gain new UI entry points and a review/confirm modal for the multi-path curriculum draft.
- Existing `content_generation.py` / `generation_workflow.py` prompt templates are edited in place; no change to the DBOS workflow shape, `GenerationRun` tracking, or generation status lifecycle.
