# curriculum-generation Specification

## Purpose
TBD - created by archiving change ai-curriculum-designer. Update Purpose after archive.
## Requirements
### Requirement: Goal-driven Framework metadata drafting
The system SHALL, on `POST /admin/frameworks/{fw_id}/generate-metadata`, accept a `FrameworkMetadataRequest {goal: str}`, look up the target Framework's `learning_level` and parent Technology name, call `LLMService.generate_framework_metadata(goal, technology, learning_level)`, and return the result as a `FrameworkMetadataDraft` (`name`, `description`, `learning_outcome`, `estimated_duration`, `difficulty`, `path_type`, `icon`, `display_order`). The endpoint SHALL NOT create or modify any database row — it returns a draft only. An unknown `fw_id` SHALL raise `ResourceNotFoundError`.

#### Scenario: Admin drafts metadata for an existing learning path
- **GIVEN** an existing Framework with `learning_level = "Foundation"` under Technology "Python"
- **WHEN** an admin calls `POST /admin/frameworks/{fw_id}/generate-metadata` with `{"goal": "Programming Fundamentals with Python"}`
- **THEN** the response is a `FrameworkMetadataDraft` with AI-generated `name`, `description`, `estimated_duration`, `difficulty`, `path_type`, `icon`, and `display_order`, and no Framework row is created or altered

#### Scenario: Unknown framework is rejected
- **GIVEN** a `fw_id` that does not exist
- **WHEN** the endpoint is called
- **THEN** it raises `ResourceNotFoundError` and makes no LLM call

#### Scenario: Metadata draft is available without a configured LLM provider
- **GIVEN** no LLM provider key is configured (`LLMService.available` is `False`)
- **WHEN** `generate-metadata` is called
- **THEN** the response is a deterministic placeholder draft whose `description` notes that an LLM provider must be configured for AI-generated curriculum, and no error is raised

### Requirement: Goal-profile-driven multi-path curriculum drafting
The system SHALL, on `POST /admin/technologies/{tech_id}/generate-curriculum`, accept a `CurriculumRequest {target_role: str, experience_level: str, target_duration: str}`, call `LLMService.generate_curriculum_roadmap(technology, target_role, experience_level, target_duration)`, and return a `CurriculumDraftResponse {paths: list[CurriculumPathDraft]}` where each `CurriculumPathDraft` carries the same fields as `FrameworkMetadataDraft` plus `learning_level`. The endpoint SHALL NOT create any Framework rows — persistence happens only when the admin subsequently calls the existing `POST /admin/technologies/{tech_id}/frameworks` once per approved path. An unknown `tech_id` SHALL raise `ResourceNotFoundError`.

#### Scenario: Admin drafts a full roadmap from a goal profile
- **GIVEN** an existing Technology "Python"
- **WHEN** an admin calls `POST /admin/technologies/{tech_id}/generate-curriculum` with `{"target_role": "AI Engineer", "experience_level": "Beginner", "target_duration": "3 Months"}`
- **THEN** the response contains an ordered list of `CurriculumPathDraft` entries spanning multiple `learning_level` values, and no Framework rows exist in the database as a result of this call

#### Scenario: Draft paths are persisted individually by the admin
- **GIVEN** a `CurriculumDraftResponse` returned to the admin
- **WHEN** the admin approves a subset of the drafted paths and the frontend calls `POST /admin/technologies/{tech_id}/frameworks` once per approved path, omitting `display_order`
- **THEN** each approved path is created via the existing Framework-creation flow and auto-appended to the end of its `learning_level` group, in the order presented in the draft

#### Scenario: Malformed LLM output falls back to a generic starter roadmap
- **GIVEN** the LLM response for a curriculum request is not valid JSON or not a list
- **WHEN** `generate-curriculum` is called
- **THEN** the endpoint returns a small deterministic fallback roadmap instead of an error

### Requirement: Enum coercion for AI-suggested fields
The system SHALL validate any AI-suggested `difficulty` or `path_type` value against the `DifficultyLevel`/`LearningPathType` enums (case-insensitive match) before including it in a draft response, and SHALL omit the field (return `null`) rather than raise an error when the suggested value does not match any enum member.

#### Scenario: LLM suggests a non-enum difficulty value
- **GIVEN** the LLM returns `"difficulty": "Beginner-friendly"` for a drafted path
- **WHEN** the draft response is built
- **THEN** `difficulty` is `null` in the returned draft rather than the invalid string, and no error is raised

