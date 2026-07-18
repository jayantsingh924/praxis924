# notifications Specification

## Purpose
TBD - created by archiving change separate-notifications-and-messages. Update Purpose after archive.
## Requirements
### Requirement: General notification center, separate from messages
The system SHALL provide an in-app notification center for general events (e.g. new follower, achievement unlocked, course completion, admin alerts) using a flat `type` + JSONB `payload` shape, and SHALL NOT include direct-message events in this center — an unread direct message is surfaced through the messaging surface's own unread count and live delivery, not as a general notification.

#### Scenario: A general event creates a notification
- **GIVEN** an event such as a new follower
- **WHEN** it occurs for a user
- **THEN** a notification of the appropriate `type` is created for that user and appears in their notification center

#### Scenario: A direct message does not create a general notification
- **GIVEN** a learner sends a direct message to another learner
- **WHEN** the message is delivered
- **THEN** no entry is created in the recipient's general notification center; the message is reflected only in the messaging surface (conversation/aggregate unread count and, if connected, a live toast)

### Requirement: Notification on new follower
The system SHALL create a notification for a learner when another learner follows them,
reusing the existing follow action — no separate trigger or duplicate follow record is
introduced. Unfollowing SHALL NOT create a notification.

#### Scenario: Learner A follows Learner B
- **WHEN** Learner A calls the existing follow endpoint for Learner B
- **THEN** a notification of type `follow` is created for Learner B referencing Learner A
  as the actor, in addition to the existing follow relationship and achievement sync

#### Scenario: Unfollow does not notify
- **WHEN** Learner A unfollows Learner B
- **THEN** no notification is created

### Requirement: Paginated retrieval with load-more
The system SHALL return the most recent notifications in pages (a bounded default page size) and SHALL allow fetching older notifications via a cursor, so the notification center scales as the number of notifications grows.

#### Scenario: Latest page then load more
- **GIVEN** a user with more notifications than one page
- **WHEN** they open the notification center
- **THEN** the most recent page is returned along with the unread count and a cursor, and requesting the next page returns the immediately older notifications without duplicates

### Requirement: Notifications are clearable per item and in bulk
The system SHALL let a user dismiss/delete an individual notification and clear all of their notifications, in addition to marking them read, scoped strictly to that user's own notifications.

#### Scenario: Dismiss one notification
- **GIVEN** a user viewing their notifications
- **WHEN** they dismiss a single notification
- **THEN** that notification is removed from their center and no longer returned, and other users' notifications are unaffected

#### Scenario: Clear all
- **GIVEN** a user with several notifications
- **WHEN** they clear all
- **THEN** all of their notifications are removed and the unread count becomes zero

### Requirement: Read tracking and unread count
The system SHALL track which notifications a user has read and expose an unread count, and SHALL mark notifications read on an explicit action (open/click or mark-all-read).

#### Scenario: Unread count reflects reads
- **GIVEN** a user with unread notifications
- **WHEN** they mark them read (individually or all)
- **THEN** the unread count decreases accordingly

### Requirement: Retention keeps the store bounded
The system SHALL periodically purge notifications that are both read and older than a configured retention window, and SHALL NEVER auto-delete unread notifications, so the notification table stays bounded over time.

#### Scenario: Old read notifications are purged
- **GIVEN** read notifications older than the retention window and unread notifications of any age
- **WHEN** the retention purge runs
- **THEN** the old read notifications are deleted and the unread ones are retained

### Requirement: Type-driven, extensible rendering
The system SHALL render each notification based on its `type` with structured fields (including the resolved actor name/avatar when applicable), such that introducing a new notification kind requires no database schema change.

#### Scenario: A new notification type renders without a migration
- **GIVEN** a new notification `type` with a payload
- **WHEN** it is displayed
- **THEN** it renders via its type's presentation without requiring any change to the notification table schema, and an unknown type still renders a safe generic fallback

