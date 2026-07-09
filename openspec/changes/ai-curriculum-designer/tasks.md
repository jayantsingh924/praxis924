## 1. LLM service methods

- [x] 1.1 Add `_safe_json_dict(text) -> dict` helper to `llm_service.py`, mirroring `_safe_json_list` (strip code-fence markers, `json.loads`, return `{}` on failure or if parsed value is a list).
- [x] 1.2 Add `generate_framework_metadata(self, *, goal: str, technology: str, learning_level: str | None) -> dict` to `LLMService`: dev-fallback deterministic draft when `not self.available` (description notes "Configure an LLM provider for AI-generated curriculum"); else build a "Senior Curriculum Designer" persona system prompt + user prompt requesting STRICT JSON with keys `name`, `description`, `learning_outcome`, `estimated_duration`, `difficulty`, `path_type`, `icon`, `display_order`; call `_run_llm`; parse via `_safe_json_dict`; fall back to the deterministic draft on empty/unparseable result.
- [x] 1.3 Add `generate_curriculum_roadmap(self, *, technology: str, target_role: str, experience_level: str, target_duration: str) -> list[dict]` to `LLMService`: same pattern as 1.2 but persona-framed for full-roadmap design, requesting a JSON array of path objects (same fields as 1.2 plus `learning_level`); dev-fallback and parse-failure fallback both return a small generic starter roadmap (e.g. 3 paths, one per `LearningLevel`).
- [x] 1.4 Add enum-coercion helper (case-insensitive match against `DifficultyLevel`/`LearningPathType` values, returning `None` on no match) and apply it to `difficulty`/`path_type` in both new methods' outputs before returning.

## 2. Schemas

- [x] 2.1 Add `FrameworkMetadataRequest {goal: str}` to `schemas/content.py`.
- [x] 2.2 Add `FrameworkMetadataDraft` (fields: `name`, `description`, `learning_outcome`, `estimated_duration`, `difficulty`, `path_type`, `icon`, `display_order` — all `Optional` since AI output may omit fields) to `schemas/content.py`.
- [x] 2.3 Add `CurriculumRequest {target_role: str, experience_level: str, target_duration: str}` to `schemas/content.py`.
- [x] 2.4 Add `CurriculumPathDraft` (same fields as `FrameworkMetadataDraft` plus `learning_level: Optional[LearningLevel]`) and `CurriculumDraftResponse {paths: list[CurriculumPathDraft]}` to `schemas/content.py`.

## 3. Admin endpoints

- [x] 3.1 Add `POST /admin/frameworks/{fw_id}/generate-metadata` to `api/v1/admin.py`: look up the Framework (404 via `ResourceNotFoundError` if missing), read its `learning_level` and parent Technology name, call `llm_service.generate_framework_metadata(...)`, return `FrameworkMetadataDraft`. No DB writes.
- [x] 3.2 Add `POST /admin/technologies/{tech_id}/generate-curriculum` to `api/v1/admin.py`: look up the Technology (404 if missing), call `llm_service.generate_curriculum_roadmap(...)`, return `CurriculumDraftResponse`. No DB writes.

## 4. Content-generation prompt upgrade

- [x] 4.1 Rewrite `generate_syllabus`'s system prompt in `llm_service.py` with a curriculum-designer persona framing (keep the existing "STRICT JSON only" instruction and output shape unchanged — this is prompt text only, no schema change).
- [x] 4.2 Verify the existing syllabus scenarios in `openspec/specs/content-generation/spec.md` (admin generates syllabus, missing subject rejected) still pass unchanged after the prompt-text edit — no behavior change expected, only wording.

## 5. Frontend — Learning Path AI-assist

- [x] 5.1 Add `generateFrameworkMetadata(fwId, goal)` and `generateCurriculum(techId, profile)` calls to `admin-service.ts`, typed against the new draft response shapes.
- [x] 5.2 On the create-Framework form (`admin/technologies/[techId]/page.tsx`), add a "✨ Generate with AI" action: prompts for a short goal string, calls `generateFrameworkMetadata` (framework must exist first, or create a bare framework with just the name, then call generate-metadata to refine it — resolve per Open Question in design.md at implementation time), pre-fills the form's other fields from the draft, leaving Create/Save as an explicit admin action. Resolved: creates a bare Framework (name + level), drafts metadata, then opens the existing Edit modal pre-filled for review.

## 6. Frontend — Technology curriculum generator

