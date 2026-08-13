## ADDED Requirements

### Requirement: Research provenance survives a full pool round trip

Provenance SHALL survive export and re-import: a research-grounded lesson exported to the canonical
pool and imported into a **different, empty database** is still reported as research-grounded, with
its citations and its pack identity intact. Provenance MUST be reconstructable from the pool alone,
without access to the originating database.

#### Scenario: Round trip into a fresh database
- **WHEN** a lesson with `method = research` citations is exported, and the pool is imported into an
  empty database
- **THEN** the lesson's provenance reports `mode = research`
- **AND** its citations exist with their `source_name`, `snippet`, `score`, `composite_rank`,
  `method` and `order_index`
- **AND** the pack's pinned version, licence and trust tier are available
- **AND** the admin UI shows the research-grounded badge for it

#### Scenario: Chunk identity is not exported
- **WHEN** provenance is exported
- **THEN** no `chunk_id` or `data_source_id` is written to the pool
- **AND** citations imported into a fresh database have those columns NULL and still display,
  because `source_name` and `snippet` are denormalized on the citation

#### Scenario: The evidence corpus is not exported
- **WHEN** a scope is pushed
- **THEN** the pool contains citation references only, and no research pack chunk text beyond the
  snippets already stored on the citations

#### Scenario: Standard lessons are unaffected
- **WHEN** a lesson generated without research is exported and imported
- **THEN** it reports `mode = standard` and has no research citations

### Requirement: Provenance is verified separately and never silently dropped

Provenance SHALL be compared on both sides of a sync and reported as its own result. It MUST NOT be
included in the canonical content hash. A sync whose content verifies but whose provenance does not
MUST report the mismatch rather than presenting an unqualified success.

#### Scenario: Content hash is unchanged by this capability
- **WHEN** provenance is added to a scope's pool files
- **THEN** no lesson's canonical content hash changes
- **AND** no lesson's sync state changes from `in_sync` to `diverged` as a result

#### Scenario: Provenance mismatch is reported
- **WHEN** a pull or push completes and the pool's provenance differs from the database's
- **THEN** the result reports provenance as not verified and names the affected lessons
- **AND** the content-level result is still reported truthfully on its own terms

#### Scenario: Re-running research does not register as a content change
- **WHEN** research is re-run over a lesson whose sections and exercises are unchanged
- **THEN** the lesson's content hash is unchanged and its sync state stays `in_sync`
- **AND** the provenance comparison reports the difference

### Requirement: Absent provenance is reported as unknown, never as standard

The exported lesson SHALL record its research mode explicitly. A pool file written before this
capability carries no provenance, and that absence MUST be reported as **unknown** — not as
"generated without research", which is a claim about how the lesson was made.

#### Scenario: Importing a pre-v3 file
- **WHEN** a lesson is imported from a pool file with no provenance block
- **THEN** its research mode is recorded as unknown
- **AND** the provenance API reports `unknown`, not `standard`
- **AND** the admin UI states that grounding was not recorded, rather than describing the lesson as
  seed-generated

#### Scenario: A research run that retrieved nothing
- **WHEN** a lesson was generated with research active but no evidence was retrieved
- **THEN** its recorded mode distinguishes it from a lesson never offered research at all

#### Scenario: Schema versions interoperate
- **WHEN** a v3 pool file is read by a reader expecting v2
- **THEN** the unknown key is ignored and content still imports
- **AND** when a v2 file is read by a v3 reader, import succeeds with provenance unknown

### Requirement: Provenance import is idempotent and keyed by business identity

Importing provenance SHALL upsert by business key and MUST converge, so importing the same scope
repeatedly produces the same rows and importing changed citations replaces the previous set.

#### Scenario: Repeated import converges
- **WHEN** the same scope is imported twice with no intervening change
- **THEN** the citation rows are identical after the second import

#### Scenario: Changed citations converge on the pool's version
- **WHEN** a lesson's exported citations differ from those in the database and the scope is pulled
- **THEN** the database ends with exactly the pool's citations for that lesson

#### Scenario: Exercise identity is untouched
- **WHEN** provenance is imported
- **THEN** no exercise row is created, deleted or re-keyed, and `slot_key` values are unchanged
- **AND** `exercise_attempts` remain attached to their exercises

### Requirement: The publish-then-push rule is visible before a push

Any surface where a push is chosen SHALL indicate which selected lessons have unpublished AI
drafts. The canonical serializer reads live lesson content, so AI output held in an unpublished
draft is NOT exported, and an author must not be able to push believing that it is.

#### Scenario: A lesson with an open draft is marked
- **WHEN** an author views a scope for pushing and one of its lessons has an open AI draft
- **THEN** that lesson is marked as having unpublished changes that will not be exported

#### Scenario: Draft content is genuinely excluded
- **WHEN** a lesson has research-grounded content in an unpublished draft and the scope is pushed
- **THEN** the pool receives the live content, not the draft
- **AND** the live lesson's rows are unchanged by the push

### Requirement: Production-authored content is visibly temporary and can be promoted

Production SHALL remain unable to write canonical pool files. Content authored in production MUST be
visibly identified as existing only there, and there MUST be a way to move it into the canonical pool
via an authoring environment.

#### Scenario: Production drift is called out, not merely listed
- **WHEN** production has content that differs from the pool
- **THEN** the console states that this content exists only in production and that a pull will
  overwrite it

#### Scenario: Promotion produces a portable artefact
- **WHEN** an admin promotes production-authored content
- **THEN** they receive the canonical serialization as an artefact that can be committed from an
  authoring environment
- **AND** no pool file is written on the production host

#### Scenario: Push stays blocked in production
- **WHEN** a push is attempted in a non-authoring environment
- **THEN** it is refused, and the refusal explains that the canonical pool is written from an
  authoring environment only

### Requirement: The lossy Markdown pool path is quarantined

The ADR-0005 Markdown export/import path SHALL NOT remain reachable as a routine action once it is
shown to have no dependants, because its importer creates exercises without `slot_key` — which the
exercise-identity contract treats as admin-authored and exempt from regeneration — and discards
section review scores.

#### Scenario: Dependants are established before removal
- **WHEN** the quarantine is applied
- **THEN** it has first been shown that nothing other than the admin buttons and the seed wiring
  calls the Markdown import/export

#### Scenario: The routine path is gone
- **WHEN** an admin uses the console
- **THEN** no routine action imports or exports the Markdown pool format

#### Scenario: Seeding cannot silently do nothing
- **WHEN** a content-pool seed directory is configured
- **THEN** either the faithful importer is used, or the configuration is refused with an explanation
- **AND** a configured seed never reports success while importing zero lessons from a pool it cannot
  read
