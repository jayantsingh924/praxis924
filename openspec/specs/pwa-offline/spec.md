# pwa-offline Specification

## Purpose
Defines how exercise attempts submitted while offline are durably queued in IndexedDB and
replayed — via Background Sync where available and a foreground flush (on reconnect / tab
focus) everywhere else — without surfacing an error to the learner or queueing genuine
server-side (4xx/5xx) failures.
## Requirements
### Requirement: Offline exercise-attempt queueing
The frontend SHALL store an exercise-attempt payload in an IndexedDB queue, instead of
surfacing an error to the learner, whenever `POST /api/v1/exercises/{id}/attempt` fails due to
a network error (not a non-2xx server response) — treating the submission as pending rather
than failed.

#### Scenario: Submitting an exercise while offline queues instead of erroring
- **GIVEN** the device has no network connectivity
- **WHEN** a learner submits an mcq/fill_blank/calculation exercise answer
- **THEN** the attempt payload is stored in the local queue and the learner sees a "pending
  sync" indicator, not an error

#### Scenario: A real server error is not queued
- **GIVEN** the device is online
- **WHEN** a submission receives a non-2xx response from the server (e.g. exercise not found)
- **THEN** the error is surfaced to the learner immediately and the attempt is NOT added to the
  offline queue

### Requirement: Queued attempt replay on reconnect
The system SHALL replay queued exercise attempts via a Background Sync event
(`exercise-attempt-sync` tag) where the browser supports it, and via a foreground fallback
(flushing the queue on the `online` window event and on the page regaining focus) where it
does not, removing each attempt from the queue only after a successful server response.

#### Scenario: Background Sync replays a queued attempt
- **GIVEN** a Chromium browser queued an attempt while offline
- **WHEN** connectivity returns and the browser fires the registered sync event
- **THEN** the service worker POSTs the queued payload to
  `/api/v1/exercises/{id}/attempt` and removes it from the queue on success

#### Scenario: Foreground fallback replays a queued attempt
- **GIVEN** a browser without Background Sync support queued an attempt while offline
- **WHEN** the app is reopened (or regains focus) while online
- **THEN** the queued attempt is submitted and removed from the queue on success

### Requirement: Pending-sync indicator
The frontend SHALL display a count of not-yet-synced queued exercise attempts somewhere
visible in the exercise-practice UI whenever the queue is non-empty.

#### Scenario: Indicator reflects queue state
- **GIVEN** 2 exercise attempts are queued and not yet synced
- **WHEN** the learner views the exercise practice UI
- **THEN** a "2 pending sync" indicator is shown
- **WHEN** both attempts successfully sync
- **THEN** the indicator disappears

