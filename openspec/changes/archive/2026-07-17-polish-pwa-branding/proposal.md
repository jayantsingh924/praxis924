## Why

`add-pwa-support` rasterized the existing generic brand monogram (`src/app/icon.svg`, a plain
"P") into the manifest's required icon sizes purely to make the app installable quickly. It
works, but it's a placeholder, not a considered app icon — and on iOS, an installed PWA with no
custom launch (splash) screen shows a blank white flash between tapping the icon and the app
rendering, which reads as janky/unfinished. This change is pure visual polish, gated on a
real icon being designed.

## What Changes

- Replace the placeholder monogram-derived PWA icons with a purpose-designed app icon (source
  SVG/PNG supplied by the user/designer), re-rasterized at the same sizes/purposes already
  declared in `manifest.json` (192/512, standard + maskable) plus `apple-touch-icon.png`.
- Add iOS splash screens (`apple-touch-startup-image` link tags for the common device
  viewport/pixel-ratio combinations) so installed-app launches show a branded screen instead of
  a blank flash.
- No manifest schema changes — only the icon assets themselves and the new splash-screen link
  tags in `layout.tsx`.

## Capabilities

### Modified Capabilities
- `pwa`: icon assets and iOS launch-screen presentation are upgraded from placeholder to final
  branding; no behavioral/functional change to installability, caching, or offline handling.

## Impact

- Frontend only, purely visual assets + a handful of `<link>` tags.
- Replaces `frontend/public/icon-192.png`, `icon-512.png`, `icon-192-maskable.png`,
  `icon-512-maskable.png`, `apple-touch-icon.png` with re-rasterized versions of the final
  design.
- Adds new `frontend/public/splash-*.png` files and corresponding `<link rel="apple-touch-
  startup-image">` tags in `app/layout.tsx`.
- **Blocked on a design deliverable** — this change cannot be implemented until a final icon
  (SVG or high-res PNG) is provided; see `design.md` Open Questions.
