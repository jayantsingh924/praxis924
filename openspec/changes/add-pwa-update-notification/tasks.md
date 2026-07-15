## 1. Service worker changes

- [x] 1.1 Remove the unconditional `self.skipWaiting()` call from `sw.js`'s `install` handler.
- [x] 1.2 Add a `message` event listener: `if (event.data?.type === "SKIP_WAITING")
      self.skipWaiting()`.
- [x] 1.3 Keep `clients.claim()` in the `activate` handler unchanged.

## 2. Client update detection + prompt

- [x] 2.1 Add `useSwUpdate` (`frontend/src/components/use-sw-update.ts`), a standalone hook
      (not folded into `PwaRegister`, to keep each hook single-purpose) that watches the
      registration for `updatefound` → tracks the installing worker's `statechange` until
      `installed`, and checks `navigator.serviceWorker.controller` is non-null (i.e. this isn't
      the first-ever install) before treating it as an available update — also covers the case
      where a worker was already `waiting` when the hook mounted.
- [x] 2.2 Add `PwaUpdateBanner` component (`frontend/src/components/pwa-update-banner.tsx`):
      renders when an update is detected; "Refresh" button posts `{ type: "SKIP_WAITING" }` to
      the waiting worker via `registration.waiting.postMessage(...)`.
- [x] 2.3 Listen for `navigator.serviceWorker.oncontrollerchange` and call
      `window.location.reload()` exactly once when it fires (guarded with a `reloaded` flag).

## 3. Verify

- [ ] 3.1 Deploy a trivial change (e.g. bump `CACHE_VERSION`), keep an old tab open, deploy
      again, confirm the update banner appears in the old tab without a manual reload. NOT yet
      verified in-browser this pass — no browser-automation tool available; the code was
      verified statically (typecheck + build passed) but the actual update-detection flow needs
      a human/browser session across two deploys.
- [ ] 3.2 Confirm clicking "Refresh" reloads the page and the new worker is now the active
      controller (DevTools → Application → Service Workers). NOT yet verified in-browser.
- [ ] 3.3 Confirm a first-time install (clear site data, fresh visit) shows no update banner.
      NOT yet verified in-browser.
