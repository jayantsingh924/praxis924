## ADDED Requirements

### Requirement: Global online-presence signal
The system SHALL track whether a user has any active messaging WebSocket connection (the
app is open somewhere), independent of which conversation they are viewing. Presence SHALL
be recorded in Redis when a user's messaging WebSocket connects and cleared when their last
messaging WebSocket disconnects, and SHALL carry a TTL that is refreshed while connected so
that a crashed worker or half-open socket self-heals to "offline" instead of showing the
user online forever. This signal is distinct from the existing per-conversation
"viewing this thread" room presence.

#### Scenario: User with an open app is online
- **WHEN** a user has at least one live messaging WebSocket connection on any worker
- **THEN** a presence lookup for that user returns "online"

#### Scenario: User with the app closed is offline
- **WHEN** a user's last messaging WebSocket has disconnected (clean close)
- **THEN** their presence entry is removed and a lookup returns "offline"

#### Scenario: Stale presence self-heals
- **WHEN** a worker crashes or a socket half-opens without a clean disconnect
- **THEN** the presence entry expires by TTL and a subsequent lookup returns "offline"
  rather than reporting the user online indefinitely

### Requirement: Direct messages push only to offline recipients
When a direct message is sent, the system SHALL, for every conversation participant other
than the sender, deliver a Web Push notification ONLY to those who are currently offline
(no active messaging WebSocket). A recipient who is online SHALL NOT receive a push, because
they already receive the live in-app delivery over the WebSocket. This applies identically
to 1-on-1 and group conversations. Push delivery SHALL occur only after the message is
persisted, and a failure to send a push SHALL NOT fail the send-message operation.

#### Scenario: Offline recipient gets a push
- **WHEN** a message is sent to a recipient who has no active messaging WebSocket and has at
  least one stored push subscription
- **THEN** a Web Push is sent to that recipient's subscription(s) via the existing push
  service

#### Scenario: Online recipient gets no push
- **WHEN** a message is sent to a recipient who has an active messaging WebSocket
- **THEN** no push is sent to that recipient; they receive the live WebSocket delivery only

#### Scenario: Group message pushes each offline member
- **WHEN** a message is sent to a group conversation with a mix of online and offline members
- **THEN** each offline member (other than the sender) is sent a push and each online member
  is not

#### Scenario: Push failure does not block the message
- **WHEN** sending a push to an offline recipient raises an error
- **THEN** the message remains persisted and delivered live to online participants, and the
  error is logged rather than propagated to the sender

### Requirement: Push delivery requires an existing subscription
The system SHALL send a DM push only to recipients who have opted into Web Push (i.e. have at
least one stored push subscription). A recipient who is offline but has no push subscription
SHALL NOT cause an error and SHALL simply receive no push.

#### Scenario: Offline recipient without a subscription
- **WHEN** a message is sent to an offline recipient who has never enabled push
- **THEN** no push is attempted for them and the send-message operation completes normally

### Requirement: Push burst debounce per recipient and conversation
The system SHALL debounce DM pushes so that multiple messages sent to the same offline
recipient in the same conversation within a short window produce at most one push during that
window. The debounce SHALL reset when the recipient comes back online or reads the
conversation, so a later message after they go offline again can push again.

#### Scenario: Rapid messages produce a single push
- **WHEN** several messages are sent to the same offline recipient in the same conversation
  within the debounce window
- **THEN** the recipient receives at most one push for that burst, not one per message

#### Scenario: Debounce resets after reconnect
- **WHEN** a debounced recipient comes back online (or reads the conversation) and later goes
  offline and receives a new message
- **THEN** a new push is allowed for the new message

### Requirement: DM push content and routing
A DM push notification SHALL identify the sender and include a short, length-capped preview
of the message content, and clicking it SHALL open or focus the relevant conversation. The
notification SHALL be delivered through the existing service-worker `push` and
`notificationclick` handlers.

#### Scenario: Notification shows sender and preview
- **WHEN** an offline recipient receives a DM push
- **THEN** the notification shows the sender's name and a truncated preview of the message

#### Scenario: Clicking opens the conversation
- **WHEN** the recipient taps the DM push notification
- **THEN** an existing app tab focused on the conversation is reused if present, otherwise the
  conversation is opened

### Requirement: DM push does not create a notification-center entry
Sending a DM push SHALL NOT create a general notification-center (bell) entry. Direct
messages remain surfaced only by the messaging surface (unread badge, live toast) and now,
when offline, by the Web Push — never by the general notifications list.

#### Scenario: No bell notification for a DM
- **WHEN** a DM push is sent to an offline recipient
- **THEN** no row is added to the general notifications center for that message

### Requirement: Presence-gating fails safe when presence is unknown
Because presence is best-effort Redis state, the system SHALL choose a defined behavior when
presence cannot be determined (e.g. Redis unavailable). It SHALL treat unknown presence as
"offline" so that a genuinely-away recipient is not silently missed, accepting that a
momentarily-online recipient may occasionally receive a redundant push alongside their live
delivery.

#### Scenario: Redis unavailable during send
- **WHEN** a message is sent while the presence store cannot be reached
- **THEN** recipients are treated as offline and pushed (subject to having subscriptions and
  the debounce), rather than skipping push entirely
