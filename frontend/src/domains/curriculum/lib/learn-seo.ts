/*
 * Praxis924 — titles, descriptions and structured data for the public learn pages.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import type { Metadata } from "next"
import { SITE_NAME, absoluteUrl } from "@/shared/lib/site"
import type { BrowseView } from "../api/content-server"
import type { LearnerLesson, LessonContext, ProjDomainNode } from "../api/content-service"

const MAX_DESCRIPTION = 160

/** Markdown to one plain line, cut at a word so it fits a search result. */
function toDescription(markdown: string): string {
  const text = markdown
    .replace(/\[([^\]]+)\]\([^)]*\)/g, "$1")
    .replace(/\*\*|`/g, "")
    .replace(/\s+/g, " ")
    .trim()
  if (text.length <= MAX_DESCRIPTION) return text
  return `${text.slice(0, MAX_DESCRIPTION - 1).replace(/\s+\S*$/, "").replace(/[,;:.]$/, "")}…`
}

/** Next replaces `openGraph` wholesale instead of merging it, so the site image and name
 *  have to be repeated here or the link preview loses its picture. */
export function learnMetadata(title: string, description: string, path: string, type: "website" | "article" = "website"): Metadata {
  const image = "/opengraph-image"
  return {
    title,
    description,
    alternates: { canonical: path },
    openGraph: { type, siteName: SITE_NAME, title, description, url: path, locale: "en_US", images: [image] },
    twitter: { card: "summary_large_image", title, description, images: [image] },
  }
}

/** "State" alone says nothing in a search result; "State in React" does. Generic
 *  specialization names fall back to the technology. */
function lessonTitle(lesson: LearnerLesson, ctx: LessonContext | null): string {
  const domain = ctx?.ancestry.domain?.name
  const technology = ctx?.ancestry.technology?.name
  const subject = domain && !/fundamentals$|^core$/i.test(domain) ? domain : technology
  if (!subject || lesson.title.toLowerCase().includes(subject.toLowerCase())) return lesson.title
  return `${lesson.title} in ${subject}`
}

function lessonDescription(lesson: LearnerLesson): string {
  // Every generated lesson opens with a one-sentence TL;DR, which is already the answer
  // a searcher wants. `summary` is empty on nearly all of them.
  const tldr = lesson.sections[0]?.content?.match(/^>\s*\*\*TL;DR:?\*\*:?\s*(.+)$/m)?.[1]
  return toDescription(tldr || lesson.summary || `${lesson.title}: a free lesson with examples and practice questions.`)
}

export function lessonMetadata(lesson: LearnerLesson, ctx: LessonContext | null): Metadata {
  return learnMetadata(lessonTitle(lesson, ctx), lessonDescription(lesson), `/learn/lessons/${lesson.id}`, "article")
}

export function lessonJsonLd(lesson: LearnerLesson, ctx: LessonContext | null) {
  const url = absoluteUrl(`/learn/lessons/${lesson.id}`)
  const tech = ctx?.ancestry.technology
  const trail = [
    { name: "Learn", item: absoluteUrl("/learn") },
    ...(tech ? [{ name: tech.name, item: absoluteUrl(`/learn/${tech.slug}`) }] : []),
    { name: lesson.title, item: url },
  ]
  return {
    "@context": "https://schema.org",
    "@graph": [
      {
        "@type": "LearningResource",
        name: lessonTitle(lesson, ctx),
        description: lessonDescription(lesson),
        url,
        learningResourceType: "Lesson",
        educationalLevel: lesson.level,
        inLanguage: "en",
        dateModified: lesson.updated_at,
        isAccessibleForFree: true,
        provider: { "@type": "Organization", name: SITE_NAME, url: absoluteUrl("/") },
      },
      {
        "@type": "BreadcrumbList",
        itemListElement: trail.map((t, i) => ({ "@type": "ListItem", position: i + 1, ...t })),
      },
    ],
  }
}

const countLessons = (nodes: ProjDomainNode[]): number => nodes.reduce((n, d) => n + d.lesson_count, 0)
const lessons = (n: number) => `${n} ${n === 1 ? "lesson" : "lessons"}`

export function browseMetadata(view: BrowseView, path: string): Metadata {
  if (view.kind === "tree") {
    const { technology, domains } = view.data
    return learnMetadata(
      `Learn ${technology.name}`,
      toDescription(`Free ${technology.name} course with ${lessons(countLessons(domains))} and practice questions. Covers ${domains.map((d) => d.name).join(", ")}.`),
      path,
    )
  }
  const tech = view.data.breadcrumb[0]?.name
  const { name } = view.data
  const title = !tech || name.toLowerCase().includes(tech.toLowerCase()) ? name : `${name} in ${tech}`
  if (view.kind === "domain") {
    const topics = [...view.data.paths, ...view.data.children].map((x) => x.name).join(", ")
    return learnMetadata(title, toDescription(`Free lessons and practice questions on ${title}: ${topics}.`), path)
  }
  const outcome = (view.data.learning_outcome || view.data.description || "").split(";").map((s) => s.trim()).filter(Boolean).join(". ")
  return learnMetadata(title, toDescription(`${lessons(view.data.lesson_count)} with practice questions. ${outcome}`), path)
}
