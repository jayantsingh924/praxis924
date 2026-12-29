import { defineConfig, globalIgnores } from "eslint/config"
import nextVitals from "eslint-config-next/core-web-vitals"

export default defineConfig([
  ...nextVitals,
  globalIgnores([".next/**", "public/monaco/**", "out/**", "build/**", "next-env.d.ts", "test-results/**", "playwright-report/**"]),
  {
    rules: {
      "react/no-unescaped-entities": "off",
      "react/jsx-no-comment-textnodes": "off",
      // React Compiler rules that arrived with eslint-config-next 16 (react-hooks v7).
      // The existing code predates them (~120 hits, mostly set-state-in-effect), so they
      // report as warnings until the code is migrated; promote each back to "error" once
      // its count reaches zero.
      "react-hooks/set-state-in-effect": "warn",
      "react-hooks/immutability": "warn",
      "react-hooks/purity": "warn",
      "react-hooks/refs": "warn",
      "react-hooks/preserve-manual-memoization": "warn",
    },
  },
  {
    files: ["src/shared/**/*.{ts,tsx,js,jsx}"],
    rules: {
      "no-restricted-imports": [
        "error",
        {
          patterns: [
            {
              group: ["@/domains/*", "**/domains/*"],
              message:
                "shared/ must not depend on a domain. Move the code into the domain, or invert the dependency (see onAuthCleared in shared/session/use-auth-store.ts).",
            },
            {
              group: ["@/app/*", "**/app/*"],
              message: "shared/ must not import from the route tree (src/app).",
            },
          ],
        },
      ],
    },
  },
  {
    files: ["src/domains/**/*.{ts,tsx,js,jsx}"],
    rules: {
      "no-restricted-imports": [
        "error",
        {
          patterns: [
            {
              group: ["@/app/*", "**/app/*"],
              message:
                "Domains must not import from the route tree (src/app). Routes compose domains, never the reverse.",
            },
          ],
        },
      ],
    },
  },
])
