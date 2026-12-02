/*
 * Praxis924 — Playwright browser-test configuration.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * WHY THIS EXISTS: `next build` type-checks, it does not render. Every responsive
 * and layout bug this codebase has shipped (the notes drawer, the hand-rolled fixed
 * drawers, min-h-0 scroll traps) compiled cleanly first. These specs drive a real
 * browser against a running stack so layout regressions fail a command, not a review.
 *
 * Runs against an ALREADY-RUNNING stack (docker compose up) — there is no `webServer`
 * block on purpose: booting a second Next server would collide with port 3000 and
 * silently test a different build than the one running.
 *
 * Journey-authority acceptance adds a second guard: `assertRunningBuild()` compares
 * `/health.git_commit` to `EXPECTED_GIT_COMMIT` before scenarios run. A 200 on
 * :8000 is a port-check; that gate is the version-check.
 */
import { defineConfig, devices } from "@playwright/test"

const baseURL = process.env.PLAYWRIGHT_BASE_URL ?? "http://localhost:3000"

export default defineConfig({
  testDir: "./e2e",
  // `e2e/archive/` holds suites whose job is finished — chiefly discovery pins that asserted
  // a defect on purpose and started failing once it was fixed. They are kept as readable
  // code because they are the record of what was actually true at a point in time (ADR 0027
  // §6: freeze records are corrected, never rewritten), and excluded because a suite that
  // pins fixed defects would now fail every run for the right reason.
  testIgnore: "**/archive/**",
  // Admin specs mutate shared server state (domains, frameworks), so they must not
  // race each other against one database.
  fullyParallel: false,
  workers: 1,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? [["list"], ["html", { open: "never" }]] : [["list"]],
  timeout: 30_000,
  expect: { timeout: 10_000 },
  use: {
    baseURL,
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
    video: "off",
  },
  projects: [
    { name: "desktop", use: { ...devices["Desktop Chrome"] } },
    // 375px — the width the UI conventions in CLAUDE.md are written against.
    { name: "mobile", use: { ...devices["iPhone SE"] } },
  ],
})
