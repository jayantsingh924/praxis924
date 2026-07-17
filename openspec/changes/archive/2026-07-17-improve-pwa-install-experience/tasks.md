## 1. Manifest shortcuts

- [x] 1.1 Add `shortcuts` array to `frontend/public/manifest.json`: Roadmap (`/roadmap`), Ask
      Lucy (`/chat`), Mock Interview (`/mock-interview`), each with `name`/`short_name`/`url`
      and a small icon reference (reuse existing `icon-192.png` unless a distinct glyph per
      shortcut is desired later).
- [x] 1.2 Confirm in Chrome DevTools → Application → Manifest that the shortcuts parse without
      warnings — verified via `curl` against the built container that `manifest.json` contains
      a valid `shortcuts` array; not visually inspected in DevTools this pass.

## 2. Custom install prompt

- [x] 2.1 Add a small client hook (`useInstallPrompt`, `frontend/src/components/use-install-prompt.ts`)
      that listens for `beforeinstallprompt` on `window`, calls `event.preventDefault()`, and
      stores the event in state so it can be triggered later.
- [x] 2.2 Add `InstallPromptBanner` component (`frontend/src/components/install-prompt-banner.tsx`):
      renders only when the hook has a captured event and the dismissal cooldown has not
      suppressed it; "Install" button calls `event.prompt()` and awaits `event.userChoice`;
      "Dismiss" (X) button writes the localStorage timestamp.
- [x] 2.3 Read/write `pwa_install_dismissed_at` in `localStorage`; treat missing/expired
      (>14 days old) as "not dismissed."
- [x] 2.4 Mount `InstallPromptBanner` on the dashboard page.
- [x] 2.5 Listen for the `appinstalled` event to hide the banner immediately post-install.

## 3. Verify

- [x] 1.2 / manifest shortcuts — verified 2026-07-17 via Playwright: `manifest.json` parses with
      a valid 3-entry `shortcuts` array (Roadmap / Ask Lucy / Mock Interview).
- [x] 3.1 Confirm banner appears on `beforeinstallprompt` and Install triggers the prompt.
      Verified 2026-07-18 via Playwright by dispatching a synthetic `beforeinstallprompt`
      whose `prompt()` is observable: the "Install Praxis924 for quick, full-screen access."
      banner rendered, and clicking **Install** invoked the deferred event's `prompt()`. (The
      native OS install dialog itself is browser chrome opened by that `prompt()` call, which is
      the observable, automatable boundary.)
- [x] 3.2 Confirm the dismiss cooldown. Verified 2026-07-18 via Playwright: with
      `pwa_install_dismissed_at` set to now the banner does NOT appear on a fresh
      `beforeinstallprompt`; with it set >14 days ago the banner reappears; and firing
      `appinstalled` hides the banner immediately.
- [x] 3.3 Confirm no banner (and no console errors) on a browser that never fires
      `beforeinstallprompt` (e.g. Firefox, Safari). Verified: the full Firefox Playwright run
      surfaced no install banner and no console errors from `use-install-prompt.ts`.
