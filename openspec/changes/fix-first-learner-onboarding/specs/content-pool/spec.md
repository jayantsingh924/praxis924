## ADDED Requirements

### Requirement: The pool carries the skill taxonomy and lesson skill tags
The canonical JSON v2 pool export (`export_content_pool`, content sync) SHALL write each technology's skill taxonomy as `<tech-slug>/skills.json`, listing skill slug, name, description, status and edges. It SHALL also add a `skills` list of skill slugs to each lesson and a `skill` slug (or null) to each exercise. `import_content_pool` SHALL create missing skill nodes and edges idempotently, matched by slug, and SHALL tag each imported lesson and exercise with its listed skills. A skill slug that is not in any taxonomy SHALL be reported in the import result under `unknown_skills` and SHALL NOT abort the import. Skill tags SHALL NOT be part of the lesson content hash.

#### Scenario: Round trip preserves tags
- **WHEN** a pool is exported from an instance where every published lesson is tagged, then imported into an empty database
- **THEN** the new instance has the same skill nodes and every imported lesson has the same skill tags

#### Scenario: Unknown skill slug
- **WHEN** a lesson in `lessons.json` lists `"skills": ["quantum-widgets"]` and no taxonomy defines it
- **THEN** the lesson is imported, `unknown_skills` contains `quantum-widgets`, and the import succeeds
