/*
 * Praxis924 — e2e content discovery, in ONE place.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * WHY THIS FILE EXISTS: two specs each carried their own copy of this walk, and both
 * walked `/content/technologies/{slug}/tree` — a route REMOVED by the canonical-hierarchy
 * migration (the same change that deleted the flat frameworks list, CLAUDE.md 2026-07-26).
 * The copies went unnoticed because runs pinned DEMO_LESSON_ID, so the dead walk was never
 * exercised. The first run without a pin failed in setup and reported nothing about the
 * feature under test.
 *
 * One implementation, for exactly the reason the Journey Authority has one: two copies of
 * a derivation drift, and the drift surfaces at the worst moment.
 *
 * THE REAL SHAPE (verified against the running API, not assumed):
 *   /content/technologies                      -> [{slug}]
 *   /content/technologies/{slug}/domains       -> {domains: [{slug, children[], paths[]}]}
 *   /content/frameworks/{path.id}/items        -> [{id}]
 *   /content/items/{id}                        -> {exercises: [{id, exercise_type, answer}]}
 *
 * Domains are a TREE (branch or leaf, never both — design D9), so this recurses through
 * `children` instead of assuming one level.
 */

/**
 * KNOWN e2e CONSTRAINT — registration is rate-limited at 20 per IP per 60 minutes
 * (`REGISTER_MAX_PER_IP` / `REGISTER_WINDOW_MINUTES`). That is the app's anti-abuse guard
 * working correctly, not a bug, but a suite that mints a fresh learner per check will hit
 * it after ~20 runs and then fail with `register failed: 429` — a failure that looks
 * nothing like its cause.
 *
 * Locally: `docker compose exec redis redis-cli --scan --pattern "auth:register:*"` and
 * delete the keys. Do NOT relax the production limit to make tests pass.
 *
 * Tracked with the deterministic-CI work in docs/backlog.md 0b.
 */

const API = process.env.API_URL || "http://localhost:8000/api/v1"

export type DemoExercise = { id: string; answer: string }

type DomainNode = { paths?: { id: string }[]; children?: DomainNode[] }

/**
 * A published lesson with at least `minGradeable` MCQ/fill-blank questions.
 *
 * Carries each question's real answer text: a walkthrough must answer the way a learner
 * does (the stored answer IS one of the options), or it exercises a path no learner can
 * reach.
 */
export async function findQuizLesson(
  token: string,
  minGradeable = 2,
): Promise<{ lessonId: string; exercises: DemoExercise[] }> {
  const auth = { Authorization: `Bearer ${token}` }
  const get = async (path: string) => {
    const r = await fetch(`${API}${path}`, { headers: auth })
    return r.ok ? r.json() : null
  }

  const gradeable = async (lessonId: string): Promise<DemoExercise[] | null> => {
    const lesson = await get(`/content/items/${lessonId}`)
    const ex = (lesson?.exercises ?? []).filter(
      (e: { exercise_type: string }) => e.exercise_type === "mcq" || e.exercise_type === "fill_blank",
    )
    return ex.length >= minGradeable
      ? ex.map((e: { id: string; answer: string }) => ({ id: e.id, answer: e.answer }))
      : null
  }

  // An explicit pin still wins — but it is VERIFIED, never trusted. A pin that no longer
  // has enough questions falls through to discovery instead of failing the suite for a
  // reason that has nothing to do with the code under test.
  const pinned = process.env.DEMO_LESSON_ID
  if (pinned) {
    const ex = await gradeable(pinned)
    if (ex) return { lessonId: pinned, exercises: ex }
  }

  const collectPaths = (nodes: DomainNode[] = []): string[] =>
    nodes.flatMap((n) => [...(n.paths ?? []).map((p) => p.id), ...collectPaths(n.children)])

  for (const tech of (await get("/content/technologies")) ?? []) {
    const tree = await get(`/content/technologies/${tech.slug}/domains`)
    for (const pathId of collectPaths(tree?.domains)) {
      for (const item of (await get(`/content/frameworks/${pathId}/items`)) ?? []) {
        const ex = await gradeable(item.id)
        if (ex) return { lessonId: item.id, exercises: ex }
      }
    }
  }

  throw new Error(
    `No published lesson with >= ${minGradeable} gradeable questions was reachable through ` +
      "the learner routes. Check the stack has seeded, published content — this is a " +
      "fixture failure, NOT a failure of the feature under test.",
  )
}
