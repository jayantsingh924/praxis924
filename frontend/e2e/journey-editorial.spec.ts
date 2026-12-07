/*
 * Praxis924 — the Journey's editorial model, tested as a pure function.
 *
 * The browser spec (journey-laws.spec.ts) can only exercise what the seeded
 * curriculum allows, and the dev track has FOUR paths — too few to overflow a cap of
 * two past and three future. Proving the caps there was impossible, and a cap
 * "verified" against a track that cannot overflow it is not verified at all.
 *
 * So the caps are proved here, against synthetic tracks of any length, with no
 * browser and no database. Fast, deterministic, and it fails the moment someone
 * widens the Journey back into a curriculum browser.
 */
import { test, expect } from "@playwright/test"
import { splitJourney, PAST_CAP, FUTURE_CAP, type JourneyStop } from "../src/domains/learning/lib/journey-editorial"

const stop = (name: string, completed: boolean): JourneyStop => ({
  path: name.toLowerCase().replace(/\s+/g, "-"), name, done: completed ? 6 : 0, total: 6, completed,
})

/** A CONTENT GAP: a required stop Praxis has no lesson for yet — `total === 0`, always
 *  `completed: false` (there is nothing to finish). Never a valid chapter (2026-08-27). */
const gap = (name: string): JourneyStop => ({
  path: name.toLowerCase().replace(/\s+/g, "-"), name, done: 0, total: 0, completed: false,
})

/** A long track: eight finished stops, a chapter, then eight untouched ones. */
function longTrack() {
  return [
    ...Array.from({ length: 8 }, (_, i) => stop(`Done ${i + 1}`, true)),
    stop("The Chapter", false),
    ...Array.from({ length: 8 }, (_, i) => stop(`Ahead ${i + 1}`, false)),
  ]
}

test.describe("Journey editorial model (ADR 0031 Am.2)", () => {
  test("CL-4: a long track is collapsed to the neighbourhood, never enumerated", () => {
    const { past, current, future } = splitJourney(longTrack(), "The Chapter")

    expect(past.length, "past is capped").toBe(PAST_CAP)
    expect(future.length, "future is capped").toBe(FUTURE_CAP)
    expect(current?.name).toBe("The Chapter")
    // 17 stops in, 6 rendered. v1 rendered all 17 — this single assertion is the one
    // that would have stopped the regression reaching production.
    expect(past.length + 1 + future.length).toBeLessThan(longTrack().length)
  })

  test("CL-4: the past keeps the MOST RECENT wins, in curriculum order", () => {
    const { past } = splitJourney(longTrack(), "The Chapter")
    // Freshest nearest the chapter — the spine still reads top-to-bottom, so the
    // selection takes the last two rather than reversing them for display.
    expect(past.map((s) => s.name)).toEqual(["Done 7", "Done 8"])
  })

  test("CL-1: an untouched stop that SORTS earlier is future, never history", () => {
    // The exact shape the owner caught: a skipped path sitting before the chapter.
    const track = [
      stop("Finished", true),
      stop("Skipped", false), // never opened, yet earlier in the syllabus
      stop("The Chapter", false),
      stop("Later", false),
    ]
    const { past, future } = splitJourney(track, "The Chapter")

    expect(past.map((s) => s.name), "only finished work may be shown as history").toEqual(["Finished"])
    expect(future.map((s) => s.name), "the skipped stop is road ahead").toEqual(["Skipped", "Later"])
    expect(past.every((s) => s.completed), "every past stop is completed").toBe(true)
  })

  test("CL-1: nothing is credited to a learner who has finished nothing", () => {
    const track = [stop("A", false), stop("B", false), stop("C", false)]
    const { past, current } = splitJourney(track, null)
    expect(past, "a learner with no completions has no history").toEqual([])
    expect(current?.name, "the chapter is their first unfinished stop").toBe("A")
  })

  test("CL-6: a chapter is chosen even when every stop is finished", () => {
    const track = [stop("A", true), stop("B", true)]
    const { current, past, future } = splitJourney(track, null)
    // Falls back to the last stop rather than returning null: a Journey with no
    // chapter is an invalid state, and the component throws on it.
    expect(current?.name).toBe("B")
    expect(past.map((s) => s.name)).toEqual(["A"])
    expect(future).toEqual([])
  })

  test("an empty track yields no chapter — the only legitimate null", () => {
    expect(splitJourney([], null).current).toBeNull()
  })

  test("2026-08-27: a content gap is never chosen as the chapter, even when it sorts first", () => {
    // The actual incident: "Agentic AI" (a required skill Praxis has no lesson for) sorted
    // before "Error Handling" (a real, actionable lesson) and became the hero chapter, while
    // "Today" one line below still described Error Handling — two different stories on one
    // screen. A content gap has nothing to continue into and must never be the chapter.
    const track = [gap("Agentic AI"), stop("Error Handling", false), gap("REST Resource Design")]
    const { current, future } = splitJourney(track, null)
    expect(current?.name, "the first ACTIONABLE stop is the chapter, not the first stop").toBe("Error Handling")
    expect(future.map((s) => s.name)).toContain("Agentic AI")
  })

  test("2026-08-27: a track of ONLY content gaps still chooses a chapter, never crashes", () => {
    const track = [gap("Agentic AI"), gap("Vector Databases")]
    const { current } = splitJourney(track, null)
    expect(current?.name, "no actionable stop exists — fall back rather than return null").toBe("Agentic AI")
  })
})
