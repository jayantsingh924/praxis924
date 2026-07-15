# Direct Messaging Specification

## Purpose
Learners who mutually follow each other can hold real-time 1-on-1 and group conversations. Messages are persisted in PostgreSQL and delivered live over a WebSocket channel (`/api/v1/messaging/ws`) backed by a Redis pub/sub backplane so events fan out across backend workers. The capability reuses the existing follow graph (permission), presence (`user_sessions`), and notification system (a `new_message` type). Typing indicators and presence are ephemeral (broadcast-only, never stored); unread counts and read receipts derive from a per-participant `last_read_at`. Implemented in `services/messaging_service.py`, `services/ws_manager.py`, `services/messaging_events.py`, `repositories/messaging_repository.py`, and `api/v1/messaging.py`.

## Requirements

### Requirement: Mutually-following users can hold 1-on-1 and group conversations
The system SHALL allow an authenticated user to start and participate in direct conversations — both 1-on-1 and group — and SHALL restrict starting a 1-on-1 conversation (and adding a member to a group) to users who **mutually follow** each other (each follows the other in the follow graph). A 1-on-1 conversation between the same two users SHALL be deduplicated (starting one that already exists returns the existing conversation rather than creating a duplicate).

#### Scenario: Start a 1-on-1 with a mutual follow
- **GIVEN** two users who follow each other
- **WHEN** one starts a 1-on-1 conversation with the other
- **THEN** a conversation is created (or the existing one is returned) and both are participants

#### Scenario: Cannot message a non-mutual follow
- **GIVEN** user A follows B but B does not follow A
- **WHEN** A tries to start a conversation with B
- **THEN** the system rejects it and no conversation is created

#### Scenario: Group conversation with multiple members
- **GIVEN** a creator who mutually follows each intended member
- **WHEN** they create a group conversation with those members
- **THEN** a group conversation is created with all of them as participants, and adding a member who is not a mutual follow of the actor is rejected

### Requirement: Messages are persisted and delivered in real time over WebSocket
The system SHALL persist every message (sender, conversation, content, timestamp) and SHALL deliver new messages to other connected participants in real time over a WebSocket connection, authenticated on connect. Message history SHALL remain retrievable via a request/response endpoint independent of the live connection.

#### Scenario: A sent message reaches connected participants live
- **GIVEN** two participants of a conversation, both connected
- **WHEN** one sends a message
- **THEN** the message is persisted and pushed to the other participant's connection without them re-requesting history

#### Scenario: History is available on load
- **GIVEN** a conversation with prior messages
- **WHEN** a participant opens it
- **THEN** the recent messages are returned via the history endpoint, oldest-to-newest, with a way to load older ones

#### Scenario: Unauthenticated WebSocket connection is refused
- **GIVEN** a WebSocket connection attempt with a missing or invalid token
- **WHEN** the connection is made
- **THEN** the server refuses/closes it before joining any conversation and delivers no messages

### Requirement: Real-time delivery works across multiple backend workers
The system SHALL deliver real-time events to participants regardless of which backend worker/instance each participant is connected to, by fanning events out through a shared pub/sub backplane. A message SHALL always be persisted even if live fan-out is unavailable, so no message is lost.

#### Scenario: Sender and recipient on different workers
- **GIVEN** two participants connected to two different backend workers
- **WHEN** one sends a message
- **THEN** the other still receives it live via the backplane

#### Scenario: Backplane unavailable
- **GIVEN** the pub/sub backplane is unreachable
- **WHEN** a message is sent
- **THEN** the message is still persisted (retrievable from history) and the failure does not crash the request

### Requirement: Unread counts and read receipts
The system SHALL track, per participant, which messages they have read (via a last-read marker) so that an unread count can be derived per conversation and in aggregate, and SHALL notify other participants when a participant has read up to a point ("seen").

#### Scenario: Unread count reflects new messages
- **GIVEN** a participant with a known last-read marker
- **WHEN** new messages arrive after that marker
- **THEN** the conversation's unread count for that participant increases accordingly, and the aggregate badge reflects the total

#### Scenario: Opening a conversation marks it read and signals the sender
- **GIVEN** a participant with unread messages in a conversation
- **WHEN** they open/view it
- **THEN** their last-read marker advances, the unread count drops to zero, and other participants receive a read ("seen") signal

### Requirement: Typing indicators and presence are ephemeral
The system SHALL broadcast typing indicators and online-presence changes to connected participants as ephemeral real-time events, and SHALL NOT persist typing or presence events as stored records.

#### Scenario: Typing indicator is shown then cleared
- **GIVEN** two connected participants
- **WHEN** one starts typing and then stops (or sends)
- **THEN** the other sees a typing indicator appear and then clear, and no typing event is written to the database

#### Scenario: Presence reflects online status
- **GIVEN** a conversation view
- **WHEN** a participant is currently online per the presence signal
- **THEN** the other participants see them indicated as online, using the existing presence source

### Requirement: New-message notifications for absent recipients
The system SHALL create a notification for a recipient when a new message arrives and that recipient is not currently viewing/connected to that conversation, reusing the existing notification mechanism, and SHALL NOT notify recipients who are actively viewing the conversation live.

#### Scenario: Offline recipient is notified
- **GIVEN** a recipient who is not connected to the conversation
- **WHEN** a message is sent to it
- **THEN** a new-message notification is created for that recipient

#### Scenario: Active recipient is not notified
- **GIVEN** a recipient currently viewing the conversation live
- **WHEN** a message arrives
- **THEN** no redundant notification is created for them (they received it in real time)
