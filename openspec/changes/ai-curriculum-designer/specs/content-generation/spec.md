## MODIFIED Requirements

### Requirement: Syllabus generation into ordered lesson drafts
The system SHALL, on `POST /admin/frameworks/{fw_id}/syllabus`, call `create_syllabus` which asks the LLM (`llm_service.generate_syllabus`) for an ordered basics→advanced outline and persist each entry as a `ContentItem` lesson draft under the framework. Each created lesson SHALL be given `order_index` reflecting outline position, `status = draft`, and `generation_status = pending`, with an invalid or missing `level` defaulting to `basic` and a missing `topic` defaulting to the subject. No lesson content is generated at this stage; at most `MAX_SYLLABUS_LESSONS` (30) lessons are created. The LLM prompt SHALL frame the request with a curriculum-designer persona (e.g. "You are a Senior Computer Science Professor...") rather than a bare instruction, and MAY request per-lesson `objectives`/`prerequisites` fields in the outline when the LLM supports it; these additional fields, if returned, are not currently persisted onto `ContentItem` (no schema change) and are used only to enrich the generation prompt context — this is a prompt-quality change, not a new stored field.

#### Scenario: Admin generates a syllabus
- **GIVEN** an existing framework and a non-empty subject
- **WHEN** an admin calls `POST /admin/frameworks/{fw_id}/syllabus`
- **THEN** the LLM returns an ordered outline and each valid entry becomes a lesson draft with `status = draft`, `generation_status = pending`, and a sequential `order_index`

#### Scenario: Missing subject is rejected
- **GIVEN** a request whose subject and framework name are both empty
- **WHEN** the endpoint runs
- **THEN** it raises `ValidationError` ("A subject is required to generate a syllabus") and creates no lessons

#### Scenario: Outline generation uses a persona-framed prompt
- **GIVEN** an admin requests syllabus generation for a subject
- **WHEN** `llm_service.generate_syllabus` builds its system prompt
- **THEN** the prompt establishes a curriculum-designer persona before the JSON-output instructions, and the deterministic no-provider fallback outline is unchanged in shape (a fixed 4-lesson generic outline)
