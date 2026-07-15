## 0. Blocked — awaiting design input

- [ ] 0.1 Obtain a final app icon (SVG preferred, or a 1024×1024 PNG) from the user/designer.
      Nothing below can start until this is provided.

## 1. Regenerate icons

- [ ] 1.1 Temporarily install `sharp` (dev-only, not committed to `package.json`), rasterize
      the final design into `icon-192.png`, `icon-512.png`, `icon-192-maskable.png` (with
      appropriate safe-area padding), `icon-512-maskable.png`, and `apple-touch-icon.png`,
      replacing the existing placeholder files in `frontend/public/`.
- 1.2 Uninstall the temporary `sharp` dependency once generation is done.
- [ ] 1.3 Verify in Chrome DevTools → Application → Manifest → Icons that both standard and
      maskable variants render the new design without clipping.

## 2. iOS splash screens

- [ ] 2.1 Generate static splash PNGs for the common current iPhone/iPad viewport × pixel-ratio
      sizes (background color matching `theme_color` + centered icon), saved under
      `frontend/public/splash-*.png`.
- [ ] 2.2 Add corresponding `<link rel="apple-touch-startup-image" media="..." href="...">`
      tags in `app/layout.tsx`.

## 3. Verify

- [ ] 3.1 Install the app on an actual iOS device (or Simulator), confirm the branded splash
      appears on launch instead of a blank white screen.
- [ ] 3.2 Re-run through the existing `add-pwa-support` install verification (Android/desktop
      install prompt, home-screen icon) to confirm nothing regressed with the new assets.
