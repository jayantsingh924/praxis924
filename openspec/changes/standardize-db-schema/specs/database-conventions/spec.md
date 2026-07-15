## ADDED Requirements

### Requirement: Consistent primary keys and timestamps via shared mixins
Every persistent model SHALL use a UUID primary key named `id` defaulting to a generated UUID, and models that record creation/update time SHALL expose `created_at` and `updated_at` columns. These columns SHALL be provided by shared mixins rather than re-declared per model, so the definition is identical everywhere.

#### Scenario: A new model reuses the shared mixins
- **GIVEN** a developer adds a new persistent model
- **WHEN** the model is defined
- **THEN** its `id`, `created_at`, and `updated_at` columns come from the shared mixins and match every other model's definition, with no copy-pasted column boilerplate

### Requirement: Timestamps are timezone-aware with database-side defaults
All timestamp columns SHALL be stored as timezone-aware (`timestamptz`) values, SHALL default via the database (`func.now()`) rather than a Python-side naive `datetime.utcnow` call, and `updated_at` SHALL update on row modification.

#### Scenario: A row inserted outside the ORM still gets a timestamp
- **GIVEN** a timestamp column with a database-side default
- **WHEN** a row is inserted without explicitly setting that column
- **THEN** the database populates it with a timezone-aware current time

#### Scenario: Existing timestamps are preserved as UTC
- **GIVEN** timestamp columns that previously held naive UTC values
- **WHEN** the columns are migrated to timezone-aware storage
- **THEN** the existing values are interpreted as UTC with no data loss

### Requirement: Enum fields are stored as validated strings
Enumerable fields SHALL be stored as string columns and validated at the application layer (Pydantic schemas / service logic) against the canonical enum defined in code, rather than as native database enum types. Adding a new allowed value SHALL NOT require a database migration.

#### Scenario: An invalid enum value is rejected by the application
- **GIVEN** an enum field stored as a string
- **WHEN** a value outside the canonical set is submitted
- **THEN** the application layer rejects it, even though the database column itself accepts any string

#### Scenario: Adding a new allowed value needs no migration
- **GIVEN** an enum field stored as a validated string
- **WHEN** a new allowed value is introduced in code
- **THEN** no database migration is required for the column to accept it

### Requirement: Schemaless payloads use the JSONB-variant pattern
Columns holding genuinely schemaless structured data SHALL use the `JSON().with_variant(JSONB, "postgresql")` pattern (JSONB on PostgreSQL, JSON elsewhere) rather than a `Text` column holding a manually serialized JSON string.

#### Scenario: A structured payload column is queryable as JSON
- **GIVEN** a column that stores structured, schemaless data
- **WHEN** it is defined
- **THEN** it uses the JSON/JSONB variant type, not a `Text` column with `json.dumps`

### Requirement: Foreign keys carry explicit delete rules and are indexed when queried
Every foreign key SHALL declare an explicit `ondelete` rule appropriate to the relationship (cascade for owned children, set-null for references whose target may be deleted while the row must survive), and foreign-key columns that are filtered or joined on SHALL be indexed.

#### Scenario: Deleting a parent applies the declared rule
- **GIVEN** a foreign key with an explicit `ondelete` rule
- **WHEN** the referenced parent row is deleted
- **THEN** the child rows are cascaded or set-null according to that rule, never left as dangling references

#### Scenario: A queried foreign key is indexed
- **GIVEN** a foreign-key column used to filter or join (e.g. listing a user's rows)
- **WHEN** the model is defined
- **THEN** that column carries an index

### Requirement: Consistent naming across tables and relationships
Table names SHALL be plural, and a foreign key to the same target SHALL use the same column name across models (e.g. a reference to a lesson is `lesson_id` everywhere, not `content_id` in some tables and `lesson_id` in others).

#### Scenario: The same relationship uses one name everywhere
- **GIVEN** multiple models referencing the same target table
- **WHEN** they declare the foreign key
- **THEN** they use the same column name for it across all models

### Requirement: The database design document matches the live schema
The database design documentation SHALL reflect the current schema — every table and column, the true migration head, and a current relationship diagram — and SHALL document these conventions so future models follow them.

#### Scenario: A newly added column appears in the doc
- **GIVEN** a schema change that adds a table or column
- **WHEN** the change is completed
- **THEN** the database design document is updated to include it, and the documented migration head matches the latest migration
