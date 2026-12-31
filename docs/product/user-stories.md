# User Stories & Acceptance Criteria - Praxis924

Key user stories for the real flows, with acceptance criteria in Given-When-Then (Gherkin) format.

---

## Story 1: Admin Authors a Syllabus
*   **As an** admin,
*   **I want to** generate an ordered syllabus for a framework,
*   **So that** I get a basics→advanced set of lesson drafts to generate content for.

### Acceptance Criteria
```gherkin
Scenario: Generate a syllabus for a framework
  Given an admin is on a framework with a subject
  When they trigger "Generate syllabus"
  Then the LLM returns an ordered basics→advanced outline
  And a draft ContentItem is created for each lesson in order
  And each lesson's generation_status is "pending"
```

---

## Story 2: Ground a Framework with a Dataset (RAG)
*   **As an** admin,
*   **I want to** upload a JSON dataset to a framework,
*   **So that** generated lessons are grounded in trusted source material.

### Acceptance Criteria
```gherkin
Scenario: Upload and index a grounding dataset
  Given an admin is viewing a framework
  When they upload a JSON dataset
  Then a DataSource is created with status "pending"
  And it is chunked and embedded via Hugging Face into pgvector in the background
  And later generations retrieve the top-K relevant chunks to ground the lesson
```

---

## Story 3: Durable AI Lesson Generation
*   **As an** admin,
*   **I want** the system to generate a lesson durably,
*   **So that** content survives restarts and is quality-reviewed.

### Acceptance Criteria
```gherkin
Scenario: Generate a lesson with the review loop
  Given a draft lesson with source content
  When the admin triggers "Generate"
  Then a DBOS workflow is enqueued and a GenerationRun row is created
  And four sections are generated: main_explanation, practical_explanation, key_principles, summary
  And each section runs an AI review/improve loop (improve while score is below threshold, up to a capped number of rounds)
  And exercises (mcq / fill_blank / calculation) are generated
  And generation_status becomes "generated"

Scenario: Provider outage leaves the lesson re-runnable
  Given the LLM provider is unavailable or over quota
  When generation runs
  Then it raises LLMUnavailableError
  And no partial or placeholder content is persisted
  And the lesson can be generated again later
```

---

## Story 4: Fill Gaps (token-frugal)
*   **As an** admin,
*   **I want to** regenerate only what a lesson is missing,
*   **So that** I save LLM tokens and never overwrite good content.

### Acceptance Criteria
```gherkin
Scenario: Fill only missing sections and exercise kinds
  Given a generated lesson missing one section and one exercise kind
  When the admin triggers "Fill gaps"
  Then only the missing section and exercise kind are generated
  And a complete lesson triggers zero LLM calls
  And fallback placeholders are filtered out
```

---

## Story 5: Publish and Browse
*   **As an** admin and learner,
*   **I want to** publish generated lessons and browse them,
*   **So that** learners can study the curriculum.

### Acceptance Criteria
```gherkin
Scenario: Publish a generated lesson
  Given a lesson with generation_status "generated"
  When the admin publishes it
  Then its status becomes "published"

Scenario: Learner browses a published lesson
  Given a learner (or guest) opens the library
  When they open a published lesson
  Then the viewer renders the four sections
  And tabs for Practice (exercises), Code (challenge), and Sources (citations)
```

---

## Story 6: Practice Exercises and the Coding Challenge
*   **As a** learner,
*   **I want to** answer exercises and attempt the AI-graded coding challenge,
*   **So that** I reinforce and verify my understanding.

### Acceptance Criteria
```gherkin
Scenario: Answer an exercise
  Given a learner is on a lesson's Practice tab
  When they submit an answer to an mcq / fill_blank / calculation exercise
  Then it is graded
  And the attempt is recorded against their progress (accuracy)

Scenario: Submit the coding challenge for AI grading
  Given a learner opens a lesson's coding challenge
  When they submit their code
  Then the backend returns an AI-generated grade and feedback
  And no user code is executed on the server
  And passing marks the lesson's challenge as passed
```

---

## Story 7: Lesson-Anchored AI Tutor
*   **As a** learner,
*   **I want to** ask questions about the current lesson,
*   **So that** I get grounded help without leaving the lesson.

### Acceptance Criteria
```gherkin
Scenario: Stream a tutor answer grounded in the lesson
  Given a learner is viewing a published lesson
  When they ask the tutor a question
  Then the answer is grounded in the lesson's own sections
  And it streams token-by-token over SSE
  And out-of-scope questions are briefly redirected back to the lesson
```

---

## Story 8: Mock Interview
*   **As a** learner preparing for interviews,
*   **I want to** be interviewed on the lessons I have finished,
*   **So that** I find out what to revise before a real interview.

### Acceptance Criteria (Gherkin)
```gherkin
Scenario: Nothing finished yet
  Given a learner has not finished any lesson
  When they open the mock interview
  Then it is locked and says how to unlock it

Scenario: A full interview
  Given a learner has finished some lessons
  When they start an interview on a technology or path
  Then every question is about a lesson they finished
  And quick questions come first, then blanks, explanations and code
  And no answer or score is shown until the end
  And the result shows a score out of 100 and the lessons to revise
```

---

## Story 9: Progress and Spaced-Repetition Review
*   **As a** learner,
*   **I want to** see my progress and review lessons on schedule,
*   **So that** I retain what I've learned.

### Acceptance Criteria
```gherkin
Scenario: View progress summary
  Given a learner with completed lessons and attempts
  When they open the progress dashboard
  Then it shows lessons completed/total, completion %, accuracy %, active days, and streak

Scenario: Work the review queue
  Given a learner has lessons due for review today
  When they open the review queue
  Then due (and overdue) lessons are listed by due date
  And marking one "remembered" advances its review interval
  And marking one "forgot" resets its interval to the start
```

---

## Story 10: Contribute a Lesson
*   **As a** learner,
*   **I want to** submit a lesson for review,
*   **So that** I can help grow the curriculum.

### Acceptance Criteria
```gherkin
Scenario: Submit and review a contribution
  Given an authenticated user submits a Markdown lesson
  Then it appears in their submissions as "pending"
  When an admin approves it for a chosen framework
  Then a draft ContentItem is created from the contribution
  And the contribution is marked "approved"
  When an admin rejects a contribution instead
  Then it is marked "rejected" with optional feedback
```
