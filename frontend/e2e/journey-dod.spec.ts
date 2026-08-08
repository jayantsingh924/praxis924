/*
 * Praxis924 — the Journey's DEFINITION OF DONE, executable (ADR 0031 Am.4).
 *
 * The owner's gate in code rather than a checklist: fifteen-plus review rounds each found
 * a different break, so "looks finished" stopped being evidence. F is visual QA across
 * five viewports; G is the seven questions a learner must answer WITHOUT leaving the
 * page. Any "no" in G means the Journey is not complete.
 *
 * Asserts capability, never pixels.
 */
import { test, expect } from "@playwright/test"
const API = process.env.PLAYWRIGHT_API_URL!
// Per-WORKER identity. Both projects (desktop + mobile) run this file, and with one
// shared email they raced each other's progress writes — one run saw no active week and
// "where am I" came back unanswerable. A shared fixture across parallel projects is a
// harness bug that reads exactly like a product failure.
const EM = `dod-${Date.now()}-${process.env.TEST_WORKER_INDEX ?? "0"}@example.com`
const PW = "TestPass@123"
const VPS = [
  { n: "ultrawide", w: 2560, h: 1080 }, { n: "desktop", w: 1440, h: 900 },
  { n: "laptop", w: 1280, h: 800 }, { n: "tablet", w: 768, h: 1024 }, { n: "mobile", w: 375, h: 667 },
]
test("Definition of Done — F visual QA + G product QA", async ({ page }) => {
  const j = async (p: string, m = "GET", b?: unknown, t?: string) =>
    fetch(API + p, { method: m, headers: { "Content-Type": "application/json", ...(t ? { Authorization: `Bearer ${t}` } : {}) }, body: b ? JSON.stringify(b) : undefined })
  await j("/auth/register", "POST", { email: EM, password: PW, full_name: "DoD" })
  const tok = (await (await j("/auth/token", "POST", { email: EM, password: PW })).json()).access_token
  await j("/users/me", "PATCH", { learning_track: "python", goal: "skill_enhancement", experience_level: "3-5_years", weekly_commitment: "4_6_hrs", onboarding_completed: true }, tok)
  const wk = await (await j("/roadmap", "GET", undefined, tok)).json()
  for (const t2 of (wk[0]?.tasks ?? [])) await j(`/progress/lessons/${t2.lesson_id}/complete`, "POST", {}, tok)
  const me = await (await j("/users/me", "GET", undefined, tok)).json()
  await page.addInitScript(([t, u]) => { localStorage.setItem("token", t as string); localStorage.setItem("user", JSON.stringify(u)) }, [tok, me] as [string, unknown])
  // Errors the JOURNEY is responsible for. In this local setup the frontend is :3000
  // and the API :8000, so WebKit reports a cross-origin failure for the messaging
  // unread-count poller that the dashboard shell runs on every page. Production serves
  // both same-origin behind nginx, and the endpoint belongs to another surface — so it
  // is excluded by name rather than by loosening the assertion to "some errors are ok".
  const FOREIGN = /\/messaging\//
  const errs: string[] = []
  const record = (s: string) => { if (!FOREIGN.test(s)) errs.push(s) }
  page.on("pageerror", (e) => record("PAGEERROR " + e.message))
  page.on("console", (m) => m.type() === "error" && record(m.text()))

  for (const vp of VPS) {
    await page.setViewportSize({ width: vp.w, height: vp.h })
    await page.goto("/journey", { waitUntil: "networkidle" })
    await page.locator("[data-journey-chapter]").waitFor({ timeout: 25000 })
    const over = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)
    const heroY = (await page.locator("[data-journey-chapter] h1").boundingBox())!.y
    const paths = await page.locator("[data-explorer-path]").count()
    const dots = await page.evaluate(() => {
      const wrap = document.querySelector("[data-journey-chapter]")!.parentElement!
      const spine = Array.from(wrap.children).find((c) => c.tagName === "SPAN" && (c as HTMLElement).offsetHeight > 100)!
      const cx = (e: Element) => { const r = e.getBoundingClientRect(); return (r.left + r.right) / 2 }
      const ds = Array.from(wrap.querySelectorAll("span")).filter((s) => { const r = s.getBoundingClientRect(); return !s.textContent?.trim().replace("✓", "") && r.width > 3 && r.width < 40 && r.height > 3 && r.height < 40 })
      return Math.max(0, ...ds.map((d) => Math.abs(cx(d) - cx(spine))))
    })
    console.log(`  ${vp.n.padEnd(9)} ${String(vp.w).padStart(4)}x${vp.h} | overflow=${over} heroY=${Math.round(heroY)} paths=${paths} maxDotOffset=${dots.toFixed(1)}`)
    expect(over, `overflow at ${vp.n}`).toBeLessThanOrEqual(0)
    expect(heroY, `hero below fold at ${vp.n}`).toBeLessThan(vp.h)
    expect(paths, `explorer empty at ${vp.n}`).toBeGreaterThan(1)
    expect(dots, `dot off spine at ${vp.n}`).toBeLessThanOrEqual(1.5)
  }

  // ── G — the seven questions, answered without leaving the page ──
  await page.setViewportSize({ width: 1440, height: 900 })
  await page.goto("/journey", { waitUntil: "networkidle" })
  // Wait for BOTH folds before reading the page. `networkidle` says the requests
  // finished, not that React rendered — reading innerText straight after it caught the
  // page mid-render on the slower project and reported "what's next" as unanswerable
  // when the CTA was simply not painted yet.
  await page.locator("[data-journey-chapter]").waitFor({ timeout: 25000 })
  await page.locator("[data-explorer-path]").first().waitFor({ timeout: 25000 })
  const txt = await page.locator("body").innerText()
  const g: Record<string, boolean> = {}
  g["where am I"] = (await page.locator('[data-explorer-path][data-state="current"]').count()) === 1
  g["what have I completed"] = (await page.locator('[data-explorer-path][data-state="completed"]').count()) >= 1
  g["what's next"] = /Continue/.test(txt)
  g["how long remains"] = /lessons remain|weeks? left|of \d+ lessons/.test(txt)
  g["what happens tomorrow"] = /Next up/.test(txt) || /lessons remain/.test(txt)
  const before = await page.locator('[data-explorer-path] [aria-expanded="true"]').count()
  await page.locator('[data-explorer-path][data-state="locked"] button').first().click()
  await page.waitForTimeout(450)
  g["can I jump to another chapter"] = (await page.locator('[data-explorer-path] [aria-expanded="true"]').count()) > before
  g["can I inspect a milestone"] = (await page.locator("text=★").count()) >= 1 || /★/.test(txt)
  for (const [q, ok] of Object.entries(g)) console.log(`  ${ok ? "YES" : "NO "}  ${q}`)
  console.log(`  console errors: ${errs.length}${errs.length ? " :: " + errs.slice(0, 2).join(" | ") : ""}`)
  for (const [q, ok] of Object.entries(g)) expect(ok, `G: "${q}" is unanswerable on the page`).toBe(true)
  expect(errs, `console errors: ${errs.join(" | ")}`).toHaveLength(0)
})

