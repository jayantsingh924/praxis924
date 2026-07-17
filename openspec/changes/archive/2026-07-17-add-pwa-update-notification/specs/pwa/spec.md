## MODIFIED Requirements

### Requirement: Service worker cache versioning
The service worker SHALL precache `/offline.html` under a single versioned cache name
(`CACHE_VERSION`) on install, and on activate SHALL delete any existing cache whose name does
not match the current `CACHE_VERSION`. The service worker SHALL NOT call `skipWaiting()`
automatically on install; it SHALL instead remain in the `waiting` state until it receives a
`SKIP_WAITING` message from a client, at which point it calls `self.skipWaiting()`. On
activate it SHALL still call `clients.claim()` so the newly-activated worker takes over
control immediately once activation does occur.

#### Scenario: New version waits for explicit activation
- **GIVEN** a new service worker version has finished installing while an old version is still
  controlling open clients
- **WHEN** no client has sent a `SKIP_WAITING` message
- **THEN** the new worker remains in the `waiting` state and the old worker keeps controlling
  already-open pages

#### Scenario: Client-triggered activation
- **GIVEN** a new service worker is in the `waiting` state
- **WHEN** a client posts a `SKIP_WAITING` message to it
- **THEN** the waiting worker calls `skipWaiting()`, activates, deletes non-current-version
  caches, and takes control of open clients via `clients.claim()`

#### Scenario: Bumping the cache version clears stale caches
- **GIVEN** a previous service worker version left a cache under an old `CACHE_VERSION` name
- **WHEN** a new service worker version activates with a different `CACHE_VERSION`
- **THEN** the old cache is deleted during the `activate` event, leaving only the current
  version's cache

## ADDED Requirements

### Requirement: Update-available notification
The frontend SHALL detect when the service worker registration has a worker in the `waiting`
state (a new version is ready) and SHALL render a dismissible "Update available" prompt;
accepting the prompt SHALL post a `SKIP_WAITING` message to the waiting worker and reload the
page once the registration's `controllerchange` event fires.

#### Scenario: User accepts an available update
- **GIVEN** the update-available prompt is shown
- **WHEN** the user clicks "Refresh"
- **THEN** the waiting worker is told to skip waiting, becomes the active controller, and the
  page reloads to run under the new version

#### Scenario: No prompt on first install
- **GIVEN** a client has no previously-active service worker (first-ever install)
- **WHEN** the service worker finishes installing and activates
- **THEN** no update-available prompt is shown, since there is no prior version being replaced
