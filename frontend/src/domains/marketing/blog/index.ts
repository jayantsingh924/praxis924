/*
 * Praxis924 — the build journal's posts, newest first. Import this from SERVER code only:
 * it carries every article body. Client components take PostCard props instead.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import type { BlogPost, PostCard } from "./types"
import { onboarding } from "./posts/onboarding"
import { llmTracing } from "./posts/llm-tracing"
import { goalToRoadmap } from "./posts/goal-to-roadmap"
import { mockInterview } from "./posts/mock-interview"
import { hinglishLessons } from "./posts/hinglish-lessons"
import { diagnostic } from "./posts/diagnostic"
import { contentGaps } from "./posts/content-gaps"
import { quizFeedback } from "./posts/quiz-feedback"
import { weeklyPlan } from "./posts/weekly-plan"
import { lessonDrafts } from "./posts/lesson-drafts"
import { todaysMission } from "./posts/todays-mission"
import { oneNextStep } from "./posts/one-next-step"
import { lucyEvidence } from "./posts/lucy-evidence"
import { codingChallenges } from "./posts/coding-challenges"
import { directMessages } from "./posts/direct-messages"
import { lucy } from "./posts/lucy"
import { offlinePractice } from "./posts/offline-practice"
import { aiLessonGeneration } from "./posts/ai-lesson-generation"

const POSTS: BlogPost[] = [
  onboarding, llmTracing, goalToRoadmap, mockInterview, hinglishLessons, diagnostic,
  contentGaps, quizFeedback, weeklyPlan, lessonDrafts, todaysMission, oneNextStep,
  lucyEvidence, codingChallenges, directMessages, lucy, offlinePractice, aiLessonGeneration,
]

/** Stable sort: posts sharing a date keep the order above. */
export const BLOG_POSTS: BlogPost[] = [...POSTS].sort((a, b) => b.date.localeCompare(a.date))

export function getPost(slug: string): BlogPost | undefined {
  return BLOG_POSTS.find((p) => p.slug === slug)
}

export function adjacentPosts(slug: string): { newer?: BlogPost; older?: BlogPost } {
  const i = BLOG_POSTS.findIndex((p) => p.slug === slug)
  return i === -1 ? {} : { newer: BLOG_POSTS[i - 1], older: BLOG_POSTS[i + 1] }
}

export function toCard(post: BlogPost): PostCard {
  const { slug, date, topic, title, summary, article } = post
  return {
    slug, date, topic, title, summary,
    // Pinned to UTC: a bare ISO date parses as UTC midnight, so a server west of it
    // would otherwise print the day before.
    dateLabel: new Date(date).toLocaleDateString("en-US", {
      month: "short", day: "numeric", year: "numeric", timeZone: "UTC",
    }),
    readMins: Math.max(1, Math.round(article.trim().split(/\s+/).length / 200)),
  }
}