test("accessibility: the explorer is a real disclosure, reachable by keyboard", async ({ page }) => {
  const j = async (p: string, m = "GET", b?: unknown, t?: string) =>
    fetch(API + p, { method: m, headers: { "Content-Type": "application/json", ...(t ? { Authorization: `Bearer ${t}` } : {}) }, body: b ? JSON.stringify(b) : undefined })
  const em = `a11y-${Date.now()}-${process.env.TEST_WORKER_INDEX ?? "0"}@example.com`
  await j("/auth/register", "POST", { email: em, password: PW, full_name: "A11y" })
  const tok = (await (await j("/auth/token", "POST", { email: em, password: PW })).json()).access_token
  await j("/users/me", "PATCH", { learning_track: "python", goal: "skill_enhancement", experience_level: "3-5_years", weekly_commitment: "4_6_hrs", onboarding_completed: true }, tok)
  const wk = await (await j("/roadmap", "GET", undefined, tok)).json()
  for (const t2 of (wk[0]?.tasks ?? [])) await j(`/progress/lessons/${t2.lesson_id}/complete`, "POST", {}, tok)
  const me = await (await j("/users/me", "GET", undefined, tok)).json()
  await page.addInitScript(([t, u]) => { localStorage.setItem("token", t as string); localStorage.setItem("user", JSON.stringify(u)) }, [tok, me] as [string, unknown])

  await page.setViewportSize({ width: 1440, height: 900 })
  await page.goto("/journey", { waitUntil: "networkidle" })
  await page.locator("[data-explorer-path]").first().waitFor({ timeout: 25000 })

  // One h1 for the chapter, one h2 for the explorer, an h3 per path — the page is
  // navigable by heading rather than by tabbing through every lesson link.
  expect(await page.locator("h1").count(), "exactly one h1").toBe(1)
  expect(await page.locator("[data-explorer-path] h3").count(),
    "each path is a heading").toBe(await page.locator("[data-explorer-path]").count())

  const btn = page.locator("[data-explorer-path] button").first()
  await expect(btn, "the toggle owns its panel").toHaveAttribute("aria-controls", /^panel-/)
  const panelId = await btn.getAttribute("aria-controls")
  await expect(page.locator(`#${panelId}`)).toHaveAttribute("role", "region")

  // Collapsed lessons must be out of the tab order, or a keyboard user tabs through
  // every hidden lesson in the track before reaching the next path.
  await btn.focus()
  const wasExpanded = await btn.getAttribute("aria-expanded")
  if (wasExpanded === "true") { await page.keyboard.press("Enter"); await page.waitForTimeout(400) }
  const reachable = await page.locator(`#${panelId} a`).evaluateAll(
    (els) => els.filter((e) => (e as HTMLElement).offsetParent !== null && !(e.closest("[inert]"))).length)
  expect(reachable, "a collapsed panel exposes no tabbable links").toBe(0)

  await page.keyboard.press("Enter")
  await page.waitForTimeout(500)
  await expect(btn, "Enter toggles the disclosure").toHaveAttribute("aria-expanded", "true")
  expect(await page.locator(`#${panelId} a`).count(), "expanding reveals real lesson links").toBeGreaterThan(0)

  // Every interactive thing shows focus.
  const focusRing = await page.locator("[data-explorer-path] button").first().evaluate((el) => {
    el.focus()
    const s = getComputedStyle(el, ":focus-visible")
    return s.outlineStyle !== "none" || s.boxShadow !== "none"
  })
  expect(focusRing, "the path toggle has a visible focus state").toBe(true)
})
