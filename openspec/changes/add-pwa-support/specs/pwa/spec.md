## ADDED Requirements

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
(`CACHE_VERSION`) on install, call `skipWaiting()` on install and `clients.claim()` on
activate, and on activate SHALL delete any existing cache whose name does not match the
current `CACHE_VERSION`.

#### Scenario: Bumping the cache version clears stale caches
- **GIVEN** a previous service worker version left a cache under an old `CACHE_VERSION` name
- **WHEN** a new service worker version activates with a different `CACHE_VERSION`
- **THEN** the old cache is deleted during the `activate` event, leaving only the current
  version's cache
