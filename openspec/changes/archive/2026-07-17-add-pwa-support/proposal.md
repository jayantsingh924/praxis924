## Why

The frontend has already been made installable as a Progressive Web App (working-tree
changes, implemented directly in conversation rather than through the propose → apply →
archive flow). This change backfills the OpenSpec proposal/spec so the capability has a
spec-of-record and future PWA changes (push notifications, richer offline support) go through
the normal flow.

## What Changes

- Add a web app manifest (`public/manifest.json`) so the dashboard is installable
  ("Add to Home Screen" / desktop install prompt) with the existing brand icon rasterized into
  192×192 and 512×512 PNGs, plus maskable variants for Android's adaptive-icon mask crop.
- Add a hand-rolled service worker (`public/sw.js`, no third-party build plugin) that:
  - never intercepts `/api/v1/*` or `/uploads/*` — progress data, lesson content, and the Lucy
    chat SSE stream must always hit the network, since caching them risks serving stale data
    or leaking one account's cached response to another session on a shared device.
  - cache-first serves hashed `/_next/static/*` build assets.
  - network-first serves page navigations, falling back to a cached `public/offline.html` page
    when the network is unreachable.
- Register the service worker from a small client component (`PwaRegister`) mounted in the root
  layout.
- Wire manifest/theme-color/apple-touch-icon metadata into `app/layout.tsx` via Next's
  `Metadata`/`Viewport` exports.

## Capabilities

### New Capabilities
- `pwa`: web app manifest, installability, service-worker caching boundary (what is and isn't
  cached), and the offline fallback page.

## Impact

- Frontend only — no backend or database changes.
- New static files: `frontend/public/manifest.json`, `frontend/public/sw.js`,
  `frontend/public/offline.html`, `frontend/public/icon-192.png`, `frontend/public/icon-512.png`,
  `frontend/public/icon-192-maskable.png`, `frontend/public/icon-512-maskable.png`,
  `frontend/public/apple-touch-icon.png`.
- New component: `frontend/src/components/pwa-register.tsx`.
- Modified: `frontend/src/app/layout.tsx` (manifest/viewport/appleWebApp metadata, mounts
  `PwaRegister`).
- No new npm dependency shipped — `next-pwa` was evaluated and rejected (see `design.md`); the
  service worker is hand-written instead.
- No breaking changes to existing routes or APIs; purely additive.
