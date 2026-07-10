## ADDED Requirements

### Requirement: Dataset deletion is blocked while indexing is in progress

The system SHALL let an admin delete a `DataSource` via `DELETE /admin/datasources/{datasource_id}`, cascading to its `ContentChunk` rows, but SHALL refuse the deletion with a `ValidationError` while that dataset's `status == indexing`.

#### Scenario: Delete blocked while indexing

- **GIVEN** a `DataSource` whose `status == indexing`
- **WHEN** the admin calls `DELETE /admin/datasources/{datasource_id}`
- **THEN** the system raises `ValidationError` and does not delete the dataset or its chunks

#### Scenario: Delete succeeds once indexing has finished or failed

- **GIVEN** a `DataSource` whose `status` is `pending`, `ready`, or `failed`
- **WHEN** the admin calls `DELETE /admin/datasources/{datasource_id}`
- **THEN** the dataset and its `ContentChunk` rows are removed
