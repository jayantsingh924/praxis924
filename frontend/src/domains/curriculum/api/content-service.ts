/*
 * Praxis924 — learner-facing (public) content API client.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import { apiClient } from "@/shared/api/api-client"
import type {
  Technology,
  ContentSummary,
  LessonSection,
  Exercise,
  Citation,
} from "../types"

export interface GlossaryEntry {
  term: string
  definition: string
}

// ---- Learner Projection (frozen contract, learner-projection.md §1): the server projects the
// canonical hierarchy; these types render it verbatim — the client never groups. ----
export interface ProjPathSummary {
  id: string
  slug: string
  name: string
  description: string
  learning_outcome: string
  learning_level: string | null
  lesson_count: number
  completed_count: number
  pct: number
}
export interface ProjDomainNode {
  slug: string
  name: string
  kind: string | null
  icon: string | null
  children: ProjDomainNode[]
  paths: ProjPathSummary[]
  lesson_count: number
}
export interface Crumb {
  level?: string
  slug: string
  name: string
}
export interface ProjDomainTree {
  technology: { slug: string; name: string; icon: string | null }
  domains: ProjDomainNode[]
  breadcrumb: Crumb[]
}
export interface ProjDomain {
  slug: string
  name: string
  kind: string | null
  is_leaf: boolean
  children: ProjDomainNode[]
  paths: ProjPathSummary[]
  breadcrumb: Crumb[]
}
export interface ProjLessonRef {
  id: string
  slug: string
  title: string
  level: string
  order_index: number
  completed: boolean
}
export interface ProjPath extends ProjPathSummary {
  lessons: ProjLessonRef[]
  breadcrumb: Crumb[]
}
export interface LessonContext {
  ancestry: {
    technology: Crumb | null
    domain: Crumb | null
    framework: Crumb | null
    path: Crumb | null
    lesson: { slug: string; name: string; id: string }
  }
  lessons: { id: string; slug: string; title: string; completed: boolean }[]
  prev: { id: string; slug: string; title: string; completed: boolean } | null
  next: { id: string; slug: string; title: string; completed: boolean } | null
}
export interface SearchResult extends ContentSummary {
  breadcrumb: Crumb[]
}
export interface ResolvedFramework {
  tech_slug: string
  domain_path: string
  path_slug: string
}

export interface LearnerLesson extends ContentSummary {
  sections: LessonSection[]
  exercises: Exercise[]
  citations: Citation[]
  glossary: GlossaryEntry[]
  /** Learner-language feature. `true` = a translation was served but was made
   *  against an older version of the English source (stale); `false` = served
   *  and current; `null`/`undefined` = served in English (no translation involved). */
  translation_stale?: boolean | null
}

export interface TutorMessage {
  role: "user" | "assistant"
  content: string
}

export interface ChallengeExample {
  input: string
  output: string
  explanation?: string | null
}

/** A persisted challenge question (list view) + the caller's solve stats. */
export interface ChallengeSummary {
  id: string
  title: string
  difficulty: string                 // "Easy" | "Medium" | "Hard"
  topics: string[]
  blurb: string
  solved: boolean
  attempts: number
}

export interface GradeScores {
  correctness: number
  complexity: number
  style: number
}

export interface ChallengeAttempt {
  id: string
  is_submit: boolean
  passed: boolean
  feedback: string
  scores?: GradeScores | null
  created_at: string
}

export interface RunResult {
  ok: boolean
  stdout: string
  stderr: string
  exit_code: number
  error?: string | null
}

export interface CodingChallenge {
  id: string
  title: string
  description: string
  starting_code: string
  difficulty: string                 // "Easy" | "Medium" | "Hard"
  topics: string[]
  examples: ChallengeExample[]
  constraints: string[]
  hints: string[]
  follow_up?: string | null
  solved: boolean
}

export interface GradeResult {
  passed: boolean
  feedback: string
  scores?: GradeScores | null
  solved?: boolean
}

export interface InterviewTurn {
  done: boolean
  qnum: number
  total: number
  message?: string | null
  score?: number | null
  feedback?: string | null
}

