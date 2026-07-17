## 0. Design source (resolved)

- [x] 0.1 Obtain a final app icon. Resolved 2026-07-17 without waiting on an external designer:
      the icon is derived from the product's own brand mark (`brand-logo.tsx` — the lucide
      `Brain` glyph on the `#10e0a0`→`#0db183` gradient rounded square, ink `#04261b`), so the
      installed icon now matches the in-app logo instead of a generic placeholder monogram. If a
      bespoke, purpose-drawn icon is commissioned later, re-run §1 with that SVG.

## 1. Regenerate icons

- [x] 1.1 Rasterize the design into `icon-192.png`, `icon-512.png`, `icon-192-maskable.png`
      (glyph inside the ~80% safe zone), `icon-512-maskable.png`, and `apple-touch-icon.png`,
      replacing the placeholder files in `frontend/public/`. Done via `sharp` in a throwaway
      scratch dir (not added to `frontend/package.json`).
- [x] 1.2 `sharp` was never committed — it lives only in the scratch dir; `frontend/package.json`
      is untouched (verified: no `sharp` entry).
- [x] 1.3 Verify both standard and maskable variants render without clipping. Verified
      2026-07-17: rendered PNGs inspected directly (`any` icon = green rounded square with dark
      brain; maskable = full-bleed with the glyph well inside the safe zone), and Playwright
      confirmed all four manifest icons plus `apple-touch-icon.png` serve HTTP 200.

## 2. iOS splash screens

- [x] 2.1 Generate static splash PNGs for the common current iPhone/iPad viewport × pixel-ratio
      sizes (background `#0f1714` matching `theme_color` + centered brand mark) under
      `frontend/public/splash-*.png`. Done — 12 sizes covering current iPhones + iPads.
- [x] 2.2 Wire them via Next's `appleWebApp.startupImage` in `app/layout.tsx` (which emits the
      `<link rel="apple-touch-startup-image" media="...">` tags) — verified 12 such tags present
      in the built `<head>`.

## 3. Verify

- [x] 3.1 Install the app on an actual device, confirm the branded splash appears on launch
      instead of a blank white screen. Verified 2026-07-18 on the user's real device: after
      installing from production, the branded launch screen (brand mark on the dark
      background) appeared on open — confirmed by the user. The 12 `apple-touch-startup-image`
      tags + splash PNGs were also confirmed present/serving via Playwright.
- [x] 3.2 Re-run through the existing `add-pwa-support` install verification to confirm nothing
      regressed with the new assets. Verified 2026-07-17: the full Playwright PWA suite (assets,
      manifest, SW install/activate/control, offline fallback) still passes 14/14 with the new
      icons and splash wiring in place.
