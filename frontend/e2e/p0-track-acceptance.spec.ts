/*
 * Praxis924 - P0 Track Acceptance: Browser Verification
 *
 * This is the closure gate for the learner-initialization production bug:
 * selecting Python must not render a stale JavaScript roadmap, dashboard, or lesson.
 */
import { test, expect, type Page } from "@playwright/test"

const API = process.env.PLAYWRIGHT_API_URL ?? "http://localhost:8000/api/v1"

const TEST_PASSWORD = "TestPass@123"
// A fresh, uniquely-suffixed user per run — same reasoning as the backend's own
// test_learner_initialization_pipeline.py (uuid suffix). A fixed email against a real,
// persistent local Postgres accumulates LessonProgress/activity across repeated runs
// (this suite deliberately visits real lessons), and Journey Authority 2.0.1 correctly
// keeps surfacing that old activity — which then reads as a false failure on a later run
// rather than a fresh acceptance pass. A new user each run has zero prior activity.
const TEST_EMAIL = `p0-track-${Date.now()}@example.com`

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
  const registerRes = await fetch(`${API}/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      email: TEST_EMAIL,
      password: TEST_PASSWORD,
      full_name: "P0 Track Acceptance",
    }),
  })
  if (!registerRes.ok) {
    const body = await registerRes.text()
    throw new Error(`Register failed: ${registerRes.status} - ${body}`)
  }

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
      weekly_commitment: "4_6_hrs",
      // Required so a freshly-registered test user reads as onboarded — otherwise every
      // protected route below client-redirects to /onboarding mid-navigation, which
      // surfaces as an unrelated net::ERR_ABORTED on whichever page.goto() loses the race.
      onboarding_completed: true,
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
  // useAuthStore hydrates `user` straight from localStorage with no re-fetch (by design —
  // see use-auth-store.ts), and Profile's track <select> snapshots it once at mount. A real
  // login stores the FULL profile there; injecting a bare {email, full_name} stub (as this
  // helper used to) left `learning_track` undefined, so the Profile assertion below always
  // saw an empty select regardless of what setTrack() had just written server-side — a gap
  // in this harness, not the bug the P0 is about.
  const meRes = await fetch(`${API}/users/me`, {
    headers: { Authorization: `Bearer ${accessToken}` },
  })
  if (!meRes.ok) throw new Error(`GET /users/me failed: ${meRes.status}`)
  const profile = await meRes.json()

  await page.goto("/login", { waitUntil: "domcontentloaded" })
  await page.evaluate(
    ({ token, refresh, user }) => {
      localStorage.setItem("token", token)
      localStorage.setItem("refreshToken", refresh)
      localStorage.setItem("user", JSON.stringify(user))
    },
    { token: accessToken, refresh: refreshToken, user: profile },
  )
}

async function visitAndCapture(
  page: Page,
  path: string,
  screenshotName: string,
): Promise<string> {
  // A client-side redirect firing while the initial navigation is still settling cancels it
  // with net::ERR_ABORTED — a known Playwright/SPA race, not app breakage (same reasoning as
  // support/learner.ts's retry-wrapped login: a held value/attempted nav is not proof the
  // page is done moving). Retrying is safe because goto is idempotent.
  await expect(async () => {
    await page.goto(path, { waitUntil: "networkidle", timeout: 45_000 })
  }).toPass({ timeout: 60_000 })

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

  // Dashboard's "Where you left off" is deliberately ACTIVITY-driven, not track-selection-
  // driven (Journey Authority 2.0.1: "activity -> else chosen track -> else no track" —
  // b53a1d4/728396f). This suite visits real lessons across phases, so by Phase 3 there is
  // genuine JavaScript reading activity that Dashboard correctly keeps surfacing even after
  // the track is switched back to Python — showing "JavaScript Fundamentals" there at that
  // point is CORRECT (it's real activity, not a stale cache), so no text assertion applies;
  // Dashboard's job here is temporal, not structural (owner ruling, 6ed6611). Roadmap and
  // Lesson below are the structurally track-scoped surfaces where this P0's actual
  // regression (a stale cached roadmap payload) would surface — the screenshot is kept as
  // visual evidence.
  await visitAndCapture(
    page,
    "/dashboard",
    `${String(screenshotOffset + 1).padStart(2, "0")}-dashboard-${evidence.track}`,
  )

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
