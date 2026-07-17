# pwa-push Specification

## Purpose
Defines Web Push notifications for Praxis924: per-device subscription storage, VAPID-signed
delivery via `pywebpush` (with a no-op dev fallback and automatic cleanup of expired
subscriptions), the trigger points that send pushes (new follower, unlocked achievement, and
a daily streak reminder), and the opt-in `/profile` toggle plus service-worker `push` /
`notificationclick` handling.
## Requirements
### Requirement: Push subscription storage
The system SHALL persist one `push_subscriptions` row per (user, browser subscription),
storing `endpoint`, `p256dh`, and `auth` keys, via `POST /api/v1/push/subscribe`, and SHALL
remove a subscription via `DELETE /api/v1/push/subscribe` or automatically when a delivery
attempt receives a `404`/`410` response from the push service.

#### Scenario: Subscribing stores a new row
- **GIVEN** an authenticated user grants notification permission and the frontend calls
  `pushManager.subscribe(...)`
- **WHEN** the resulting subscription is POSTed to `/api/v1/push/subscribe`
- **THEN** a `push_subscriptions` row is created for that user and endpoint

#### Scenario: Expired subscription is cleaned up on send failure
- **GIVEN** a stored subscription whose endpoint no longer accepts pushes
- **WHEN** the backend attempts delivery and receives a `410 Gone` response
- **THEN** the corresponding `push_subscriptions` row is deleted

### Requirement: VAPID-based push delivery with silent no-key fallback
The system SHALL deliver push messages via VAPID (`pywebpush`) using `VAPID_PUBLIC_KEY`/
`VAPID_PRIVATE_KEY`/`VAPID_SUBJECT` from configuration. When these are unset, push delivery
SHALL be skipped silently (logged, not raised) rather than failing the calling request —
matching the existing SMTP/LLM-provider dev-fallback pattern.

#### Scenario: Push send with keys configured
- **GIVEN** VAPID keys are configured
- **WHEN** `push_service.send_to_user(...)` is called for a user with at least one stored
  subscription
- **THEN** a push message is sent to every stored subscription for that user

#### Scenario: Push send with no keys configured
- **GIVEN** `VAPID_PUBLIC_KEY`/`VAPID_PRIVATE_KEY` are unset
- **WHEN** `push_service.send_to_user(...)` is called
- **THEN** no push is attempted, no exception propagates to the caller, and the event is logged

### Requirement: Push delivery on existing notification trigger points
The system SHALL call push delivery from the same trigger points that already create in-app
`Notification` rows: a new-follower event (`notify_follow`) and an achievement unlock
(`sync_achievements_and_notify`), so both delivery channels fire together.

#### Scenario: New follower triggers both an in-app notification and a push
- **GIVEN** user B follows user A, and user A has at least one push subscription
- **WHEN** the follow is processed
- **THEN** an in-app `Notification` row is created for user A AND a push message is sent to
  user A's subscriptions

### Requirement: Streak-reminder push
The system SHALL run a scheduled (DBOS-durable) check that sends a push notification to
learners whose current streak is at risk of lapsing (no qualifying activity yet today, with a
non-zero current streak), at most once per learner per day.

#### Scenario: At-risk streak triggers a reminder
- **GIVEN** a learner with a 5-day streak and no completed lesson/exercise activity yet today
- **WHEN** the scheduled streak-reminder check runs
- **THEN** a push notification is sent to that learner's subscriptions, and no duplicate
  reminder is sent again the same day

### Requirement: Service worker push display and click handling
The service worker (`public/sw.js`) SHALL display an incoming `push` event's payload
(title/body) via `registration.showNotification(...)`, and on `notificationclick` SHALL focus
an existing app window if one is open, or open a new one to the notification's target URL
otherwise.

#### Scenario: Push received while the app is closed
- **GIVEN** the app has no open window
- **WHEN** a push event is received
- **THEN** the service worker shows an OS notification with the delivered title/body

#### Scenario: Clicking a notification focuses or opens the app
- **GIVEN** a displayed push notification
- **WHEN** the user clicks it
- **THEN** an existing app window is focused if one is open at the target URL's origin,
  otherwise a new window is opened to that URL