- [x] 6.1 Add a "✨ Generate Curriculum" button on the Technology admin page opening a goal-profile modal (`target_role`, `experience_level`, `target_duration`).
- [x] 6.2 On submit, call `generateCurriculum`, then render the returned draft paths grouped by `learning_level` with per-item edit fields and a remove option.
- [x] 6.3 On confirm, call the existing `createFramework` once per approved path (in the draft's order, omitting `display_order` so the backend auto-appends), then reload the technology's framework list.

## 7. Verification

- [x] 7.1 `uv run pytest` passes with the new LLM-service methods covered (dev-fallback path at minimum, given no test provider key in CI). — 9 passed, 4 skipped.
- [x] 7.2 Manually verify both new endpoints with no provider key configured return the deterministic fallback drafts without error. — verified directly against LLMService with all provider keys stripped; both methods returned correct placeholder drafts.
- [x] 7.3 Manually verify `generate-curriculum` → approve subset → `createFramework` per path produces correctly auto-appended `display_order` values within each `learning_level` group. — verified live with real Groq provider: 6-path AI Engineer roadmap generated, all 6 created via existing endpoint, display_order correctly auto-appended per level (continuing from existing rows where applicable).
- [x] 7.4 `openspec validate ai-curriculum-designer --strict` passes before archiving.

## 8. Curriculum-generation enhancements (follow-up round)

- [x] 8.1 Extend `CurriculumRequest` with `target_audience`, `current_experience`, `learning_goal`, `learning_style` (all optional) and thread them into `generate_curriculum_roadmap`'s prompt for richer context.
- [x] 8.2 Rename `generate_curriculum_roadmap`'s persona to "Curriculum Architect" and add an explicit dependency-ordering instruction (foundational/prerequisite topics must precede the topics that depend on them, e.g. HTTP/REST/JSON before FastAPI, core language before frameworks, ML fundamentals before deep learning/LLMs).
- [x] 8.3 Add `LLMService.suggest_curriculum_gaps(technology, paths) -> list[dict]` — a self-critique pass over an already-drafted roadmap that returns suggested additional paths (missing prerequisites), with a deterministic empty-list fallback when unavailable.
- [x] 8.4 Add `POST /admin/technologies/{tech_id}/generate-curriculum/gaps` admin endpoint wrapping 8.3, returning suggested `CurriculumPathDraft`s to append (draft only, no DB writes).
- [x] 8.5 Frontend: enrich the Generate Curriculum modal with the new fields (target audience dropdown, current experience dropdown, learning goal free text, target duration presets, learning style dropdown) and example-role quick-fill chips (AI Engineer, Backend Developer, Embedded Engineer, Data Scientist, Full Stack Developer, DevOps Engineer) that populate `target_role`/`target_audience`/`experience_level`.
- [x] 8.6 Frontend: after a roadmap draft is generated, add a "Check for Gaps" action calling the new gaps endpoint and appending any suggested paths into the reviewable draft list (still subject to the same edit/remove/approve flow — no auto-persist).
- [x] 8.7 Verify: generate a roadmap for a technology known to have an ordering gap (e.g. ask for "FastAPI to production AI APIs" without foundational HTTP/REST context) and confirm the dependency-ordering instruction measurably improves ordering versus the pre-8.2 prompt. — Verified live: gap-check on a draft with only {FastAPI, LLMs+RAG} correctly surfaced HTTP/REST Fundamentals, JSON Data Format, Python Fundamentals, and Intro to LLMs as missing prerequisites. Full roadmap generation for a "zero-experience AI Engineer" profile produced correctly ordered 10-path roadmap (programming → data structures → ML → deep learning → NLP/CV → capstone → certification).

## 9. Prompt-management refactor

- [x] 9.1 Introduce `app/prompts/base.py::PromptSpec` (name, version, system_prompt, user_template, temperature, max_tokens) following the repo's existing `app/prompts/chat_templates.py` convention (module-per-agent, no new top-level package).
- [x] 9.2 Move all four AI methods' prompt text out of `llm_service.py` into dedicated specs: `curriculum_designer.py`, `learning_path_designer.py`, `curriculum_gap_reviewer.py`, `syllabus_designer.py`. `_run_llm` extended to accept `max_tokens` so each spec's own budget is honored.
- [x] 9.3 Upgrade `curriculum_designer`'s prompt content: explicit "avoid duplicate topics", "gradually increase difficulty", "include only paths actually needed", and "resemble MIT/Stanford/Microsoft Learn/Coursera/bootcamp curricula" instructions; output envelope changed to `{"technology": ..., "roadmap": [...]}` with `learning_outcomes` as a list.
- [x] 9.4 Map the new `duration`/`type`/`learning_outcomes` (list) fields from the LLM's raw JSON onto the stable `estimated_duration`/`path_type`/`learning_outcome` (joined string) fields already used by `CurriculumPathDraft`/`FrameworkMetadataDraft` and the DB — no schema or migration change, since `Framework.learning_outcome` remains a single text field.
- [x] 9.5 Verify: full pytest suite (scoped away from the unrelated concurrent presence/notifications work-in-progress) passes; live-verified the Python/AI-Engineer and C/Embedded-Engineer examples produce correctly ordered, correctly mapped output through the new prompt specs.

## 10. Prompt-call observability

- [x] 10.1 Add `LLMService._run_prompt(spec, **kwargs)` wrapping render+call+log so every AI generation call logs `prompt=<name> version=<version> provider=<provider> output_chars=<len>` — the minimal "which prompt produced this" trail, without building a full tracing/usage-metrics system.
- [x] 10.2 Migrate all four generation methods (syllabus, framework metadata, curriculum roadmap, gap review) to use `_run_prompt` instead of manually unpacking `spec.system_prompt`/`temperature`/`max_tokens` at each call site.
- [x] 10.3 Verify: live call to `generate-curriculum` produces a log line with correct prompt name/version/provider/output length.

## 11. Granularity fix (prompt-only, per explicit decision — no hardcoded topic validation)

- [x] 11.1 Add granularity-avoidance + self-review instructions to `curriculum_designer`'s system prompt (bumped to v1.1): explicitly names concept-level items (Variables, Pointers, Loops, etc.) that should be lessons not Learning Paths, generalized as a rule applicable to any technology, plus a self-review pass before returning.
- [x] 11.2 Add `curriculum_granularity_reviewer.py` prompt + `LLMService.review_curriculum_granularity(...)` — a second AI pass (run alongside the existing gap-check, not a code-level validator) that merges overly-narrow paths into broader ones, returning the full revised roadmap only when a merge is warranted (empty means "draft is fine as is").
- [x] 11.3 Extend `CurriculumGapsResponse` with `revised_paths`; `/generate-curriculum/gaps` now runs both the gap reviewer and the granularity reviewer and returns both.
- [x] 11.4 Frontend: "Check for Gaps" now also applies `revised_paths` (replacing the draft with the AI's merged version, never emptying it) before layering on any new gap `suggestions`, with a notice banner summarizing what changed.
- [x] 11.5 Verify: fed the gaps endpoint a deliberately over-granular draft (Variables, Pointers, Loops, Functions as separate Foundation paths). AI Curriculum Reviewer correctly merged all 4 into a single "Programming Fundamentals in C" path, left the already-well-scoped "Data Structures and Algorithms in C" path untouched, and separately surfaced 3 gap suggestions — confirming the two review dimensions (missing vs. too-narrow) work independently and correctly. No hardcoded topic-name checks anywhere in the implementation.

## 12. Hardening pass (external review response)

- [x] 12.1 Fix `reorder_frameworks` writing `order_index` while `list_frameworks` sorts by `display_order` — "Arrange Order" silently had no effect on the actual displayed order. Fixed to write `display_order`, numbered per `learning_level` group (matching how `create_framework`'s auto-append already scopes it). Regression-tested.
- [x] 12.2 Verified a clean local frontend build (`npm install && npm run build`) — the reviewer's local build failure was a missing `node_modules` (never installed outside Docker), not a code issue; Docker's build has been the real signal all along and stays clean.
- [x] 12.3 Added `test_curriculum_generation.py`: 11 tests covering generate-metadata (dev-fallback + 404), generate-curriculum (dev-fallback + 404), generate-curriculum/gaps (empty-never-null), Framework auto-append, the reorder regression (both the general fix and per-level scoping), and pure unit tests of `_map_roadmap_paths`/`_coerce_enum_value`.
- [x] 12.4 Soft gate implemented: a visible warning banner shows whenever the draft hasn't been AI-reviewed, and clicking "Create" without having run "Check for Gaps" opens an explicit "Create without AI review?" confirmation (Go Back / Create Anyway) rather than creating immediately. Editing or removing a draft path after a review invalidates it (re-review nudged again). Never a hard block — admin can always override.
- [x] 12.5 Same mechanism covers this: the granularity reviewer already auto-merges narrow paths into the draft when "Check for Gaps" runs, so the risk is only ever "admin skipped the check entirely" — which 12.4's confirm-gate now catches.

## 13. Additional finding (outside reviewer's cited scope, fixed per follow-up decision)

- [x] 13.1 Fixed `api/v1/roadmap.py::_published_lessons_for_track` — same stale-`order_index` issue as 12.1, in the weekly-checkpoint roadmap feature. Now sorts by `(learning_level, display_order, created_at)` matching `content_repository.list_frameworks`, computed in Python (not relying on Foundation/Intermediate/Professional happening to sort alphabetically in SQL).
