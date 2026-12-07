/*
 * Praxis924 — fold 2's model, as a pure function (ADR 0031 Am.3/Am.4).
 *
 * Fold 1 has laws that CAP it. Fold 2 has the opposite law: it must stay exhaustive.
 * These exist because the predictable future mistake is someone "applying CL-4 for
 * consistency" and quietly deleting the explorer's reason to exist — so completeness
 * is asserted, not assumed.
 */
import { test, expect } from "@playwright/test"
import { buildExplorer, explorerTotals, remainingWeeks } from "../src/domains/learning/lib/journey-explorer-model"

const week = (slug: string, id: string, status: string, n: number, doneCount = 0) => ({
  id, title: slug, path_slug: slug, status,
  tasks: Array.from({ length: n }, (_, i) => ({
    id: `${id}-t${i}`, title: `${slug} lesson ${i + 1}`, type: "Lesson",
    lesson_id: `L-${id}-${i}`, status: i < doneCount ? "completed" : "pending",
  })),
})

const journey = [
  { path: "basics", name: "Python Basics", identity: "You can read and write Python.", identity_future: "You'll read and write Python.", completed: true },
  { path: "llm", name: "LLM Foundations", identity: "You can talk to models.", identity_future: "You'll talk to models.", completed: false },
  { path: "rest", name: "REST APIs", identity: "You design real REST services.", identity_future: "You'll design REST services.", completed: false },
]

test.describe("Journey Explorer model", () => {
  test("is EXHAUSTIVE — every path and every lesson survives", () => {
    const weeks = [week("basics", "w1", "completed", 4, 4), week("llm", "w2", "active", 6, 1), week("rest", "w3", "locked", 5)]
    const nodes = buildExplorer(weeks, journey, "LLM Foundations")

    expect(nodes.map((n) => n.slug), "no path may be collapsed away — that is fold 1's job, not this one")
      .toEqual(["basics", "llm", "rest"])
    expect(nodes.reduce((a, n) => a + n.lessons.length, 0), "every lesson is reachable").toBe(15)
  })

  test("a path spanning several weeks is ONE node, lessons concatenated in order", () => {
    const weeks = [week("llm", "w1", "completed", 3, 3), week("llm", "w2", "active", 2)]
    const nodes = buildExplorer(weeks, [journey[1]], "LLM Foundations")
    expect(nodes).toHaveLength(1)
    expect(nodes[0].lessons.map((l) => l.title)).toEqual([
      "llm lesson 1", "llm lesson 2", "llm lesson 3", "llm lesson 1", "llm lesson 2",
    ])
  })

  test("state MIRRORS the backend's unlock, it does not re-derive it", () => {
    const weeks = [week("basics", "w1", "completed", 2, 2), week("llm", "w2", "active", 2), week("rest", "w3", "locked", 2)]
    const nodes = buildExplorer(weeks, journey, null)
    expect(nodes.map((n) => n.state)).toEqual(["completed", "current", "locked"])
  })

  test("the two folds never disagree about where the learner stands", () => {
    // The backend calls week 3 locked; the story says the learner is in REST APIs.
    const weeks = [week("basics", "w1", "completed", 2, 2), week("llm", "w2", "locked", 2), week("rest", "w3", "locked", 2)]
    const nodes = buildExplorer(weeks, journey, "REST APIs")
    expect(nodes.find((n) => n.slug === "rest")!.state,
      "the chapter fold 1 is telling must read as current here too").toBe("current")
  })

  test("a milestone is the owner-authored capability, never an invented label", () => {
    const weeks = [week("basics", "w1", "completed", 2, 2)]
    const nodes = buildExplorer(weeks, [journey[0]], null)
    expect(nodes[0].milestone).toBe("You can read and write Python.")

    // No identity line ⇒ no milestone. Absence is silence (Article V).
    const bare = buildExplorer(weeks, [{ path: "basics", name: "Basics", completed: true }], null)
    expect(bare[0].milestone).toBe("")
  })

  test("the road never reads backwards — a locked path cannot sit above a completed one", () => {
    // Caught by a screenshot, not by a test: the explorer took ORDER from `journey`
    // (canonical curriculum) and STATUS from /roadmap (this learner's plan). The two
    // sequence the same paths differently, so a locked path rendered above a completed
    // one. Sequence and status must come from the same source.
    const weeks = [week("basics", "w1", "completed", 2, 2), week("llm", "w2", "locked", 6)]
    const journeyOtherOrder = [journey[1], journey[0]] // curriculum happens to list LLM first
    const nodes = buildExplorer(weeks, journeyOtherOrder, null)

    expect(nodes.map((n) => n.slug), "order follows the plan the learner is walking")
      .toEqual(["basics", "llm"])

    const firstLocked = nodes.findIndex((n) => n.state === "locked")
    const lastDone = nodes.map((n) => n.state).lastIndexOf("completed")
    expect(lastDone, "every completed path sits above the first locked one").toBeLessThan(firstLocked)

    // Identity still comes from the journey, so reordering costs nothing.
    expect(nodes[0].milestone).toBe("You can read and write Python.")
  })

  test("a path present only in /roadmap is appended, never dropped", () => {
    const weeks = [week("basics", "w1", "completed", 2, 2), week("orphan", "w2", "active", 3)]
    const nodes = buildExplorer(weeks, [journey[0]], null)
    expect(nodes.map((n) => n.slug)).toContain("orphan")
  })

  test("with no roadmap the model yields rows but NO lessons — callers must key on lessons", () => {
    // The trap this documents: without /roadmap the journey stops still produce nodes,
    // so a caller checking `nodes.length` sees four paths and renders "0 of 0 lessons"
    // — a claim about the learner assembled entirely from a failed request. Order and
    // identity survive without the roadmap; lesson counts do not.
    const nodes = buildExplorer([], journey, null)
    expect(nodes.length, "order and identity survive a missing roadmap").toBe(3)
    expect(nodes.every((n) => n.total === 0), "but no path claims any lessons").toBe(true)
    expect(explorerTotals(nodes)).toEqual({ total: 0, done: 0, remaining: 0, pct: 0 })
    expect(nodes.some((n) => n.total > 0), "the honest 'do we have a road' test").toBe(false)
  })

  test("totals are counted once, so no consumer re-counts them", () => {
    const weeks = [week("basics", "w1", "completed", 4, 4), week("llm", "w2", "active", 6, 2)]
    expect(explorerTotals(buildExplorer(weeks, journey.slice(0, 2), null)))
      .toEqual({ total: 10, done: 6, remaining: 4, pct: 60 })
  })

  test("time remaining is SILENT until the pace is real", () => {
    // Three days of history is not a pace. A confident "5 weeks left" built on it is
    // the fabrication Article V and JS-9 forbid.
    expect(remainingWeeks(20, 4, "warming_up"), "no estimate while warming up").toBeNull()
    expect(remainingWeeks(20, 0, "confident"), "no estimate without a pace").toBeNull()
    expect(remainingWeeks(0, 4, "confident"), "nothing remains, nothing to say").toBeNull()
    expect(remainingWeeks(20, 4, "confident")).toBe(5)
    expect(remainingWeeks(1, 10, "confident"), "never rounds down to zero weeks").toBe(1)
  })
})
