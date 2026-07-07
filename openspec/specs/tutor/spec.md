# Lesson Tutor Specification

## Purpose
The lesson tutor lets an authenticated learner ask free-form questions about a specific published lesson and receive AI answers that are grounded in that lesson's own content. The tutor is exposed as two backend endpoints on the learner-facing content API — a streaming Server-Sent-Events variant and a non-streaming variant — both implemented via a shared LangChain LCEL chain (`app/services/tutor_chain.py`) over the configured LLM provider. The frontend "Ask the Tutor" drawer consumes the streaming endpoint so answers render token-by-token, anchored to the lesson the learner is viewing.

## Requirements

### Requirement: Lesson-anchored tutor question
The system SHALL expose `POST /content/items/{content_id}/tutor` and `POST /content/items/{content_id}/tutor/stream`, each accepting a `TutorRequest` (`query` non-empty string plus optional `history` of `{role, content}` turns), requiring an authenticated user, and answering questions anchored to the published lesson identified by `content_id`. The prior conversation `history` SHALL be replayed as LangChain Human/AI messages so the answer is conversationally contextual.

#### Scenario: Authenticated learner asks about a published lesson
- **GIVEN** a published lesson with id `content_id` and a logged-in learner
- **WHEN** the learner POSTs `{ "query": "explain closures", "history": [...] }` to `/content/items/{content_id}/tutor` (or `.../tutor/stream`)
- **THEN** the system builds the tutor chain with a system prompt naming the lesson, replays the history, appends the query, and returns an answer scoped to that lesson

#### Scenario: Lesson is missing or not published
- **GIVEN** a `content_id` that does not exist or whose status is not `published`
- **WHEN** the learner calls either tutor endpoint for it
- **THEN** the system SHALL raise `ResourceNotFoundError` ("Content not found") and not invoke the LLM

### Requirement: Answers grounded in the lesson's own sections, capped
The system SHALL ground every tutor answer in the lesson's own section content by concatenating each section's text in `order_index` order and truncating the combined context to `_TUTOR_MAX_CONTEXT_CHARS` (3000 characters), then embedding it in the tutor system prompt. The prompt SHALL instruct the tutor to answer using that lesson material and, when a question is outside the lesson's scope, to say so briefly and guide the learner back to the lesson.

#### Scenario: Grounding context is assembled and capped
- **WHEN** the tutor chain builds the system prompt for a lesson
- **THEN** it concatenates the lesson's sections (sorted by `order_index`, skipping empty content) and truncates the result to 3000 characters before including it between `--- LESSON MATERIAL ---` / `--- END ---` markers

#### Scenario: Lesson has no usable section content
- **GIVEN** a published lesson whose sections are all empty
- **WHEN** the tutor system prompt is built
- **THEN** the lesson-material block SHALL contain `(no lesson content available)` rather than empty text

### Requirement: Token-by-token SSE streaming
The `POST /content/items/{content_id}/tutor/stream` endpoint SHALL return a `StreamingResponse` with media type `text/event-stream` that emits each chain chunk as a Server-Sent Event line `data: {"t": "<chunk>"}\n\n` and terminates the stream with `data: [DONE]\n\n`. Non-empty chunks from the chain's async stream SHALL be forwarded as they arrive so the client can render the answer progressively.

#### Scenario: Streaming a tutor answer
- **GIVEN** a valid streaming tutor request for a published lesson
- **WHEN** the LangChain chain streams answer chunks via `astream`
- **THEN** each non-empty chunk is emitted as `data: {"t": "..."}\n\n` and a final `data: [DONE]\n\n` is sent when the stream ends

#### Scenario: Frontend drawer consumes the stream
- **GIVEN** the "Ask the Tutor" drawer anchored to the current lesson
- **WHEN** the learner submits a question
- **THEN** the drawer POSTs to `/content/items/{lessonId}/tutor/stream` via `streamPost`, appends each `t` chunk to the in-progress assistant message, and aborts the fetch on unmount

### Requirement: Non-streaming tutor variant
The `POST /content/items/{content_id}/tutor` endpoint SHALL invoke the same tutor chain synchronously (`ainvoke`) and return a `TutorResponse` whose `answer` field holds the complete generated reply as a single string, using the same grounding and history handling as the streaming variant.

#### Scenario: Requesting a full answer without streaming
- **GIVEN** a valid tutor request for a published lesson
- **WHEN** the learner POSTs to `/content/items/{content_id}/tutor`
- **THEN** the system returns `{ "answer": "<full reply>" }` produced by `call_tutor` over the same lesson-grounded chain

### Requirement: Provider selection and unavailability handling
The tutor chain SHALL use a single shared LangChain ChatModel selected by provider priority Groq → Gemini → Hugging Face (mirroring the app's LLM configuration). When no provider is configured, building the chain SHALL raise a `RuntimeError`. During streaming, if the chain fails to produce an answer, the system SHALL log the error and emit a single fallback SSE token `[Error: could not reach AI — please try again]` before the `[DONE]` sentinel, so the stream always closes cleanly.

#### Scenario: No LLM provider configured
- **GIVEN** none of `GROQ_API_KEY`, `GEMINI_API_KEY`, or `HF_TOKEN` is set
- **WHEN** a tutor endpoint attempts to build/use the chain
- **THEN** `get_lc_llm()` raises `RuntimeError("No LLM provider configured...")`

#### Scenario: Provider errors mid-stream
- **GIVEN** a streaming tutor request where the LLM call raises during `astream`
- **WHEN** the exception is caught
- **THEN** the system logs the error, yields `data: {"t": "[Error: could not reach AI — please try again]"}\n\n`, and still yields `data: [DONE]\n\n`
