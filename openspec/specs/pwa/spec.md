# pwa Specification

## Purpose
Defines Praxis924's installable Progressive Web App surface: the web app manifest, the
hand-written service worker's caching boundary (API/uploads excluded, static assets
cache-first, navigations network-first with an offline fallback), cache versioning, and the
client-driven update-available notification flow.
## Requirements
### Requirement: Web app manifest for installability
The frontend SHALL serve a web app manifest at `/manifest.json` declaring `name`,
`short_name`, `start_url` (`/dashboard`), `scope` (`/`), `display: standalone`,
`theme_color`/`background_color`, and both standard (`purpose: any`) and maskable
(`purpose: maskable`) icons at 192×192 and 512×512, and SHALL link it from every page via
`<link rel="manifest">`.

#### Scenario: Manifest is discoverable and installable
- **GIVEN** a user visits the app in a Chromium-based browser
- **WHEN** the browser parses the page's linked manifest
- **THEN** it finds a valid `name`, icons at both required sizes, and `display: standalone`,
  making the app eligible for the browser's install prompt

### Requirement: Service worker excludes API and upload traffic
The service worker (`public/sw.js`) SHALL NOT intercept any GET request whose path starts with
`/api/v1/` or `/uploads/`, allowing the browser to handle these requests normally with no
caching layer in front of them.

#### Scenario: Progress/lesson/chat requests always hit the network
- **GIVEN** the service worker is active
- **WHEN** the page requests `/api/v1/progress/summary`, a lesson's content endpoint, or the
  Lucy chat SSE stream
- **THEN** the service worker's fetch handler returns without calling `respondWith`, so the
  request proceeds exactly as if no service worker were installed

### Requirement: Static build assets are cache-first
The service worker SHALL cache-first serve any GET request whose path starts with
`/_next/static/`: return a cached response immediately if present, otherwise fetch from the
network and store the response in the versioned cache for subsequent requests.

#### Scenario: Repeat visit serves static assets from cache
- **GIVEN** a `/_next/static/...` asset was previously fetched and cached
- **WHEN** the same asset is requested again
- **THEN** the service worker returns the cached response without a network round-trip

### Requirement: Page navigations are network-first with an offline fallback
The service worker SHALL attempt the network first for any navigation request (`request.mode
=== "navigate"`); if the fetch fails (no connectivity), it SHALL respond with the cached
`/offline.html` page instead of letting the request fail with a browser-native error page.

#### Scenario: Offline navigation shows the app's offline page
- **GIVEN** the device has no network connectivity
- **WHEN** the user navigates to any page in the installed app
- **THEN** the service worker's navigation fetch rejects and it responds with the cached
  `offline.html` page rather than the browser's default offline error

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

