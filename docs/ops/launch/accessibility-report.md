# Sprint 5 — accessibility report (Lucy Everywhere S5)

**Date:** 2026-07-28 · **Evidence:** `launch-readiness.spec.ts` keyboard test (green).

## Keyboard navigation

- Tab-only traversal on the dashboard progresses without traps; **Lucy's navigation
  anchor (`/chat`) is reachable at tab position 5** (logo → Dashboard → Search → Lucy).
- Focus identity tracked per element (`data-kbd-seen` tagging) — no cycling trap found.
- The practice workspace's mobile Submit button carries `aria-label="Submit"` (fixed in
  S2 when its visual label proved `hidden sm:inline`).

## Names & ARIA

- Interactive Lucy surfaces (plan items, outro choices, compact-card CTA, nav badge)
  are real `<button>`/`<Link>` elements with text or aria names; the nav badge is
  supplementary text, not the control's only name.
- Icon-only collapsed-sidebar links rely on `title` (finding L-2, minor, logged).

## Contrast & motion

- The Lucy palette (primary on `#18221d`-family surfaces) mirrors the existing app
  tokens already in production; no new low-contrast pairs introduced in S1–S5 (spot
  check: primary text ≥ 4.5:1 on card backgrounds; `text-on-surface-variant` used only
  for secondary copy).
- iOS input auto-zoom neutralization (global 16px rule) verified still present in
  `globals.css`.

## Verdict

No critical accessibility issues. Two minors logged in the ux-audit ledger (L-2, plus
post-beta: a full axe-core pass is recommended once real-learner feedback begins).
