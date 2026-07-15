## Context

Builds on `add-pwa-support`. That change made the app installable but left discovery entirely
to each browser's default (inconsistent, easy-to-miss) install affordance, and gave installed
launches only a single entry point (`/dashboard`).

## Goals / Non-Goals

**Goals:**
- Make installability more discoverable via an in-app banner, without fighting or duplicating
  the browser's own native prompt.
- Give installed-app users faster access to the other two high-frequency routes via OS-level
  shortcuts.

**Non-Goals:**
- Building install-adoption analytics/tracking (which % of visitors install) — could be a
  future addition once this ships, not scoped here.
- Supporting iOS's manual "Add to Home Screen" flow with a custom banner — iOS Safari does not
  fire `beforeinstallprompt` at all, so the custom banner is a Chromium-only enhancement; iOS
  users still rely on the existing Share-sheet instructions already communicated to the user.

## Decisions

- **Capture `beforeinstallprompt` but don't call `.preventDefault()` unconditionally at the
  top level.** The event needs to be intercepted once (to stash the `prompt()` handle and stop
  the native mini-infobar from also appearing) and stored in component state; the custom banner
  then calls the stashed event's `.prompt()` when the user clicks "Install".
- **Dismissal cooldown via `localStorage`, not a backend preference.** Install-prompt dismissal
  is a low-stakes, device-local UI preference — no need for a `users` table column or API round
  trip. Key: `pwa_install_dismissed_at` (ISO timestamp); banner re-eligible after 14 days.
- **Shortcuts list is fixed at 3 (Roadmap, Ask Lucy, Mock Interview)**, matching the existing
  `LINKS`/quick-links pattern already used on the dashboard (`dashboard/page.tsx`) rather than
  introducing a new configurable list — consistent with the rest of the app's hardcoded nav.
- **Banner only renders once `beforeinstallprompt` has actually fired.** No banner is shown if
  the browser never fires the event (already installed, unsupported browser, or criteria not
  yet met) — avoids a dead "Install" button that does nothing.

## Risks / Trade-offs

- [Browser install-prompt eligibility heuristics are opaque] `beforeinstallprompt` firing depends
  on Chrome's own engagement heuristics (repeat visits, time on site) that this app doesn't
  control → Mitigation: none needed; the banner is additive on top of whatever the browser
  already decided, not a replacement.
- [`localStorage`-based dismissal is per-device, not per-account] A learner who dismisses on one
  device will see it again on another → Mitigation: acceptable; this is standard behavior for
  install banners across the web and avoids a backend round-trip for a cosmetic preference.

## Migration Plan

None — additive manifest field and a new client-side component. No database or API changes.

## Open Questions

- Should the install banner also appear on `/learn` or only `/dashboard`? Starting with
  `/dashboard` only (highest-traffic authenticated page) and can expand later if adoption data
  suggests it's worth it.
