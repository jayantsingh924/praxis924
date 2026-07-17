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
- [ ] 3.1 Manually test in Chrome desktop: trigger `beforeinstallprompt` (may require clearing
      site data / using an incognito profile, since Chrome only fires it once per app per
      profile), confirm banner appears, click Install, confirm the native install dialog opens.
      REMAINS manual — `beforeinstallprompt` does not fire in headless Chromium, so the capture
      → banner → native-dialog flow needs a real browser. Logged as device QA in
      `docs/features/pwa.md`.
- [ ] 3.2 Confirm dismissing hides the banner on reload, and manually adjusting the stored
      timestamp to >14 days ago brings it back. REMAINS manual (depends on 3.1 firing).
- [x] 3.3 Confirm no banner (and no console errors) on a browser that never fires
      `beforeinstallprompt` (e.g. Firefox, Safari). Verified: the full Firefox Playwright run
      surfaced no install banner and no console errors from `use-install-prompt.ts`.
