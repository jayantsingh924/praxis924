/*
 * Praxis924 — shared e2e helpers (admin auth + API access).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import fs from "node:fs"
import path from "node:path"
import { expect, type Page } from "@playwright/test"

const API = process.env.PLAYWRIGHT_API_URL ?? "http://localhost:8000/api/v1"

/**
 * Admin credentials come from the repo-root `.env` (git-ignored) or the
 * environment — never from a committed literal. The backend seeds this admin on
 * startup from the same two variables.
 */
export function adminCredentials(): { email: string; password: string } {
  const fromEnv = { email: process.env.ADMIN_EMAIL, password: process.env.ADMIN_PASSWORD }
  if (fromEnv.email && fromEnv.password) return fromEnv as { email: string; password: string }

  const envPath = path.resolve(__dirname, "../../../.env")
  if (!fs.existsSync(envPath)) {
    throw new Error(
      `No admin credentials: set ADMIN_EMAIL/ADMIN_PASSWORD, or provide ${envPath}`,
    )
  }
  const raw = fs.readFileSync(envPath, "utf8")
  const read = (key: string) =>
    raw.match(new RegExp(`^${key}=(.*)$`, "m"))?.[1]?.trim().replace(/^["']|["']$/g, "")

  const email = read("ADMIN_EMAIL")
  const password = read("ADMIN_PASSWORD")
  if (!email || !password) throw new Error("ADMIN_EMAIL/ADMIN_PASSWORD missing from .env")
  return { email, password }
}

/**
 * Log in through the real form, so the auth store ends up in its genuine state.
 *
 * On WebKit a `fill()` that lands before React finishes hydrating is silently
 * reverted when the component mounts and applies its own value — the observed
 * failure was an empty email field next to a filled password one. Verifying each
 * field straight after writing it is not enough, because the revert can land after
 * that check: both fields have to be re-read together, after a settle, immediately
 * before submitting.
 *
 * NB the same window plausibly affects a real user typing quickly on mobile Safari.
 * That is an app-side issue, tracked as a follow-up — this helper only stops it from
 * making the suite flaky.
 */
export async function loginAsAdmin(page: Page): Promise<void> {
  const { email, password } = adminCredentials()
  await page.goto("/login")
  await page.waitForLoadState("networkidle")

  const emailInput = page.locator('input[type="email"]')
  const passwordInput = page.locator('input[type="password"]')
  await emailInput.waitFor({ state: "visible" })

  let filled = false
  for (let attempt = 0; attempt < 5 && !filled; attempt++) {
    await emailInput.fill(email)
    await passwordInput.fill(password)
    await page.waitForTimeout(300)   // let any pending hydration revert land
    filled =
      (await emailInput.inputValue()) === email &&
      (await passwordInput.inputValue()) === password
  }
  if (!filled) throw new Error("login fields would not hold their values (hydration revert)")

  await page.locator('button[type="submit"]').click()
  // Admins are redirected to /admin on login.
  await page.waitForURL(/\/admin/, { timeout: 15_000 })
}

/** Direct API token, for arranging fixtures without clicking through the UI. */
export async function apiToken(): Promise<string> {
  const { email, password } = adminCredentials()
  const res = await fetch(`${API}/auth/token`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  })
  if (!res.ok) throw new Error(`auth failed: ${res.status}`)
  return (await res.json()).access_token
}

export async function api<T = unknown>(
  method: string,
  path: string,
  token: string,
  body?: unknown,
): Promise<{ status: number; data: T }> {
  const res = await fetch(`${API}${path}`, {
    method,
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  const text = await res.text()
  return { status: res.status, data: (text ? JSON.parse(text) : null) as T }
}

/** The technology the Phase 3 fixtures live under. */
export async function findTechnologyBySlug(token: string, slug: string) {
  const { data } = await api<Array<{ id: string; slug: string; name: string }>>(
    "GET", "/admin/technologies", token,
  )
  const tech = data.find((t) => t.slug === slug)
  if (!tech) throw new Error(`technology '${slug}' not found`)
  return tech
}

export const LEARNING_PATH_LABEL = "Add learning path"
export const SUBDOMAIN_LABEL = "Add sub-domain"
