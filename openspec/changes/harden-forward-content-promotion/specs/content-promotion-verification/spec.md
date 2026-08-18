## ADDED Requirements

### Requirement: Pushing multiple lessons in one call updates each correctly and leaves all others untouched

`apply_push` SHALL, when given a selection of two or more lessons in the same scope, update every
selected lesson's entry in the pool JSON and MUST NOT alter any non-selected lesson's entry,
regardless of how many lessons are selected together.

#### Scenario: Two new lessons pushed together
- **WHEN** two lessons that exist only in the database (`db_ahead`) are both selected and pushed in one `apply_push` call
- **THEN** both lessons' entries appear in `lessons.json` (and their sections/exercises in the corresponding files), and a re-diff reports both `in_sync`

#### Scenario: A mix of new and regenerated lessons pushed together
- **WHEN** one selected lesson is new (`db_ahead`) and another selected lesson already exists in the pool but has changed content (`diverged`, explicitly selected after manual review)
- **THEN** the new lesson's entry is appended and the changed lesson's existing entry is replaced in place — neither becomes a duplicate, and both converge to `in_sync`

#### Scenario: A third, non-selected lesson is unaffected by a multi-lesson push
- **WHEN** a scope has three `db_ahead` lessons and only two are selected and pushed
- **THEN** the third lesson's state remains `db_ahead` after the push, and its content in the pool (absent, since it was never pushed) is unchanged

### Requirement: Research-generated content moves through the same push/pull path as standard content, without provenance surviving

A lesson generated with `use_research=true` SHALL push and pull through `apply_push`/`apply_pull`
exactly like a standard lesson for its prose, sections, and exercises. Its `LessonCitation` rows,
`use_research` flag, and research pack metadata SHALL NOT survive the round-trip — this is the
documented F2 limitation, not a defect of this requirement.

#### Scenario: A research-generated lesson's prose survives the round-trip
- **WHEN** a published, research-grounded lesson (live sections written by research-augmented generation) is pushed via `apply_push` and then pulled via `apply_pull` into a separate database
- **THEN** the imported lesson's section content is byte-identical to the original

#### Scenario: A research-generated lesson's provenance does not survive the round-trip
- **WHEN** the same lesson from the scenario above is inspected in the target database after pull
- **THEN** it has zero `LessonCitation` rows and `use_research` is not `True`, and `GET /admin/content/{id}/provenance` reports `mode: standard` (or `unknown`, if `ccss-v3-research-provenance` has since introduced that state) — never `research`

#### Scenario: A mixed batch of standard and research-generated lessons pushes without cross-contamination
- **WHEN** one selected lesson was generated with `use_research=true` and another with `use_research=false`, and both are pushed in the same `apply_push` call
- **THEN** both lessons' prose is present in the pool, neither lesson's pool entry contains any citation or research metadata key, and neither lesson's push affects the other's content

### Requirement: Repeated push and repeated pull of unchanged content are true no-ops

Pushing an already-`in_sync` lesson again SHALL produce byte-identical pool JSON files. Pulling an
already-`in_sync` lesson again SHALL leave the database lesson's content fields unchanged.

#### Scenario: Repeated push is byte-identical
- **WHEN** a lesson is pushed, and then pushed again with no intervening database change
- **THEN** every pool file written by the second push is byte-for-byte identical to the first push's output

#### Scenario: Repeated pull leaves content unchanged
- **WHEN** a lesson is pulled, and then pulled again with no intervening pool change
- **THEN** the lesson's sections and exercises are unchanged after the second pull, and a subsequent diff reports it `in_sync`

### Requirement: Malformed pool content fails with a coded, readable error instead of a raw traceback

`import_content_pool` SHALL catch structural errors while reading pool JSON (missing keys, invalid
JSON, unreadable files) and re-raise them with the offending file name and the missing/invalid key
identified. `ci_content_gate.py` SHALL catch this error, print the message, and exit non-zero — the
exit-code contract (non-zero on any invalid pool) is UNCHANGED; only the diagnosability of the
failure improves.

