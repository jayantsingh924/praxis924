## ADDED Requirements

### Requirement: Manifest app shortcuts
The web app manifest SHALL declare a `shortcuts` array with entries for Roadmap
(`/roadmap`), Ask Lucy (`/chat`), and Mock Interview (`/mock-interview`), each with a `name`
and `url`, so an installed app's icon offers direct jump links via long-press (Android) or
right-click (desktop) without opening the app first.

#### Scenario: Long-pressing the installed icon shows shortcuts
- **GIVEN** the app is installed on an Android device
- **WHEN** the user long-presses the home-screen icon
- **THEN** the OS shows "Roadmap", "Ask Lucy", and "Mock Interview" as direct-launch shortcuts

### Requirement: Custom in-app install prompt
The frontend SHALL capture the browser's `beforeinstallprompt` event and, when fired, render a
dismissible install banner on the dashboard offering to trigger the captured prompt; the
banner SHALL NOT render if the event has not fired (app already installed, unsupported
browser, or eligibility criteria unmet).

#### Scenario: Install banner appears only when the browser signals eligibility
- **GIVEN** the browser fires `beforeinstallprompt`
- **WHEN** the dashboard renders
- **THEN** an "Install Praxis924" banner is shown, and clicking it calls the stashed event's
  `prompt()` method

#### Scenario: Install banner does not render without the event
- **GIVEN** the browser never fires `beforeinstallprompt` (e.g. Safari, or the app is already
  installed)
- **WHEN** the dashboard renders
- **THEN** no install banner is shown

### Requirement: Install banner dismissal cooldown
Dismissing the install banner SHALL persist a dismissal timestamp in `localStorage`
(`pwa_install_dismissed_at`), and the banner SHALL NOT be shown again until at least 14 days
have elapsed since that timestamp.

#### Scenario: Dismissing suppresses the banner temporarily
- **GIVEN** a user dismisses the install banner today
- **WHEN** they revisit the dashboard tomorrow
- **THEN** the banner does not render
- **WHEN** they revisit the dashboard 15 days later, with `beforeinstallprompt` still eligible
- **THEN** the banner renders again
