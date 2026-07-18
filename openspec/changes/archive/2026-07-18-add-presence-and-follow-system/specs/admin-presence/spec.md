## ADDED Requirements

### Requirement: Bulk online status in admin user list
The admin user list endpoint SHALL report each returned user's online/offline status,
derived from that user's most recent active `UserSession` heartbeat, using the same
online-window definition as the existing per-user activity endpoint.

#### Scenario: User with a recent heartbeat is online
- **WHEN** an admin requests the user list and a user has an active session
  (`ended_at IS NULL`) whose `last_seen_at` is within the online window
- **THEN** that user's list entry has `is_online: true`

#### Scenario: User with a stale or no session is offline
- **WHEN** an admin requests the user list and a user has no active session, or their
  active session's `last_seen_at` is older than the online window
- **THEN** that user's list entry has `is_online: false`

### Requirement: Filter user list to online-only
The admin user list endpoint SHALL accept an optional `is_online` filter that restricts
results to users matching that online status, composable with the existing `q`, `role`,
and `is_active` filters.

#### Scenario: Admin filters to online users only
- **WHEN** an admin requests the user list with `is_online=true`
- **THEN** only users currently online are returned, still respecting pagination and any
  other filters supplied

### Requirement: Admin UI shows online status
The admin user management page SHALL display an online/offline indicator per user row and
SHALL provide a control to filter the table to online users only.

#### Scenario: Admin views the user table
- **WHEN** an admin opens the user management page
- **THEN** each row shows an online or offline badge consistent with the backend's
  `is_online` field, and toggling the "online only" control refetches the list filtered
  accordingly
