## Context

Builds on `add-pwa-support`, which shipped a service worker that self-activates immediately
(`skipWaiting()` + `clients.claim()`) on every new version. This is the standard "quick"
service-worker pattern, but its usual trade-off — stale open tabs get no warning — is more
visible here because the app can run as a long-lived standalone installed window that a
learner may not naturally reload for days.

## Goals / Non-Goals

**Goals:**
- Give the user visible control over when a new version takes effect in an already-open
  session, instead of a silent takeover.
- Keep the change minimal — no new build tooling, no change to what gets cached.

**Non-Goals:**
- Forcing updates (e.g. a hard "you must refresh" blocking modal) — this is a soft prompt the
  user can ignore indefinitely; the next natural full reload picks up the new version anyway.
- Versioned release notes / changelogs in the update prompt — just "a new version is
  available," nothing more.

## Decisions

- **Message-based handshake (`SKIP_WAITING` postMessage) instead of a timer or automatic
  reload.** This is the standard pattern for "ask before activating" service worker updates —
  the waiting worker stays in `waiting` state until the page explicitly tells it to take over,
  giving the user a deliberate moment to save any in-progress state (e.g. an unsaved code
  exercise answer) before reload.
- **Detect the update via the `updatefound`/`installed`+`navigator.serviceWorker.controller`
  check on the registration**, not a custom polling mechanism — this is the standard
  Web API surface for this and needs no extra network calls.
- **A toast/banner, not a blocking modal.** Consistent with this app's existing non-blocking
  notification patterns; the user can keep working and refresh whenever convenient.

## Risks / Trade-offs

- [User ignores the prompt indefinitely] Stale client-side code could persist across many
  deploys in a tab that's never closed → Mitigation: acceptable; this is the standard trade-off
  of a non-forced update model, and a full browser/OS restart or natural navigation eventually
  picks up the latest version regardless.
- [Reload during an unsaved action] If the user is mid-way through the code challenge editor
  and clicks "Refresh", unsaved work could be lost → Mitigation: the prompt is user-triggered,
  not automatic, so the user is expected to save/submit first; no auto-reload is added by this
  change.

## Migration Plan

None — purely a client-side behavior change to the existing service worker and a new banner
component. No database or API changes. Rollout is the existing frontend deploy path.

## Open Questions

- Should the update banner also appear for the very first activation (fresh install), or only
  on subsequent updates to an already-active worker? Current design: only on subsequent
  updates — a fresh install has nothing to "update" from and would otherwise show a confusing
  banner immediately after first install.
