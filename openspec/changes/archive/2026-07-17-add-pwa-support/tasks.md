Note: the implementation already exists in the working tree (uncommitted). These tasks are
verification/commit steps, not net-new build work — see `design.md` Non-Goals.

## 1. Verify manifest and icons against spec

- [x] 1.1 Confirm `public/manifest.json` matches `specs/pwa/spec.md` (`start_url: /dashboard`,
      `scope: /`, `display: standalone`, `any` + `maskable` icons at 192/512) — matches
- [x] 1.2 Confirm `app/layout.tsx` links the manifest, sets `theme-color` via the `Viewport`
      export, and sets `apple-touch-icon` — matches; verified via `curl` against the built
      container that `/dashboard`'s `<head>` contains all three tags
- [x] 1.3 Confirm all 5 icon files (`icon-192.png`, `icon-512.png`, `icon-192-maskable.png`,
      `icon-512-maskable.png`, `apple-touch-icon.png`) serve 200 with `image/png` — verified via
      `curl` against the built container
- [x] 1.4 Visually confirm in Chrome DevTools → Application → Manifest → Icons that both
      standard and maskable variants render the brand monogram without load errors — confirmed
      by the user's own screenshot during this session

## 2. Verify service worker behavior against spec

- [x] 2.1 Confirm `sw.js`'s fetch handler returns early (no `respondWith`) for `/api/v1/*` and
      `/uploads/*` — matches
- [x] 2.2 Confirm `/_next/static/*` requests are served cache-first with a network fallback
      that populates the cache — matches
- [x] 2.3 Confirm navigation requests are network-first with `offline.html` as the catch
      fallback — matches
- [x] 2.4 Confirm `install`/`activate` precache `offline.html`, call `skipWaiting()` /
      `clients.claim()`, and delete non-current-version caches — matches
- [x] 2.5 Confirm the service worker registers and reaches "activated and running" — confirmed
      by the user's own DevTools screenshot; end-to-end install (standalone window launch) was
      also confirmed by the user locally
- [x] 2.6 Exercise the offline-fallback path in a real browser (DevTools → Network → Offline →
      navigate) — verified 2026-07-17 via headless Chromium (Playwright): with the SW active,
      `context.setOffline(true)` + navigate to `/roadmap` rendered the branded `offline.html`
      ("You're offline"), and going back online restored the real page.

## 3. Dependency hygiene

- [x] 3.1 Confirm `next-pwa` and the temporary `sharp` devDependency used for icon generation
      are both absent from `package.json`/`package-lock.json` (installed and removed during
      this session, not committed) — verified via `grep` against `package.json`

## 4. Flag open items to the user

- [x] 4.1 Placeholder icon (generic brand monogram, not a purpose-designed app icon) flagged —
      see `design.md` Open Questions
- [x] 4.2 No push notifications / offline write support built — flagged as a possible follow-up
      change, not part of this one

## 5. Commit and sync specs

- [x] 5.1 Commit the reviewed working-tree changes (manifest, service worker, offline page,
      icons, `pwa-register.tsx`, `layout.tsx` metadata) — committed on the git checkout on the
      `feat/pwa-branding-and-verification` branch, 2026-07-17.
- [x] 5.2 Run `/opsx:sync` (or `/opsx:archive`) to merge `specs/pwa/spec.md` into
      `openspec/specs/` and file this change into `openspec/changes/archive/`.
