/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    // Every source root that can hold a className. A folder missing here builds fine
    // and silently ships unstyled — its classes are purged from the production CSS.
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/domains/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/shared/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        // Forest Slate + Emerald — calm, low-eye-strain study theme.
        // Primary accent (vibrant emerald)
        "primary": "#10e0a0",
        "primary-fixed": "#a7f3d0",
        "primary-fixed-dim": "#10e0a0",
        "primary-container": "#10c98c",
        "on-primary": "#04261b",
        "on-primary-container": "#04261b",
        "on-primary-fixed": "#042f22",
        "on-primary-fixed-variant": "#059669",
        "surface-tint": "#10e0a0",
        "inverse-primary": "#059669",
        // Secondary (teal pop — active states / headings)
        "secondary": "#5eead4",
        "secondary-container": "#125e4c",
        "secondary-fixed": "#a7f3d0",
        "secondary-fixed-dim": "#5eead4",
        "on-secondary": "#04261b",
        "on-secondary-container": "#5eead4",
        "on-secondary-fixed": "#04241a",
        "on-secondary-fixed-variant": "#125e4c",
        // Surfaces (forest slate scale, dark → light)
        "background": "#0f1714",
        "surface": "#0f1714",
        "surface-dim": "#0f1714",
        "surface-bright": "#33453b",
        "surface-container-lowest": "#0a100d",
        "surface-container-low": "#18221d",
        "surface-container": "#1b261f",
        "surface-container-high": "#233029",
        "surface-container-highest": "#2a382f",
        "surface-variant": "#26332c",
        "inverse-surface": "#dde7e0",
        "inverse-on-surface": "#1d2a23",
        // Text / outlines (higher contrast)
        "on-surface": "#eaf2ed",
        "on-background": "#eaf2ed",
        "on-surface-variant": "#aab8ae",
        "outline": "#7c8e82",
        "outline-variant": "#3a4a40",
        // Tertiary (warm amber complement — kept for accents/badges)
        "tertiary": "#ffb783",
        "tertiary-container": "#d97721",
        "tertiary-fixed": "#ffdcc5",
        "tertiary-fixed-dim": "#ffb783",
        "on-tertiary": "#4f2500",
        "on-tertiary-container": "#452000",
        "on-tertiary-fixed": "#301400",
        "on-tertiary-fixed-variant": "#703700",
        // Progress semantics. These existed as hardcoded hexes scattered through the
        // Journey ("#0a6b4d" for a finished path, "#26312b" for the untravelled spine)
        // — which meant a theme change would have updated the whole app and quietly
        // skipped one page. They live here so there is ONE place to change them.
        "progress-done": "#0a6b4d",        // settled, earned — a deeper emerald than `primary`
        "on-progress-done": "#0e1210",     // the tick inside it
        "track": "#233029",                // an unfilled progress track / muted rule
        "track-dim": "#1c231f",            // the quietest divider in a list
        "hairline": "#26312b",             // a 1px line that is present but not a border
        // Error (semantic red — unchanged)
        "error": "#ffb4ab",
        "error-container": "#93000a",
        "on-error": "#690005",
        "on-error-container": "#ffdad6"
      },
      spacing: {
        "stack-lg": "32px",
        "stack-md": "16px",
        "container-max": "1280px",
        "gutter": "24px",
        "margin-mobile": "16px",
        "stack-sm": "8px"
      },
      fontFamily: {
        // The app is Geist end to end. `narrative` exists so a surface can ask for the
        // page's storytelling voice by NAME instead of reaching for Tailwind's built-in
        // `font-serif`, which is not a token at all — it resolves to the browser's
        // Georgia and is why the Journey read as a different product.
        "narrative": ["Geist"],
        "display-lg": ["Geist"],
        "headline-lg": ["Geist"],
        "title-md": ["Geist"],
        "body-sm": ["Geist"],
        "code-label": ["JetBrains Mono"],
        "body-base": ["Geist"]
      },
      animation: {
        "gradient-x": "gradient-x 3s ease infinite",
      },
      keyframes: {
        "gradient-x": {
          "0%, 100%": {
            "background-size": "200% 200%",
            "background-position": "left center"
          },
          "50%": {
            "background-size": "200% 200%",
            "background-position": "right center"
          }
        }
      }
    },
  },
  plugins: [],
}
