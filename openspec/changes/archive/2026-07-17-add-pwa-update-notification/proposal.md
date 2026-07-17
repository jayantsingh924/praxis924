## Why

The service worker added in `add-pwa-support` calls `skipWaiting()` unconditionally on
`install` and `clients.claim()` on `activate`, meaning a new deploy silently takes over
control of any already-open tab/installed-app window without telling the user. For most static
assets this is harmless (cache-first lookups just miss and refetch), but a learner mid-session
in an already-open tab gets no signal that a new version is available, and — for an installed,
long-lived standalone window a user rarely closes — could go a long time before naturally
picking up fixes. This change adds a visible "update available" prompt instead of silent,
unannounced takeover.

## What Changes

- Stop calling `self.skipWaiting()` unconditionally in `sw.js`'s `install` handler; instead wait
  for an explicit `SKIP_WAITING` message from the client.
- Add a client-side hook that listens for the service worker registration entering the
  `waiting` state (a new version is installed and ready) and surfaces a small "Update
  available — refresh" toast/banner.
- Clicking "Refresh" posts the `SKIP_WAITING` message to the waiting worker, then reloads the
  page once `controllerchange` fires.

## Capabilities

### Modified Capabilities
- `pwa`: the service worker's activation lifecycle changes from immediate/silent to
  user-acknowledged; adds a new client-side update-available notification.

## Impact

- Frontend only.
- Modified: `frontend/public/sw.js` (removes unconditional `skipWaiting()`, listens for a
  `SKIP_WAITING` message).
- New: a small client hook/component (e.g. `frontend/src/components/pwa-update-banner.tsx`)
  mounted alongside the existing `PwaRegister`.
- No backend/database changes.
- Behavior change only for users who already have the app open across a deploy — new installs
  and fresh page loads are unaffected (a fresh navigation always gets the latest activated
  worker).
