# Lucy Data Rights (Self-Service Export & Delete) Specification

## Purpose
Learners can exercise GDPR-style data rights over their own Lucy (AI Teacher chat) data without admin intervention: export everything Lucy holds about them as a downloadable JSON document, or permanently delete it — independent of their user account. Both operations require authentication and are scoped strictly to the calling learner, covering their `chat_sessions`, `chat_messages`, and `chat_audit_log` rows. The logic lives in `lucy_service.export_lucy_data`/`delete_lucy_data` over the chat repositories, and is documented separately from the base `chat` capability's session/message plumbing.

## Requirements

### Requirement: Export own Lucy chat data
The system SHALL let an authenticated learner export all of their own Lucy data — chat sessions, messages, and audit log entries — as a downloadable JSON document via a dedicated endpoint, scoped strictly to that caller's data.

#### Scenario: Learner exports their data
- **GIVEN** an authenticated learner with one or more Lucy chat sessions
- **WHEN** they request their Lucy data export
- **THEN** the response contains all of their `chat_sessions`, `chat_messages`, and `chat_audit_log` rows, and no other learner's data

#### Scenario: Learner with no Lucy history exports successfully
- **GIVEN** an authenticated learner who has never used Lucy
- **WHEN** they request their Lucy data export
- **THEN** the response succeeds and contains empty collections rather than an error

### Requirement: Delete own Lucy chat data
The system SHALL let an authenticated learner permanently delete all of their own Lucy data — chat sessions, messages, and audit log entries — via a dedicated endpoint, independent of deleting their user account.

#### Scenario: Learner deletes their Lucy data
- **GIVEN** an authenticated learner with existing Lucy chat sessions and audit log entries
- **WHEN** they request deletion of their Lucy data
- **THEN** all of their `chat_sessions` (and cascading `chat_messages`) and `chat_audit_log` rows are permanently removed, and their user account and non-Lucy data remain intact

#### Scenario: Deletion does not affect other learners
- **GIVEN** multiple learners with Lucy chat history
- **WHEN** one learner deletes their Lucy data
- **THEN** other learners' sessions, messages, and audit log entries are unaffected

### Requirement: Data-rights endpoints are self-service and scoped to the caller
The system SHALL require authentication for both export and delete operations, SHALL scope both strictly to the authenticated caller's own data, and SHALL NOT provide an admin-initiated bulk export/delete for other learners' Lucy data as part of this capability.

#### Scenario: Unauthenticated request is rejected
- **GIVEN** a request to export or delete Lucy data with no valid authentication
- **WHEN** the request is made
- **THEN** the system rejects it and performs no export or deletion
