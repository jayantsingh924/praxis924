## Context

Builds on `add-pwa-support`, which shipped functional-but-placeholder icons (the existing
generic brand monogram rasterized at the required sizes) to unblock installability quickly.
This change replaces that placeholder with real branding once available.

## Goals / Non-Goals

**Goals:**
- Ship a considered, final app icon rather than a rasterized favicon-derived placeholder.
- Remove the blank-white-flash on iOS installed-app launch via splash screens.

**Non-Goals:**
- Redesigning the brand identity itself (colors, logo concept) — this change only consumes a
  finished design asset; it doesn't produce one.
- Per-OS adaptive icon theming (e.g. Android 13+ themed/monochrome icons) — out of scope unless
  requested as a follow-up; the existing `maskable` purpose icons already cover the common
  adaptive-icon case.

## Decisions

- **Icon generation script is not kept as a permanent dependency.** As with `add-pwa-support`'s
  icon generation, rasterizing the final design into all required sizes is a one-time,
  local/CI-adjacent task (temporary `sharp` install → generate → uninstall), not an ongoing
  build step — there's no runtime need to regenerate icons on every build.
- **Splash screens use static per-device-size PNGs, not a generated-on-the-fly approach.**
  iOS's `apple-touch-startup-image` mechanism requires exact pixel dimensions matched via
  `media` query attributes per device; this is inherently a finite, enumerable list (common
  iPhone/iPad viewport × pixel-ratio combinations), not something to generate dynamically.

## Risks / Trade-offs

- [Blocked on an external deliverable] This change cannot start until a final icon design is
  provided → Mitigation: none needed from an engineering side; flagged as an open item in
  `add-pwa-support`'s design doc already.
- [Splash screen list can go stale as new device sizes ship] → Mitigation: cover the current
  common set (iPhone/iPad standard sizes at time of implementation); acceptable to miss a
  brand-new device size at launch and add it in a follow-up commit — this is a cosmetic-only
  gap (worst case is the blank-flash behavior returning for that one device size), not a
  functional regression.

## Migration Plan

None — static asset replacement plus additive `<link>` tags. No functional/API/database impact.

## Open Questions

- Who owns producing the final icon asset (SVG or a set of high-res PNGs) and by when? This
  change stays unstarted until that's available.
