## REMOVED Requirements

### Requirement: New-message notifications for absent recipients

**Reason**: Direct messages no longer create entries in the general notification
center. An unread DM is surfaced only by the messaging surface (per-conversation
unread count, the aggregate unread badge, and a live toast when connected). This
requirement — and its "a notification is created for an absent recipient" behavior —
is superseded by "Unread messages are surfaced by the messaging surface, not the
notification center" (added below).

**Migration**: No data migration required. `send_message` no longer calls
`notification_repository.create(type="new_message", …)`; any existing `new_message`
notification rows age out via the notification retention purge. Unread state is
derived from `conversation_participants.last_read_at` as before.

## ADDED Requirements

### Requirement: Unread messages are surfaced by the messaging surface, not the notification center

The system SHALL surface an unread direct message through the messaging surface
only — the conversation's unread count, the aggregate unread badge, and (when the
recipient is connected) a live delivery/toast — and SHALL NOT create an entry in the
general notification center for a direct message. A recipient who is actively viewing
a conversation SHALL NOT be re-signalled for messages they are already seeing live.

#### Scenario: Offline recipient sees unread, not a bell notification
- **GIVEN** a recipient who is not connected/viewing a conversation
- **WHEN** a message is sent to it
- **THEN** the conversation's unread count (and the aggregate badge) increases, and no entry is created in the general notification center

#### Scenario: Connected recipient sees it live
- **GIVEN** a recipient connected but not viewing that conversation
- **WHEN** a message arrives
- **THEN** a live toast is shown and the unread count updates, without creating a general-notification entry

#### Scenario: Actively-viewing recipient is not re-signalled
- **GIVEN** a recipient currently viewing the conversation
- **WHEN** a message arrives
- **THEN** it appears in the open thread and no toast or unread increment is raised for them

### Requirement: Conversation history loads lazily in bounded pages

The system SHALL load a bounded page of the most recent messages when a conversation
is opened and SHALL allow loading older messages via a cursor, so a long conversation
never loads its entire history at once.

#### Scenario: Open loads latest page
- **GIVEN** a conversation with many messages
- **WHEN** it is opened
- **THEN** only the most recent bounded page is loaded, newest at the bottom

#### Scenario: Load older on demand
- **GIVEN** an open conversation showing the latest page
- **WHEN** the user requests older messages (e.g. scrolls up)
- **THEN** the immediately older page is loaded using the oldest shown message as the cursor, without reloading the whole history
