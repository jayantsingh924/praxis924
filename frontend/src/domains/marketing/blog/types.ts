/*
 * Praxis924 — build-journal post shape. One post = one file in ./posts, holding the
 * article AND its Instagram slides, so the two are written (and reviewed) together.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */

export const TOPICS = ["Learning", "Lucy", "Practice", "Engineering"] as const
export type Topic = (typeof TOPICS)[number]

/** Poses available as PNG in ../share/assets (Satori cannot decode the app's WebP files). */
export type LucyPose =
  | "welcome" | "teaching" | "thinking" | "focus" | "curious" | "success" | "encouraging"

/** The middle slides. Cover, takeaway and closing slides are built from the post itself. */
export type Slide =
  | { kind: "statement"; label: string; title: string; body: string }
  | { kind: "steps"; title: string; steps: { title: string; body: string }[] }
  | { kind: "flow"; title: string; nodes: { title: string; note: string }[] }
  | {
      kind: "compare"
      title: string
      before: { label: string; points: string[] }
      after: { label: string; points: string[] }
    }
  | { kind: "code"; title: string; file: string; code: string; note: string }

export type BlogPost = {
  slug: string
  /** ISO date the feature shipped (from git history). */
  date: string
  topic: Topic
  title: string
  summary: string
  /** Cover-slide headline. Shorter and blunter than the title: it has to stop a scroll. */
  hook: string
  lucy: LucyPose
  slides: Slide[]
  /** The idea a reader can reuse in their own project. Shown on the page and as a slide. */
  takeaway: string
  /** Instagram caption body. Link and hashtags are appended by buildCaption(). */
  caption: string
  tags: string[]
  /** Where to try the feature, when a learner can reach it. */
  tryIt?: { href: string; label: string }
  /** Markdown. Use ~~~ for code fences so the template literal needs no escaping. */
  article: string
}

/** What list views need. Kept separate so article bodies never reach a client bundle. */
export type PostCard = Pick<BlogPost, "slug" | "date" | "topic" | "title" | "summary"> & {
  dateLabel: string
  readMins: number
}