#### Scenario: A pool file with invalid JSON is rejected with a clear message
- **WHEN** `lessons.json` in a pool scope contains invalid JSON
- **THEN** `import_content_pool` raises an error naming `lessons.json` as the source of the failure, and `ci_content_gate.py` prints that message and exits non-zero

#### Scenario: A lesson entry missing a required key is rejected with a clear message
- **WHEN** a lesson object in `lessons.json` is missing its `slug` key
- **THEN** `import_content_pool` raises an error identifying the missing key and which path/lesson index it occurred in, rather than a bare `KeyError`

#### Scenario: A well-formed pool is completely unaffected
- **WHEN** a pool is well-formed (every existing passing fixture in `test_content_sync.py` and `test_import_export_p1.py`)
- **THEN** `import_content_pool` behaves exactly as before this change, with no change to counts, timing characteristics, or return value

### Requirement: A failed import commits nothing from that call

`import_content_pool` SHALL commit no row from a call's lessons if that call raises partway through
processing a pool directory — the failure MUST be all-or-nothing per call, never partially applied.

#### Scenario: An exception on the third lesson leaves the first two uncommitted
- **WHEN** a pool scope has three lessons and the third's data causes an exception during import
- **THEN** after the exception propagates and the session is closed, none of the three lessons' rows exist in the database (not even the first two, which were processed without error before the exception)

### Requirement: The forward promotion path has been exercised end-to-end at least once, not only through isolated unit tests

There SHALL exist a single test or script that performs, in order and against real (non-mocked)
implementations: local generation → push → inspection of the actual pool files changed → the CI
content gate → import into a **separate, fresh** database → assertion that the imported content
matches what was generated. It SHALL run at zero provider cost.

#### Scenario: The acceptance run passes against a throwaway scope
- **WHEN** the acceptance run is executed against a temporary technology/domain/framework/lesson (never the real `content_pool/`)
- **THEN** every stage succeeds in sequence, the CI content gate reports zero findings against the resulting pool, and the freshly-imported lesson's content matches the originally generated content exactly

#### Scenario: The acceptance run never touches the real content pool
- **WHEN** the acceptance run executes
- **THEN** no file under the repository's real `content_pool/` directory is created, modified, or deleted

### Requirement: Lesson identity is the slug within its framework; a slug change is a new identity, not an in-place rename

A change to a lesson's slug SHALL be treated as a new lesson (old slug absent from the database,
new slug present) for every purpose — sync state, push, and pull. No mechanism SHALL attempt to
detect or preserve identity across a slug change.

#### Scenario: A renamed lesson appears as delete-plus-create, not as an update
- **WHEN** a lesson's slug is changed in the database after it was already `in_sync` with the pool
- **THEN** the old slug's pool entry is reported `pool_ahead` and the new slug is reported `db_ahead` (or `unmanaged`, if its scope has no pool manifest) — never as a single "renamed" state

### Requirement: Sync never deletes content in either direction

Neither `apply_push` nor `apply_pull` SHALL remove a lesson entry that exists on the side not being
written to. A lesson deleted from the database SHALL remain in the pool until a human edits the
pool file directly; a lesson removed from the pool SHALL remain in the database until a human
deletes it directly.

#### Scenario: A database-deleted lesson remains in the pool after a push of other lessons
- **WHEN** a lesson is soft-deleted in the database after having been pushed, and a different lesson in the same scope is pushed afterward
- **THEN** the deleted lesson's entry remains present and unchanged in the pool JSON

#### Scenario: A pool-removed lesson remains in the database after a pull of other lessons
- **WHEN** a lesson's entry is manually removed from the pool JSON, and a different lesson in the same scope is pulled afterward
- **THEN** the removed lesson's database row remains present and unchanged
