# Progressive Web App (PWA)

The frontend is installable — "Add to Home Screen" on Android/desktop, launches in a
standalone window (no browser chrome), shows a branded offline page instead of the browser's
default error when there's no connectivity, queues exercise answers submitted while offline,
prompts before silently updating an open tab, and can send Web Push notifications (new
follower, achievement unlocked, streak reminder). This document covers what shipped, how it's
built, and why — for the full formal spec/decision record of each piece see the linked
OpenSpec changes (none archived into `openspec/specs/` yet).

---

## What's shipped

### Core installability (`openspec/changes/add-pwa-support/`)
- **Web app manifest** (`frontend/public/manifest.json`) — name, icons, `display: standalone`,
  `start_url: /dashboard`, theme colors, plus `shortcuts` (Roadmap/Ask Lucy/Mock Interview —
  see below).
- **Icons** — the existing brand monogram (`frontend/src/app/icon.svg`) rasterized into
  `icon-192.png`, `icon-512.png`, plus `-maskable` variants (padded ~25% so Android's
  adaptive-icon mask doesn't clip the glyph) and `apple-touch-icon.png`.
- **Service worker** (`frontend/public/sw.js`) — hand-written, no third-party build plugin.
- **Offline fallback page** (`frontend/public/offline.html`) — shown on failed navigation
  when there's no network.
- **Registration** (`frontend/src/components/pwa-register.tsx`) — a `"use client"` component
  mounted in `app/layout.tsx` that calls `navigator.serviceWorker.register("/sw.js")` on mount.
- **Metadata wiring** (`app/layout.tsx`) — `manifest` link, `theme-color` viewport, and
  `appleWebApp`/apple-touch-icon via Next's `Metadata`/`Viewport` exports.

### Install experience (`openspec/changes/improve-pwa-install-experience/`)
- Manifest `shortcuts` for Roadmap, Ask Lucy, and Mock Interview (long-press/right-click the
  installed icon).
- A custom "Install Praxis924" banner (`install-prompt-banner.tsx` + `use-install-prompt.ts`)
  that captures `beforeinstallprompt`, shown on the dashboard, with a 14-day dismiss cooldown
  stored in `localStorage`.

### Update lifecycle (`openspec/changes/add-pwa-update-notification/`)
- The service worker no longer calls `skipWaiting()` on install — a new version sits in the
  `waiting` state until the page tells it to take over.
- `use-sw-update.ts` detects a waiting worker; `pwa-update-banner.tsx` (mounted in the root
  layout) shows "A new version of Praxis924 is available — Refresh", which posts
  `{ type: "SKIP_WAITING" }` and reloads once the new worker takes control.

### Offline exercise-attempt queue (`openspec/changes/add-pwa-offline-write-queue/`)
- `offline-queue.ts` — an IndexedDB-backed queue. When `POST /exercises/{id}/attempt` fails
  with no server `response` (a real network failure, not a 4xx/5xx), the attempt is queued
  instead of erroring out.
- Replay: Background Sync (`sw.js`'s `sync` handler, tag `exercise-attempt-sync`) where
  supported, plus a foreground fallback (`offline-queue-sync.tsx`, mounted in the root layout)
  that flushes on the `online` event and on regaining tab focus — the reliable path everywhere,
  since it goes through the real `apiClient` and its token-refresh interceptor.
- A small "N pending sync" pill renders (fixed top-right) whenever the queue is non-empty.
- Deliberately **out of scope**: the AI-graded coding challenge isn't queued — it needs a live
  LLM grading call and can't be meaningfully answered offline.

### Web Push notifications (`openspec/changes/add-pwa-push-notifications/`)
- Backend: `push_subscriptions` table (one row per browser/device), `VAPID_*` settings,
  `push_service.send_to_user()` (via `pywebpush`) — silently logs instead of sending when
  `VAPID_PRIVATE_KEY` is unset, same dev-fallback pattern as SMTP/LLM providers. Deletes a
  subscription automatically on a `404`/`410` (expired) response.
  `GET/POST/DELETE /api/v1/push/*` endpoints for the VAPID public key and subscribe/unsubscribe.
- Piggybacks on **existing** notification trigger points rather than inventing new ones:
  `notification_service.notify_follow` and `achievement_service.sync_achievements_and_notify`
  each now also call `push_service.send_to_user`.
- A new daily `@DBOS.scheduled("0 18 * * *")` job (`streak_reminder_workflow.py`) pushes a
  reminder to learners who were active yesterday but haven't done anything yet today —
  `progress_repository.list_users_with_streak_at_risk` finds them without scanning every
  learner's full history.
- Frontend: `push-service.ts` (subscribe/unsubscribe API calls), `PushNotificationToggle` on
  `/profile` (renders nothing if the browser lacks Push API support or the server has no VAPID
  key configured — avoids a dead toggle), and `push`/`notificationclick` handlers in `sw.js`
  (shows the notification; on click, focuses an existing tab at the target URL or opens a new
  one).
- **Not yet done:** no real VAPID keypair has been generated — until `VAPID_PUBLIC_KEY`/
  `VAPID_PRIVATE_KEY` are set in `.env`, push delivery no-ops (logged only) and the profile
  toggle stays hidden.

## How the service worker's caching works

The core design decision: **the service worker must never risk serving stale or cross-session
data.** Concretely:

| Path pattern | Strategy | Why |
|---|---|---|
| `/api/v1/*`, `/uploads/*` | **Not intercepted at all** — `fetch` handler returns early, browser handles normally | Progress data, lesson content, and the Lucy chat SSE stream are per-session and frequently changing; caching them risks stale reads or leaking one account's response to another session on a shared device |
| `/_next/static/*` | Cache-first | Content-hashed, immutable build output — a new deploy produces new filenames, so aggressive caching is safe |
| Page navigations (`request.mode === "navigate"`) | Network-first, falls back to cached `offline.html` on fetch failure | Dashboard/lesson content must reflect the latest server-rendered data; the only fallback is a static offline message, never a stale cached page |

Cache versioning: everything cached lives under one `CACHE_VERSION` string. On `activate`, any
cache whose name doesn't match the current version is deleted — the manual equivalent of what
a tool like Workbox automates. Since `add-pwa-update-notification`, activation itself waits for
an explicit `SKIP_WAITING` message from the page rather than happening automatically on install
(see above).

## Why hand-rolled instead of `next-pwa`

`next-pwa` was installed and evaluated first (the "fast path" most Next.js PWA guides
recommend). `npm audit` flagged its `workbox-build` dependency chain (via
`rollup-plugin-terser` → `serialize-javascript`) with a **high-severity RCE advisory**, and the
package has had no meaningful release in years. Given this repo's stance on not introducing
vulnerabilities, it was uninstalled in favor of the hand-written `sw.js` — no third-party
build-time plugin, full control over the caching boundary. Trade-off: no automatic precache
manifest generation or Workbox's richer strategy library, which is fine given how narrow the
actual caching need is (static assets, one offline page, and now the offline-queue/push
handlers, all straightforward `fetch`/`sync`/`push` event listeners).

## Icon generation

Icons were generated once from the existing brand SVG using a **temporary** `sharp`
devDependency: `npm install --no-save sharp` → run a small rasterization script → `npm
uninstall sharp`. There's no ongoing build-time dependency on it — the PNGs are committed
static assets, regenerated only if the source SVG ever changes (see
`openspec/changes/polish-pwa-branding/` for swapping in a final, non-placeholder icon).

## Verifying it locally

1. `docker compose up -d --build backend frontend` (the push feature touches the backend; a
   plain `--build frontend` is enough for everything else).
2. Open the app in Chrome/Edge → address bar shows an install icon, or the in-app "Install
   Praxis924" banner on the dashboard → Install.
3. DevTools → **Application** tab → **Manifest** (icons + shortcuts render, no errors) and
   **Service Workers** (status "activated and running").
4. Offline test: DevTools → **Network** tab → toggle **Offline** → refresh → should show the
   custom offline page, not the browser's default dinosaur/error.
5. Offline exercise queue: still offline, answer an exercise on `/practice/[lessonId]` → a
   "1 pending sync" pill should appear top-right with no error shown → go back online → the
   pill should disappear once the queued attempt syncs.
6. Push: set `VAPID_PUBLIC_KEY`/`VAPID_PRIVATE_KEY` in `.env` (generate with `vapid --gen` or
   the `web-push` CLI) and rebuild the backend → the toggle on `/profile` should appear → turn
   it on, grant the browser permission prompt → have another account follow you → an OS
   notification should arrive.

**Note:** on this project's local dev setup, `localhost` can resolve to `::1` and hit something
other than the container depending on the machine's networking — use `127.0.0.1:3000` if
`localhost:3000` misbehaves.

## What's NOT built yet

- **Final app icon + iOS splash screens** — blocked on a design deliverable —
  `openspec/changes/polish-pwa-branding/`.
- Everything else proposed alongside this feature has been implemented (see above), though
  several `tasks.md` "Verify" sections still have unchecked, browser-only verification steps
  (no browser-automation tool was available while implementing) — see each change's `tasks.md`
  for exactly what's confirmed vs. still needs a human/browser pass.

Also tracked at a glance in `docs/product/roadmap-and-sprints.md` (§ "PWA / Installability").
