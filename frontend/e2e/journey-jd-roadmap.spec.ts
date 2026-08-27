import { test, expect } from "@playwright/test"
import { assertRunningBuild, loginAsLearner, WALK_PASSWORD } from "./support/learner"

const API = process.env.API_URL || "http://localhost:8000/api/v1"

const JD = `Applied AI Full Stack Engineer II (AWS)
Required: 6+ years with React, NodeJS, Python, C#, .NET, Java, SQL/NoSQL and unit testing.
3+ years building AI/ML and agentic applications with GenAI, LLM integration, RAG pipelines, prompt engineering, vector databases, evaluations and AI agent orchestration.
3+ years cloud-native engineering on AWS including AWS Bedrock, FaaS/PaaS/microservices, infrastructure-as-code and FinOps.
Experience with system design, architecture, OOP/OOD, data structures, algorithms, code instrumentation, GitHub, SonarQube, MLflow, LangGraph and LangSmith.`

test.describe("Journey — complete JD preparation roadmap", () => {
  test.beforeAll(async () => { await assertRunningBuild() })

  test("shows the complete JD path, existing lessons, and content gaps without hiding requirements", async ({ page }, testInfo) => {
    test.setTimeout(120_000)
    const email = `jd-roadmap-${testInfo.project.name}-${Date.now()}@example.com`

    const register = await fetch(`${API}/auth/register`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password: WALK_PASSWORD, full_name: "JD Roadmap" }),
    })
    expect(register.ok, "learner registration").toBeTruthy()

    const auth = await fetch(`${API}/auth/token`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password: WALK_PASSWORD }),
    })
    const token = (await auth.json()).access_token
    await fetch(`${API}/users/me`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
      body: JSON.stringify({ learning_track: "python", goal: "interview_prep", onboarding_completed: true }),
    })

    const created = await fetch(`${API}/goal-path/jd`, {
      method: "POST",
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
      body: JSON.stringify({ jd_text: JD, title: "Applied AI Full Stack Engineer II (AWS)" }),
    })
    expect(created.ok, "JD analysis").toBeTruthy()
    const goal = await created.json()

    await loginAsLearner(page, email)
    await page.goto("/journey", { waitUntil: "networkidle" })
    await page.locator("[data-goal-preparation-roadmap]").waitFor({ timeout: 25_000 })

    const body = await page.locator("[data-goal-preparation-roadmap]").innerText()
    expect(body).toContain("Applied AI Full Stack Engineer II (AWS)")
    expect(body).toContain("complete preparation path")

    // Every mapped requirement returned by the Goal engine must remain visible.
    for (const gap of goal.gaps) {
      expect(body, `mapped requirement visible: ${gap.skill_name}`).toContain(gap.skill_name)
    }

    // Unmapped JD requirements are also first-class output, never silently dropped.
    for (const req of goal.unmapped_requirements) {
      expect(body, `unmapped requirement visible: ${req.label}`).toContain(req.label)
    }

    const lessonItems = goal.path.filter((item: any) => item.action === "learn" && item.lesson_id)
    expect(
      await page.locator("[data-goal-roadmap-lesson]").count(),
      "published lessons from the JD path are rendered as real lesson links",
    ).toBe(lessonItems.length)

    if (goal.summary.content_gaps > 0) {
      await expect(page.locator("[data-goal-roadmap-content-gap]").first()).toBeVisible()
      await expect(page.getByText(/when content is generated and published, it will appear here/i).first()).toBeVisible()
    }

    expect(
      await page.locator("[data-goal-roadmap-skill]").count(),
      "the roadmap has one visible step for every mapped skill",
    ).toBe(goal.gaps.length)
  })
})
