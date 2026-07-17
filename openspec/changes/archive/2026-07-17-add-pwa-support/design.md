## Context

This design documents an already-implemented feature (working-tree changes, not yet
committed): PWA installability via a web app manifest and a hand-rolled service worker. Because
the code already exists, this design records the decisions as-built.

## Goals / Non-Goals

**Goals:**
- Capture the service worker's caching boundary (what it does and does not intercept) as a
  spec-of-record, since a wrong caching decision here (e.g. caching an authenticated API
  response) is a real correctness/security risk on a shared device.
- Record why `next-pwa` was rejected, so a future contributor doesn't reintroduce it without
  re-checking whether its dependency situation has improved.

**Non-Goals:**
- Push notifications, background sync, or any offline write-queueing for exercise submissions —
  none of that was built; this change is installability + static-asset caching + an offline
  fallback page only.
- A production HTTPS/domain-specific rollout plan — production already terminates TLS via
  Nginx + certbot per `docs/plans/aws-ec2-deployment-plan.md`, so no infra change was needed.

## Decisions

- **Hand-rolled service worker instead of `next-pwa`.** `next-pwa` was installed and evaluated;
  `npm audit` flagged its `workbox-build` dependency chain (via `rollup-plugin-terser` →
  `serialize-javascript`) with a high-severity RCE advisory, and the package has seen no
  meaningful release in years. Given this repo's stated care about not introducing
  vulnerabilities, it was uninstalled in favor of a ~50-line hand-written `sw.js` with no
  third-party build-time plugin. Trade-off: no automatic precache manifest generation or
  Workbox's richer strategy library — acceptable since the caching need here is narrow (static
  assets + one offline fallback page).
- **`/api/v1/*` and `/uploads/*` are never intercepted by the service worker.** These carry
  learner progress, lesson content, and the Lucy chat SSE stream — all per-session, frequently
  changing, and potentially sensitive on a shared/public device. The `fetch` handler returns
  early (lets the browser handle the request normally) for any request under these prefixes,
  rather than attempting a cache strategy that could serve stale or cross-session data.
- **Cache-first only for `/_next/static/*`.** These are content-hashed, immutable build outputs
  (a new deploy produces new filenames), so caching them aggressively is safe and speeds up
  repeat visits without a staleness risk.
- **Page navigations are network-first with an offline-page fallback**, not cached. Lesson
  content and dashboard state must reflect the latest server-rendered data; the only fallback is
  a static `offline.html` shown when `fetch` rejects (no network), not a cached copy of a
  previous page.
- **Icons rasterized from the existing brand SVG (`src/app/icon.svg`)**, not a new logo asset.
  Generated once via a temporary `sharp` devDependency (installed, used to produce the PNGs,
  then uninstalled) rather than kept as a permanent dependency — there is no ongoing need to
  regenerate icons at build time. A maskable variant (icon padded to ~75% scale on a solid
  background) was added alongside the standard icons so Android's adaptive-icon mask doesn't
  clip the monogram.
- **`start_url` is `/dashboard`, not `/`.** Installed-app launches should drop a logged-in user
  straight into their dashboard rather than the public marketing/landing page.

## Risks / Trade-offs

- [Placeholder icon] The installed icon is the existing generic brand monogram, not a
  purpose-designed app icon → Mitigation: none needed functionally; revisit if/when a dedicated
  app icon is designed.
- [No offline data access] Lessons/progress/chat require network; only the app shell shows an
  offline message rather than any cached content → Mitigation: acceptable for this app's
  always-online usage model; would need real offline-write support (a separate, larger change)
  to do more.
- [Hand-rolled SW has no automatic precache invalidation tooling] → Mitigation: cache is keyed
  by a versioned `CACHE_VERSION` constant; bumping it on any future SW change and deleting
  non-matching caches on `activate` is the manual equivalent of what Workbox automates.

## Migration Plan

None — purely additive static files and a metadata change to `layout.tsx`. No database or API
changes. Rollout is the existing frontend deploy path (rebuild + redeploy the frontend
container); no rollback beyond reverting the commit.

## Open Questions

- Should a real app icon be designed before this is promoted to end users, or is the existing
  brand monogram acceptable long-term?
- Is there appetite for a follow-up change adding Web Push (achievement unlocked / streak
  reminder notifications), now that the manifest + service worker foundation exists?
