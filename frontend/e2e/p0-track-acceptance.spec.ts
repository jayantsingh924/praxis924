/*
 * Praxis924 - P0 Track Acceptance: Browser Verification
 *
 * This is the closure gate for the learner-initialization production bug:
 * selecting Python must not render a stale JavaScript roadmap, dashboard, or lesson.
 */
import { test, expect, type Page } from "@playwright/test"

const API = process.env.PLAYWRIGHT_API_URL ?? "http://localhost:8000/api/v1"

const TEST_EMAIL = "testpipe@example.com"
const TEST_PASSWORD = "TestPass@123"

let accessToken = ""
let refreshToken = ""

type RoadmapWeek = {
  tasks: Array<{ lesson_id?: string | null; title: string }>
}

type TrackEvidence = {
  track: string
  label: string
  forbiddenLabel: string
  lessonId: string
  lessonTitle: string
}

async function loginViaAPI(): Promise<void> {
  const loginRes = await fetch(`${API}/auth/token`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email: TEST_EMAIL, password: TEST_PASSWORD }),
  })
  if (!loginRes.ok) throw new Error(`Login failed: ${loginRes.status}`)
  const data = await loginRes.json()
  accessToken = data.access_token
  refreshToken = data.refresh_token
}

async function setTrack(track: string): Promise<void> {
  const res = await fetch(`${API}/users/me`, {
    method: "PATCH",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${accessToken}`,
    },
    body: JSON.stringify({
      learning_track: track,
      goal: "skill_enhancement",
      experience_level: "3-5_years",
    }),
  })
  if (!res.ok) {
    const body = await res.text()
    throw new Error(`setTrack(${track}) failed: ${res.status} - ${body}`)
  }
  const profile = await res.json()
  expect(profile.learning_track).toBe(track)
  expect(profile.roadmap_data, "track changes must clear stale roadmap_data").toBeFalsy()
}

async function firstRoadmapLesson(
  track: string,
  label: string,
  forbiddenLabel: string,
): Promise<TrackEvidence> {
  const res = await fetch(`${API}/roadmap`, {
    headers: { Authorization: `Bearer ${accessToken}` },
  })
  if (!res.ok) {
    const body = await res.text()
    throw new Error(`roadmap(${track}) failed: ${res.status} - ${body}`)
  }
  const weeks = (await res.json()) as RoadmapWeek[]
  const task = weeks.flatMap((week) => week.tasks).find((t) => t.lesson_id)
  if (!task?.lesson_id) throw new Error(`No lesson-backed roadmap task for ${track}`)

  const ctxRes = await fetch(`${API}/content/lessons/${task.lesson_id}/context`, {
    headers: { Authorization: `Bearer ${accessToken}` },
  })
  if (!ctxRes.ok) {
    const body = await ctxRes.text()
    throw new Error(`lesson context failed: ${ctxRes.status} - ${body}`)
  }
  const ctx = await ctxRes.json()
  expect(ctx.ancestry.technology.slug).toBe(track)

  return {
    track,
    label,
    forbiddenLabel,
    lessonId: task.lesson_id,
    lessonTitle: task.title,
  }
}

async function injectAuth(page: Page): Promise<void> {
  await page.goto("/login", { waitUntil: "domcontentloaded" })
  await page.evaluate(
    ({ token, refresh, email }) => {
      localStorage.setItem("token", token)
      localStorage.setItem("refreshToken", refresh)
      localStorage.setItem(
        "user",
        JSON.stringify({ email, full_name: "Test Pipeline User" }),
      )
    },
    { token: accessToken, refresh: refreshToken, email: TEST_EMAIL },
  )
}

async function visitAndCapture(
  page: Page,
  path: string,
  screenshotName: string,
): Promise<string> {
  await page.goto(path, { waitUntil: "networkidle", timeout: 45_000 })

  const dismiss = page.locator(
    '[data-testid="beta-banner-dismiss"], button:has-text("Dismiss"), button:has-text("Got it")',
  )
  if (await dismiss.first().isVisible({ timeout: 2_000 }).catch(() => false)) {
    await dismiss.first().click()
    await page.waitForTimeout(500)
  }

  await page.waitForTimeout(1_500)
  await page.screenshot({
    path: `test-results/p0-acceptance/${screenshotName}.png`,
    fullPage: true,
  })

  const bodyText = await page.locator("body").innerText()
  console.log(`\n=== ${screenshotName.toUpperCase()} ===`)
  console.log(bodyText.substring(0, 3000))
  console.log("=== END ===\n")
  return bodyText
}

async function expectProfileTrack(page: Page, evidence: TrackEvidence): Promise<void> {
  const select = page.locator("select").filter({
    has: page.locator(`option[value="${evidence.track}"]`),
  })
  await expect(select).toHaveValue(evidence.track)
  const selectedLabel = await select.locator("option:checked").innerText()
  expect(selectedLabel.toLowerCase()).toContain(evidence.label.toLowerCase())
}

function expectTrackText(text: string, evidence: TrackEvidence, surface: string): void {
  const lower = text.toLowerCase()
  expect(lower, `${surface} must show ${evidence.label}`).toContain(evidence.label.toLowerCase())
  expect(lower, `${surface} must not show stale ${evidence.forbiddenLabel} Fundamentals`).not.toContain(
    `${evidence.forbiddenLabel.toLowerCase()} fundamentals`,
  )
}

async function verifyTrackAcrossSurfaces(
  page: Page,
  evidence: TrackEvidence,
  screenshotOffset: number,
): Promise<void> {
  const profileText = await visitAndCapture(
    page,
    "/profile",
    `${String(screenshotOffset).padStart(2, "0")}-profile-${evidence.track}`,
  )
  await expectProfileTrack(page, evidence)
  expectTrackText(profileText, evidence, "Profile")

  const dashboardText = await visitAndCapture(
    page,
    "/dashboard",
    `${String(screenshotOffset + 1).padStart(2, "0")}-dashboard-${evidence.track}`,
  )
  await expect(page.locator("body")).toContainText(evidence.lessonTitle)
  expectTrackText(dashboardText, evidence, "Dashboard")

  const roadmapText = await visitAndCapture(
    page,
    "/roadmap",
    `${String(screenshotOffset + 2).padStart(2, "0")}-roadmap-${evidence.track}`,
  )
  await expect(page.locator("body")).toContainText(evidence.lessonTitle)
  expectTrackText(roadmapText, evidence, "Roadmap")

  const lessonText = await visitAndCapture(
    page,
    `/learn/lessons/${evidence.lessonId}`,
    `${String(screenshotOffset + 3).padStart(2, "0")}-lesson-${evidence.track}`,
  )
  await expect(page.locator("body")).toContainText(evidence.lessonTitle)
  expectTrackText(lessonText, evidence, "Lesson")
}

test.describe("P0 Track Acceptance - Browser Verification", () => {
  test.beforeAll(async () => {
    await loginViaAPI()
  })

  test("Phase 1: Python track renders Python across profile, dashboard, roadmap, lesson", async ({
    page,
  }) => {
    test.setTimeout(120_000)

    await setTrack("python")
    const evidence = await firstRoadmapLesson("python", "Python", "JavaScript")
    await injectAuth(page)
    await verifyTrackAcrossSurfaces(page, evidence, 1)
  })

  test("Phase 2: JavaScript track renders JavaScript across profile, dashboard, roadmap, lesson", async ({
    page,
  }) => {
    test.setTimeout(120_000)

    await setTrack("javascript")
    const evidence = await firstRoadmapLesson("javascript", "JavaScript", "Python")
    await injectAuth(page)
    await verifyTrackAcrossSurfaces(page, evidence, 5)
  })

  test("Phase 3: switching back to Python invalidates the JavaScript cache", async ({
    page,
  }) => {
    test.setTimeout(120_000)

    await setTrack("python")
    const evidence = await firstRoadmapLesson("python", "Python", "JavaScript")
    await injectAuth(page)
    await verifyTrackAcrossSurfaces(page, evidence, 9)
  })
})
