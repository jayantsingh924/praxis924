## Context

Praxis924's only existing AI-driven curriculum step is `POST /admin/frameworks/{fw_id}/syllabus` (`content_generation.create_syllabus`), which calls `LLMService.generate_syllabus(subject, technology, framework, notes)` and persists the returned outline as `ContentItem` lesson drafts. It is a **plain synchronous call** (no DBOS) returning `201` — DBOS is reserved for the crash-resumable, multi-step `generate-all` lesson-content pipeline (`generation_workflow.py`), not for single-LLM-call endpoints. `generate_syllabus` follows a fixed pattern: build a system+user prompt demanding "STRICT JSON only", call `self._run_llm(...)`, parse with `self._safe_json_list(...)`, and fall back to a deterministic placeholder (`_fallback()`) both when no provider is configured (`self.available is False`) and when the LLM call/parse fails. `SyllabusRequest` in `schemas/content.py` is the existing precedent for a request schema that doesn't map to a DB model.

The Framework model already has `learning_level`, `display_order`, `difficulty`, `path_type`, `estimated_duration`, and `icon` (added in the learning-roadmap change) — these fields exist but today only get populated by an admin typing into a form.

## Goals / Non-Goals

**Goals:**
- Let an admin get a fully-drafted Framework ("Learning Path") — all of the fields above, plus `description`/`learning_outcome` — from a one-line goal, reviewable/editable before saving.
- Let an admin get a fully-drafted multi-path roadmap for a Technology from a goal profile (role, experience, duration), reviewable/editable before any Framework rows are created.
- Reuse the existing synchronous, non-DBOS, provider-fallback, JSON-strict-prompt, deterministic-fallback pattern exactly as `generate_syllabus` does it — no new architectural pattern.
- Reuse the existing `POST /admin/technologies/{tech_id}/frameworks` create endpoint (with its auto-append `display_order` logic) to actually persist admin-approved drafts — no new "confirm/persist" endpoint.

**Non-Goals:**
- No separate "agent" microservices, message queue, or new async infra. Two new LLM-service methods plus two new thin admin endpoints, matching `generate_syllabus`'s shape.
- No DBOS workflow — these are single-LLM-call, sub-few-seconds operations like the syllabus generator, not the multi-stage lesson pipeline.
- No auto-persistence of AI output. Both new endpoints return drafts only; the admin explicitly creates each approved Framework via the existing create endpoint (one call per path, as today).
- No upgrade to the per-lesson generation review-loop/exercise-plan/grounding mechanics — only prompt text changes for persona framing, within `content-generation`'s existing behavior.
- No new database columns or tables.

## Decisions

**LLM service methods, not a new service module.** Add `generate_framework_metadata(*, goal: str, technology: str, learning_level: str | None) -> dict` and `generate_curriculum_roadmap(*, technology: str, target_role: str, experience_level: str, target_duration: str) -> list[dict]` directly on `LLMService`, next to `generate_syllabus`. Rationale: these are the same kind of operation (one JSON-strict prompt, one parse, one fallback) as everything else already in that class; a new `services/curriculum_generation.py` would only add a thin pass-through with no logic of its own (the admin router can call `llm_service` directly, same as the syllabus endpoint calls `content_generation.create_syllabus` which itself calls `llm_service`). Considered: a new `curriculum_generation.py` service module mirroring `content_generation.py` — rejected for now because, unlike `create_syllabus`, neither new method needs to touch the database (no ContentItem/Framework rows created), so there's no persistence logic to house in a service layer; the router can call `llm_service` directly. Revisit if a persistence step is added later.

**New JSON-object parser, `_safe_json_dict`.** `generate_framework_metadata` returns one object, not a list. `_safe_json_list` already unwraps a dict into a one-item list, but calling code would need an `outline[0]` — clearer to add a sibling `_safe_json_dict(text) -> dict` (same regex-fence-stripping, returns `{}` on failure or if the parsed value is a list) and use `_safe_json_list` only for the curriculum roadmap (a list of path drafts).

**No new DB persistence in the generation calls.** Both endpoints return a draft payload; the admin reviews/edits in the UI, then the frontend calls the *existing* `POST /admin/technologies/{tech_id}/frameworks` once per approved path. This keeps `create_framework`'s auto-append-`display_order` and slug-uniqueness logic as the single source of truth for what actually gets persisted, and means a bad/rejected AI draft never touches the database. Considered: persist immediately as `is_active = False` drafts — rejected because it would require a new "draft" concept for Frameworks (none exists today; `is_active` means published/unpublished, not draft) and a cleanup path for rejected drafts.

