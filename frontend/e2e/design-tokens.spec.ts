/*
 * Praxis924 — the Journey consumes the app's tokens, and nothing else.
 *
 * The drift this prevents: the Journey grew its own hex values and its own font family
 * (`font-serif`, which is not a token at all — Tailwind resolves it to the browser's
 * Georgia). A theme change would have updated the whole application and silently skipped
 * one page, and the page read as a different product because it literally was set in a
 * different typeface.
 *
 * A static check, not a browser one: the question is what the SOURCE asks for, and that
 * is exactly what a screenshot cannot tell you.
 */
import { test, expect } from "@playwright/test"
import { readFileSync } from "fs"
import { join } from "path"

const ROOT = join(__dirname, "..")
const SURFACES = [
  "src/domains/learning/components/journey-story.tsx",
  "src/domains/learning/components/journey-explorer.tsx",
  "src/domains/learning/components/journey-states.tsx",
  "src/domains/learning/components/learning-calendar.tsx",
  "src/app/(dashboard)/journey/page.tsx",
]

const read = (f: string) => readFileSync(join(ROOT, f), "utf8")

test.describe("Journey design tokens", () => {
  test("no surface hardcodes a colour", () => {
    for (const f of SURFACES) {
      const hexes = Array.from(new Set(read(f).match(/#[0-9a-fA-F]{6}\b/g) ?? []))
      expect(hexes,
        `${f} hardcodes ${hexes.join(", ")} — use the Tailwind tokens so one theme change ` +
        `reaches every surface, including this one`).toEqual([])
    }
  })

  test("no surface asks for a typeface the app does not define", () => {
    for (const f of SURFACES) {
      const src = read(f)
      // `font-serif` / `font-sans` / `font-mono` are Tailwind BUILT-INS, not this app's
      // tokens: they resolve to the browser's stack and bypass the theme entirely.
      expect(src.match(/\bfont-(serif|sans|mono)\b/g) ?? [],
        `${f} uses a built-in Tailwind family; the app's families are named in ` +
        `tailwind.config.js (font-narrative, font-headline-lg, …)`).toEqual([])
    }
  })

  test("the tokens the Journey uses are defined in the ONE canonical place", () => {
    const config = read("tailwind.config.js")
    // If these move or get renamed, the surfaces below break loudly rather than
    // silently falling back to an undefined class that renders as nothing.
    for (const token of ["progress-done", "on-progress-done", "track", "track-dim", "hairline", "narrative"]) {
      expect(config, `"${token}" must live in tailwind.config.js`).toContain(`"${token}"`)
    }
  })

  test("the Journey's colours come from the shared palette", () => {
    // A representative check that the surfaces speak in token names at all — if a future
    // change swaps them back to arbitrary values, the first test catches the hexes and
    // this one catches the absence of the tokens.
    const all = SURFACES.map(read).join("\n")
    for (const cls of ["text-on-surface", "text-on-surface-variant", "text-primary", "bg-progress-done"]) {
      expect(all, `the Journey should use ${cls}`).toContain(cls)
    }
  })
})
