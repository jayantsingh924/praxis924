# Content Pool Specification

## Purpose

The content pool lets Praxis924 serialize its curriculum to a portable, git-friendly folder — human-readable Markdown (reading) plus quiz YAML (practice), organized per technology and framework — and import such a folder back into the database. The format is intentionally DevPedia-compatible so curriculum can be shared, forked, reviewed, and grown across instances independently of any LLM. The application remains the producer/consumer: it exports published lessons and imports pool files back as immediately-visible published lessons.

## Requirements

### Requirement: Export published lessons to a DevPedia-compatible pool

The system SHALL serialize only **published** lessons into a `content_pool`-rooted folder of Markdown lesson files plus quiz YAML, grouped as `<tech-slug>/<framework-slug>/`, and SHALL skip frameworks and technologies that have no published lessons. Each lesson Markdown file SHALL carry a YAML front-matter block (`title`, `technology`, `framework`, `level`, `topic`, `order`, `summary`) followed by one `## ` heading per section, mapping the four DB section types to human headings (`main_explanation` → "Main Explanation", `practical_explanation` → "Practical Example", `key_principles` → "Key Principles", `summary` → "Summary"). The export SHALL also emit `technology.json`, `framework.json`, per-framework `README.md` lesson-index tables, a top-level pool `README.md`, and per-lesson quiz YAML under `quizzes/` for lessons that have exercises. `serialize_pool(db)` returns the `{relative_path: text}` map and `build_pool_zip(db)` packs those paths under `content_pool/` into a zip.

#### Scenario: Export skips unpublished content

- **GIVEN** a framework with only draft (unpublished) lessons and another framework with published lessons
- **WHEN** `serialize_pool(db)` (or `build_pool_zip(db)`) runs
- **THEN** the draft-only framework and its technology are omitted, while each published lesson is emitted as `NN-<slug>.md` with front-matter and `## ` section headings, and a `quizzes/NN-<slug>.yaml` is written only when the lesson has exercises

#### Scenario: Admin exports the pool as a zip download

- **GIVEN** an authenticated admin
- **WHEN** they call `GET /api/v1/admin/pool/export`
- **THEN** the response is an `application/zip` with `Content-Disposition: attachment; filename="content_pool.zip"` whose entries are rooted at `content_pool/`

### Requirement: Import a content pool back into the database

The system SHALL import a content-pool directory via `import_pool(db, root)`, reading each `<tech>/<framework>/NN-<slug>.md` lesson (parsing its front-matter and `## ` sections, deriving the lesson slug as the filename minus the leading `NN-` prefix) and its matching `quizzes/NN-<slug>.yaml`. Imported lessons SHALL be created with `status = published` and `generation_status = generated` so they appear in `/learn` immediately, and SHALL return per-run counts (`technologies`, `frameworks`, `lessons`, `exercises`, `skipped`). Unrecognized `## ` headings SHALL be aliased where possible (e.g. Concept/Overview/Introduction → `main_explanation`) or otherwise folded into `main_explanation` so no content is lost, and malformed front-matter or quiz YAML SHALL be tolerated rather than aborting the import.

#### Scenario: Admin imports a pool zip via upload

- **GIVEN** an authenticated admin with a `content_pool.zip`
- **WHEN** they `POST /api/v1/admin/pool/import` with the zip as multipart `file`
- **THEN** the zip is size-checked (rejected if empty, over `MAX_UPLOAD_BYTES`, not a valid zip, or expands beyond `MAX_UNCOMPRESSED_BYTES`), extracted to a temp dir, and imported from its `content_pool/` root (or the temp root if absent), returning `201` with the import counts

#### Scenario: On-disk pool scan and import

- **GIVEN** a `content_pool/` folder mounted into the backend
- **WHEN** an admin calls `GET /api/v1/admin/pool/scan`
- **THEN** the system reports per framework which lessons are new (slug not yet in the DB) vs already imported without importing, and `POST /api/v1/admin/pool/import-dir` imports that same on-disk folder

### Requirement: Idempotent import (existing lesson slugs skipped)

The system SHALL make `import_pool` idempotent: existing technologies and frameworks (matched by slug) SHALL be reused rather than recreated, and any lesson whose slug already exists in its framework SHALL be skipped (counted in `skipped`) and never duplicated.

#### Scenario: Re-importing the same pool creates no duplicates

- **GIVEN** a pool that has already been fully imported once
- **WHEN** `import_pool(db, root)` runs again on the same pool
- **THEN** no technologies, frameworks, or lessons are re-created, every already-present lesson is counted under `skipped`, and `lessons` created is zero

### Requirement: Content-pool CLI scripts (export / import / validate)

The system SHALL provide CLI entrypoints runnable inside the backend container: `python -m app.scripts.export_pool [out_dir]` writes `serialize_pool` output to disk (default `content_pool`); `python -m app.scripts.import_pool [root]` calls `import_pool` and prints the counts (default `content_pool`); and `python -m app.scripts.validate_pool [root]` checks every lesson Markdown and quiz YAML.

#### Scenario: Export then import via CLI

- **GIVEN** the backend container with a populated database
- **WHEN** an admin runs `python -m app.scripts.export_pool /app/content_pool` and later `python -m app.scripts.import_pool /app/content_pool`
- **THEN** the export writes all serialized files under the target directory and the import prints the returned stats dict

### Requirement: Pool validation for contribution/CI

The system SHALL provide `python -m app.scripts.validate_pool` that verifies every non-README lesson Markdown has front-matter containing the required keys (`title`, `technology`, `framework`, `level`, `order`), a valid `level` (`basic` | `intermediate` | `advanced`), and at least one `## ` section, and verifies every `quizzes/*.yaml` has an `exercises` list whose entries have a valid `type` (`mcq` | `fill_blank` | `calculation`), a non-empty `question`, and (for `mcq`) non-empty `options`. It SHALL exit non-zero when any file is malformed so it can gate a PR or CI check.

#### Scenario: Validation fails on a malformed lesson

- **GIVEN** a pool folder containing a lesson missing its `level` front-matter key or a quiz exercise with an invalid `type`
- **WHEN** `python -m app.scripts.validate_pool content_pool` runs
- **THEN** it prints an `[ERROR]` line for each offending file and exits with a non-zero status

### Requirement: Opt-in startup seeding via SEED_POOL_DIR

The system SHALL, at backend startup, import a content pool from the directory named in the `SEED_POOL_DIR` setting when that setting is non-empty and points to an existing directory. Seeding SHALL reuse the idempotent `import_pool` path (existing slugs skipped) and SHALL be best-effort: any failure is logged and rolled back without blocking startup. When `SEED_POOL_DIR` is empty (the default) no seeding occurs.

#### Scenario: Backend seeds lessons from SEED_POOL_DIR on boot

- **GIVEN** `SEED_POOL_DIR` set to a mounted pool path that exists
- **WHEN** the backend starts up
- **THEN** `import_pool` runs against that directory, new lessons are added as published + generated while already-present slugs are skipped, and a seeding failure is caught and logged rather than crashing startup
