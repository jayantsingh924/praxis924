// Praxis924 — the Journey Explorer's model (ADR 0031 Am.3/Am.4, fold 2). © 2026 Jayant Singh. Licensed under the MIT License; see LICENSE.

/**
 * Fold 2's editorial model — and it is deliberately the OPPOSITE of fold 1's.
 *
 * The story (fold 1) is capped at 2 past / 1 chapter / 3 future because a story with
 * seventeen stops is a syllabus. The explorer exists to be EXHAUSTIVE: start to end,
 * every path, every lesson, nothing collapsed away. ADR 0031 Am.3 R4 states this
 * explicitly, because the obvious mistake for whoever touches this next is to "apply
 * CL-4 for consistency" and quietly delete the explorer's whole reason to exist.
 *
 * Both models live in code, apart from their components, for the same reason: a
 * surface that renders its payload one-to-one has no editorial layer, and that is how
 * fold 1 became a curriculum browser in the first place.
 *
 * Source of truth is /roadmap — it already carries sequential unlock (completed /
 * active / locked) and lesson ids. This module reshapes it into paths; it does not
 * re-derive status, because the Journey Authority owns that.
 */

export type LessonNode = {
  id: string
  lessonId: string | null
  title: string
  kind: string
  tag?: string
  completed: boolean
}

export type PathNode = {
  slug: string
  name: string
  identity: string
  identityFuture: string
  lessons: LessonNode[]
  done: number
  total: number
  /** Mirrors /roadmap's own sequential unlock — NEVER re-derived here. */
  state: "completed" | "current" | "locked"
  /** Fires when this path is finished: the capability it proves. */
  milestone: string
}

type RoadmapTask = { id: string; title: string; type?: string; tag?: string; status?: string; lesson_id?: string }
type RoadmapWeek = { id: string; title: string; path_slug?: string; status?: string; tasks?: RoadmapTask[] }
type JourneyStop = { path: string; name: string; identity?: string; identity_future?: string; completed: boolean }

/**
 * Reshape weeks into paths. A path spans several weeks ("… · part 2"), so weeks are
 * folded by `path_slug` and their lessons concatenated in order.
 *
 * `journey` (the Learner State Model) supplies ORDER and the owner-authored identity
 * lines; /roadmap supplies lessons and status. Neither is re-derived here.
 */
export function buildExplorer(weeks: RoadmapWeek[], journey: JourneyStop[], currentPathName: string | null): PathNode[] {
  const bySlug = new Map<string, RoadmapTask[]>()
  const statesBySlug = new Map<string, string[]>()
  for (const w of weeks ?? []) {
    if (!w.path_slug) continue
    const acc = bySlug.get(w.path_slug) ?? []
    acc.push(...(w.tasks ?? []))
    bySlug.set(w.path_slug, acc)
    const st = statesBySlug.get(w.path_slug) ?? []
    st.push(w.status ?? "locked")
    statesBySlug.set(w.path_slug, st)
  }

  // ORDER COMES FROM /roadmap, not from the journey.
  //
  // Both describe the same paths but sequence them differently: `journey` is canonical
  // curriculum order, /roadmap is the order this learner will actually walk. Taking
  // order from one and status from the other put a LOCKED path above a COMPLETED one —
  // a road that reads backwards. Sequence and status must come from the same source or
  // they will disagree, and here that source is the plan the learner is following.
  // `journey` still supplies the owner-authored identity lines; a path it names but the
  // roadmap does not is appended rather than dropped.
  const byPath = new Map((journey ?? []).map((s) => [s.path, s]))
  const ordered: JourneyStop[] = []
  for (const slug of Array.from(bySlug.keys())) {
    ordered.push(byPath.get(slug) ?? { path: slug, name: slug.replace(/-/g, " "), completed: false })
  }
  for (const s of journey ?? []) {
    if (!bySlug.has(s.path)) ordered.push(s)
  }

  const nodes: PathNode[] = ordered.map((stop) => {
    const tasks = bySlug.get(stop.path) ?? []
    const lessons: LessonNode[] = tasks.map((t) => ({
      id: t.id,
      lessonId: t.lesson_id ?? null,
      title: t.title,
      kind: t.type ?? "Lesson",
      tag: t.tag,
      completed: t.status === "completed",
    }))
    const done = lessons.filter((l) => l.completed).length
    return {
      slug: stop.path,
      name: stop.name,
      identity: stop.identity ?? "",
      identityFuture: stop.identity_future ?? "",
      lessons,
      done,
      total: lessons.length,
      state: "locked",
      // The milestone is the capability the path proves — the owner-authored identity
      // line, not an invented label like "Foundation Complete". Absent line ⇒ no
      // milestone rendered (Article V: absence is silence, never filler).
      milestone: stop.identity ?? "",
    }
  })

  // Lock state is READ from /roadmap, not recomputed. The backend already runs
  // sequential unlock (`_recompute_weeks`), and a second implementation here would be
  // a rival deriver — the exact defect class that produced the positional-past bug.
  // A path is completed when all its weeks are; current when any week is active;
  // otherwise it carries whatever the backend said.
  nodes.forEach((n) => {
    const st = statesBySlug.get(n.slug) ?? []
    if (st.length && st.every((s) => s === "completed")) n.state = "completed"
    else if (st.some((s) => s === "active")) n.state = "current"
    else n.state = "locked"
  })

  // The chapter the story is telling must read as current here too — the two folds
  // may never disagree about where the learner is standing.
  if (currentPathName) {
    const named = nodes.find((n) => n.name === currentPathName)
    if (named && named.state !== "completed") named.state = "current"
  }

  return nodes
}

/** Totals for "where am I / what's left", counted once so no consumer re-counts. */
export function explorerTotals(nodes: PathNode[]) {
  const total = nodes.reduce((a, n) => a + n.total, 0)
  const done = nodes.reduce((a, n) => a + n.done, 0)
  return { total, done, remaining: Math.max(0, total - done), pct: total ? Math.round((done / total) * 100) : 0 }
}

/**
 * "How long remains", or nothing at all.
 *
 * Returns null while capacity is still warming up. A learner with three days of
 * history has no observable pace, and a confident-sounding "5 weeks remaining" built
 * on that is exactly the fabrication Article V and JS-9 forbid — silence is the
 * correct output, not a default.
 */
export function remainingWeeks(remaining: number, lessonsPerActiveWeek: number, confidence: string): number | null {
  if (confidence !== "confident" || lessonsPerActiveWeek <= 0 || remaining <= 0) return null
  return Math.max(1, Math.ceil(remaining / lessonsPerActiveWeek))
}
