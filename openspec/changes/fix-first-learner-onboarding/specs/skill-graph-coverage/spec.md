## ADDED Requirements

### Requirement: Every published track has a canonical skill taxonomy
Each technology offered in onboarding SHALL have a canonical skill taxonomy of global skill nodes (`framework_id IS NULL`). The taxonomy SHALL cover that technology's published paths and SHALL be named in the vocabulary JDs and syllabi use. For example, Python requires at least Python fundamentals, OOP, error handling, file I/O, modules/packages, REST API development, relational databases/SQL, ORM, authentication, testing, and GenAI/LLM basics. The taxonomy SHALL be authored as data (a seed file), approved by the product owner, and seeded idempotently.

#### Scenario: Seed is idempotent
- **WHEN** the taxonomy seed runs twice
- **THEN** the second run creates no new skill nodes or edges

#### Scenario: JD vocabulary maps
- **WHEN** a JD asks for "strong Python fundamentals, REST API development with FastAPI, PostgreSQL, pytest"
- **THEN** each of those four requirements maps to a skill node that has at least one published lesson

### Requirement: Every published lesson is tagged to at least one skill
Every published lesson of an onboarding-eligible technology SHALL be tagged to at least one canonical skill. Publishing a lesson without a tag SHALL be blocked, or SHALL surface the lesson in the admin Content Gaps view as "untagged".

#### Scenario: Coverage after seeding
- **WHEN** the taxonomy seed and tagging have run on the current content
- **THEN** 100% of published lessons in onboarding-eligible technologies have at least one skill tag

#### Scenario: Untagged lesson is visible to admins
- **WHEN** an admin publishes a lesson with no skill tag
- **THEN** the lesson appears in Content Gaps as untagged

### Requirement: Skill coverage is gated in CI and reported at startup
`ci_content_gate.py` SHALL fail when any published lesson of an onboarding-eligible technology is untagged. It SHALL also fail when any skill offered by a track's taxonomy has zero published lessons and is not explicitly marked `planned`. The backend SHALL log a single coverage summary at startup: skills, tagged lessons and untagged lessons per technology.

#### Scenario: CI catches an untagged lesson
- **WHEN** a pool change adds a published Python lesson without a skill tag
- **THEN** the content gate exits non-zero and names the lesson

### Requirement: Mapping regression suite for representative goals
The repository SHALL contain fixture goals that run in the test suite against the seeded taxonomy and sample pool:
- one Python backend JD
- one fresher Python technology goal
- one JavaScript technology goal
- one certification syllabus

For each, at least 70% of extracted requirements SHALL map to skills, and the path SHALL have at least 5 actions. The JD and syllabus goals SHALL use recorded LLM extractions so the tests are deterministic.

#### Scenario: Python backend JD fixture
- **WHEN** the recorded extraction of the audit JD is planned
- **THEN** at least 7 of its 9 requirements map, and the path has at least 5 lesson actions
