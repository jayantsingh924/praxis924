## MODIFIED Requirements

### Requirement: Web app manifest for installability
The frontend SHALL serve a web app manifest at `/manifest.json` declaring `name`,
`short_name`, `start_url` (`/dashboard`), `scope` (`/`), `display: standalone`,
`theme_color`/`background_color`, and both standard (`purpose: any`) and maskable
(`purpose: maskable`) icons at 192×192 and 512×512 sourced from the final approved app icon
design (not the placeholder brand monogram used at initial launch), and SHALL link it from
every page via `<link rel="manifest">`.

#### Scenario: Manifest is discoverable and installable
- **GIVEN** a user visits the app in a Chromium-based browser
- **WHEN** the browser parses the page's linked manifest
- **THEN** it finds a valid `name`, icons at both required sizes, and `display: standalone`,
  making the app eligible for the browser's install prompt

#### Scenario: Manifest icons reflect the final design
- **GIVEN** a final app icon design has been provided and rasterized
- **WHEN** the manifest's icon files are inspected
- **THEN** they render the final design, not the original placeholder monogram

## ADDED Requirements

### Requirement: iOS launch splash screens
The frontend SHALL declare `apple-touch-startup-image` link tags in `app/layout.tsx` for the
common iPhone/iPad viewport-size × pixel-ratio combinations, each pointing to a matching static
PNG under `public/`, so an installed PWA launched on iOS shows a branded splash screen instead
of a blank white flash.

#### Scenario: Installed app launch on iOS shows a branded splash
- **GIVEN** the app is installed to an iOS home screen
- **WHEN** the user taps the icon to launch it
- **THEN** a branded splash screen matching the device's viewport/pixel-ratio is shown during
  the load, rather than a blank white screen
