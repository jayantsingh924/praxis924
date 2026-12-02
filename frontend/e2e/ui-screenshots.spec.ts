/*
 * Praxis924 — local UI verification screenshots (owner pipeline step 3).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * BINDING PIPELINE (owner, 2026-08-06): implement → rebuild local Docker → VERIFY ON
 * localhost:3000 WITH SCREENSHOTS → fix → owner's local approval → push → CI/CD → verify
 * prod. "Production is for final confirmation, not the first review."
 *
 * This spec is that verification step, not a pass/fail test: it drives the real local app
 * and writes screenshots the owner can look at before approving a push. It deliberately
 * does NOT gate on EXPECTED_GIT_COMMIT (the acceptance specs do) — a locally built image
 * reports git_commit "unknown", and this runs against exactly that.
 *
 *   cd frontend
 *   npx playwright test e2e/ui-screenshots.spec.ts --project=chromium
 *   # → frontend/screenshots/<name>.png  (desktop 1440 + phone 390)
 */
import { test, expect } from "@playwright/test"
import { loginAsAdmin } from "./support/admin"

const OUT = "screenshots"

/** Desktop first, then a 390px phone — the UI conventions in CLAUDE.md are mostly
 * about what a phone does to a dense admin surface, so every shot is taken twice. */
const VIEWPORTS = [
  { name: "desktop", width: 1440, height: 1000 },
  { name: "phone", width: 390, height: 844 },
]

/** Pages worth a look after any admin/learner UI change. Add a row when a change
 * touches a new surface; keep it short — this is a review aid, not a crawl. */
const PAGES: { name: string; path: string; settle?: string }[] = [
  { name: "admin-technologies", path: "/admin", settle: "Technologies" },
  { name: "learner-library", path: "/learn" },
  { name: "dashboard", path: "/dashboard" },
]

test.describe.configure({ mode: "serial" })

test("capture local UI screenshots", async ({ page }) => {
  test.setTimeout(180_000)
  await loginAsAdmin(page)

  for (const target of PAGES) {
    for (const vp of VIEWPORTS) {
      await page.setViewportSize({ width: vp.width, height: vp.height })
      await page.goto(target.path)
      await page.waitForLoadState("networkidle")
      if (target.settle) {
        await expect(page.getByText(target.settle, { exact: false }).first()).toBeVisible({
          timeout: 15_000,
        })
      }
      await page.waitForTimeout(600) // let entrance animations settle before the shot
      await page.screenshot({
        path: `${OUT}/${target.name}--${vp.name}.png`,
        fullPage: true,
      })
      // eslint-disable-next-line no-console
      console.log(`captured ${OUT}/${target.name}--${vp.name}.png`)
    }
  }
})
