## Why

`add-pwa-support` made the app installable, but relies entirely on each browser's own,
inconsistent install surface: Chrome/Edge show a small address-bar icon a first-time visitor is
unlikely to notice, and once a user dismisses a native install banner, Chrome suppresses it for
a cooldown period before it can reappear. Once installed, the app also only launches to
`/dashboard` — there's no fast path into the two other high-frequency destinations (Lucy chat,
mock interview) without a full navigation. Both gaps reduce install adoption and post-install
convenience.

## What Changes

- Add a `shortcuts` array to `public/manifest.json` (Roadmap, Ask Lucy, Mock Interview) so a
  long-press (Android) or right-click (desktop) on the installed app's icon offers direct jump
  links into those routes.
- Capture the browser's `beforeinstallprompt` event in a new client hook/component and expose a
  visible, dismissible "Install Praxis924" banner on the dashboard, shown only when the event
  has fired (i.e. the browser has already determined the app is installable) and the user
  hasn't already dismissed it this session or already installed the app.
- Track a "dismissed" state in `localStorage` so a user who closes the banner isn't shown it
  again on every visit; re-show it after a cooldown (e.g. 14 days) rather than never again.

## Capabilities

### Modified Capabilities
- `pwa`: adds manifest shortcuts and an in-app custom install prompt UI on top of the existing
  manifest/service-worker/offline-fallback behavior from `add-pwa-support`.

## Impact

- Frontend only.
- Modified: `frontend/public/manifest.json` (adds `shortcuts`).
- New: a client component/hook capturing `beforeinstallprompt` and rendering the install
  banner (exact file TBD during implementation — likely
  `frontend/src/components/install-prompt-banner.tsx`), mounted from the dashboard.
- No backend/database changes.
- No breaking changes — purely additive UI; the banner never blocks any existing flow and the
  browser's own native install affordance keeps working regardless of this change.