**Response shape mirrors `FrameworkBase`, not `FrameworkOut`.** New schemas `FrameworkMetadataDraft` and `CurriculumPathDraft` carry the same fields as `FrameworkBase` (`name`, `description`, `learning_outcome`, `learning_level`, `display_order`, `difficulty`, `path_type`, `estimated_duration`, `icon`) with no `id`/`slug`/`technology_id`/`created_at` — there is no DB row yet. The frontend can pass a `FrameworkMetadataDraft` straight through as the body of the existing create-framework call once approved (same shape as `FrameworkCreate` minus `slug`, which is server-derived).

**Persona prompt text lives inline in `llm_service.py`,** as a module-level constant string per method (matching how `generate_syllabus`'s system prompt is an inline string), not a template file or prompt-management system — consistent with existing prompt storage in this codebase (no prompt templating layer exists today).

**Endpoints are synchronous, `200 OK`, admin-only, in `api/v1/admin.py`** next to the syllabus endpoint:
- `POST /admin/frameworks/{fw_id}/generate-metadata` — body `FrameworkMetadataRequest {goal: str}`; reads `fw.learning_level` and `fw.technology.name` from the existing Framework row (the Framework must already exist — this drafts metadata for an already-created-but-mostly-empty path, matching the "Generate with AI" button living on the create/edit form) → returns `FrameworkMetadataDraft`.
- `POST /admin/technologies/{tech_id}/generate-curriculum` — body `CurriculumRequest {target_role: str, experience_level: str, target_duration: str}` → returns `CurriculumDraftResponse {paths: list[CurriculumPathDraft]}`.

**Fallback content is deterministic and clearly labeled**, following `_fallback_exercises`'s convention of embedding a note like "Configure an LLM provider for AI-generated curriculum" in the placeholder `description`, so an admin without a configured provider sees an obviously-generic draft rather than something that looks AI-designed.

## Risks / Trade-offs

- **[Risk]** AI-suggested `display_order` values across a multi-path curriculum draft could collide or not match what `create_framework`'s auto-append logic produces once paths are created one at a time. → **Mitigation**: treat the AI's `display_order` as a *within-level suggestion* only; the frontend sends paths to `create_framework` in the AI's suggested order without a `display_order` value, letting the existing auto-append-at-end-of-level logic assign the real value (already verified to auto-append correctly in the learning-roadmap change).
- **[Risk]** LLM may return `path_type`/`difficulty` values that don't match the `LearningPathType`/`DifficultyLevel` enums (e.g. "Beginner-friendly" instead of "Beginner"). → **Mitigation**: validate/coerce in the endpoint (case-insensitive match against enum values, default to `None` on no match) before returning the draft, same defensive coercion `create_syllabus` already does for lesson `level`.
- **[Risk]** A multi-path curriculum call is a single large prompt; a truncated/malformed LLM response loses the whole roadmap, not just one path. → **Mitigation**: `_safe_json_list` already degrades to `[]` on parse failure, which triggers the deterministic fallback (a small generic starter roadmap), matching `generate_syllabus`'s existing behavior — no partial-success handling needed for a v1.
- **[Trade-off]** Returning drafts instead of persisting means an extra round-trip (admin must still click "Create" per path) rather than one-click roadmap creation. Accepted deliberately per the proposal's "admin as reviewer" framing and to avoid a new draft-state concept on Framework.

## Migration Plan

No database migration. Deploy is a normal backend + frontend rebuild:
1. Add the two `LLMService` methods and `_safe_json_dict` helper.
2. Add the two admin endpoints + new Pydantic schemas.
3. Add the two frontend entry points (AI-assist button on create-Framework form; "Generate Curriculum" modal + review list on the Technology page), calling the existing create-framework endpoint for persistence.
4. No rollback concerns beyond a normal revert — nothing is persisted by the new endpoints themselves, so there is no data cleanup on rollback.

## Open Questions

- Should `generate-metadata` be callable *before* a Framework row exists (i.e. also drafting the initial framework itself), rather than only refining an already-created one? Current decision assumes the admin has already clicked "Create Learning Path" with just a name (or the form collects the goal pre-creation and calls generate-metadata first, then create-framework with the merged result) — either works with the same endpoint; the proposal's UI wiring can decide without a schema change.
- Exact wording/persona of the two new system prompts is an implementation detail for `tasks.md` / apply time, not fixed here.