export const contentService = {
  search: (q: string): Promise<SearchResult[]> =>
    apiClient.get("/content/search", { params: { q } }).then((r) => r.data),
  // Learner Projection (canonical hierarchy, server-projected)
  getDomainTree: (techSlug: string): Promise<ProjDomainTree> =>
    apiClient.get(`/content/technologies/${techSlug}/domains`).then((r) => r.data),
  getDomain: (techSlug: string, domainPath: string): Promise<ProjDomain> =>
    apiClient.get(`/content/domains/${techSlug}/${domainPath}`).then((r) => r.data),
  getPath: (techSlug: string, fullPath: string): Promise<ProjPath> =>
    apiClient.get(`/content/paths/${techSlug}/${fullPath}`).then((r) => r.data),
  getLessonContext: (lessonId: string): Promise<LessonContext> =>
    apiClient.get(`/content/lessons/${lessonId}/context`).then((r) => r.data),
  resolveFramework: (fwId: string): Promise<ResolvedFramework> =>
    apiClient.get(`/content/frameworks/${fwId}/resolve`).then((r) => r.data),
  /** `eligibleFor: "onboarding"` keeps only tracks with enough published lessons to offer
   *  (server rule, `ONBOARDING_MIN_TRACK_LESSONS`; fix-first-learner-onboarding D10). */
  listTechnologies: (opts?: { eligibleFor?: "onboarding" }): Promise<Technology[]> =>
    apiClient.get("/content/technologies", {
      params: opts?.eligibleFor ? { eligible_for: opts.eligibleFor } : undefined,
    }).then((r) => r.data),
  // listFrameworks (flat tech-wide list, /technologies/{slug}/frameworks) is REMOVED —
  // it skipped the Domain tier; Browse/Search/Resume all read the projection endpoints.
  // Pickers that need "every learning path under a technology" derive it from the
  // projection tree instead (flattening for a <select> is a picker, not a hierarchy render):
  listLearnerPaths: async (techSlug: string): Promise<{ id: string; name: string }[]> => {
    const tree: ProjDomainTree = await apiClient
      .get(`/content/technologies/${techSlug}/domains`)
      .then((r) => r.data)
    const out: { id: string; name: string }[] = []
    const walk = (nodes: ProjDomainNode[]) => {
      for (const n of nodes) {
        for (const p of n.paths) out.push({ id: p.id, name: p.name })
        walk(n.children)
      }
    }
    walk(tree.domains)
    return out
  },
  listLessons: (fwId: string): Promise<ContentSummary[]> =>
    apiClient.get(`/content/frameworks/${fwId}/items`).then((r) => r.data),
  getLesson: (lessonId: string): Promise<LearnerLesson> =>
    apiClient.get(`/content/items/${lessonId}`).then((r) => r.data),
  listChallenges: (lessonId: string): Promise<ChallengeSummary[]> =>
    apiClient.get(`/content/items/${lessonId}/challenges`).then((r) => r.data),
  getChallenge: (lessonId: string, challengeId: string): Promise<CodingChallenge> =>
    apiClient.get(`/content/items/${lessonId}/challenges/${challengeId}`).then((r) => r.data),
  gradeChallenge: (lessonId: string, challengeId: string, code: string, submit: boolean): Promise<GradeResult> =>
    apiClient
      .post(`/content/items/${lessonId}/challenges/${challengeId}/grade`, { code, submit })
      .then((r) => r.data),
  listAttempts: (lessonId: string, challengeId: string): Promise<ChallengeAttempt[]> =>
    apiClient.get(`/content/items/${lessonId}/challenges/${challengeId}/attempts`).then((r) => r.data),
  runCode: (code: string, stdin = ""): Promise<RunResult> =>
    apiClient.post(`/content/run-code`, { code, stdin }).then((r) => r.data),
  interviewTurn: (subject: string, level: string, history: TutorMessage[]): Promise<InterviewTurn> =>
    apiClient.post(`/interview/turn`, { subject, level, history }).then((r) => r.data),
}
