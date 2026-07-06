/*
 * Praxis924 — learner-facing (public) content API client.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
import { apiClient } from "./api-client"
import type {
  Technology,
  Framework,
  ContentSummary,
  LessonSection,
  Exercise,
  Citation,
} from "./admin-service"

export interface LearnerLesson extends ContentSummary {
  sections: LessonSection[]
  exercises: Exercise[]
  citations: Citation[]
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

/** A proposed challenge question (list view); the full problem is generated on selection. */
export interface ChallengeSummary {
  title: string
  difficulty: string                 // "Easy" | "Medium" | "Hard"
  topics: string[]
  blurb: string
}

export interface CodingChallenge {
  title: string
  description: string
  starting_code: string
  difficulty: string                 // "Easy" | "Medium" | "Hard"
  topics: string[]
  examples: ChallengeExample[]
  constraints: string[]
  hints: string[]
  follow_up?: string | null
}

export interface GradeResult {
  passed: boolean
  feedback: string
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
  search: (q: string): Promise<ContentSummary[]> =>
    apiClient.get("/content/search", { params: { q } }).then((r) => r.data),
  listTechnologies: (): Promise<Technology[]> =>
    apiClient.get("/content/technologies").then((r) => r.data),
  listFrameworks: (techSlug: string): Promise<Framework[]> =>
    apiClient.get(`/content/technologies/${techSlug}/frameworks`).then((r) => r.data),
  listLessons: (fwId: string): Promise<ContentSummary[]> =>
    apiClient.get(`/content/frameworks/${fwId}/items`).then((r) => r.data),
  getLesson: (lessonId: string): Promise<LearnerLesson> =>
    apiClient.get(`/content/items/${lessonId}`).then((r) => r.data),
  askTutor: (lessonId: string, query: string, history: TutorMessage[]): Promise<{ answer: string }> =>
    apiClient.post(`/content/items/${lessonId}/tutor`, { query, history }).then((r) => r.data),
  listChallenges: (lessonId: string): Promise<ChallengeSummary[]> =>
    apiClient.get(`/content/items/${lessonId}/challenges`).then((r) => r.data),
  getChallenge: (lessonId: string, pick?: ChallengeSummary): Promise<CodingChallenge> =>
    apiClient
      .get(`/content/items/${lessonId}/challenge`, {
        params: pick ? { title: pick.title, difficulty: pick.difficulty, hint: pick.blurb || undefined } : undefined,
      })
      .then((r) => r.data),
  gradeCode: (lessonId: string, challenge: string, code: string): Promise<GradeResult> =>
    apiClient.post(`/content/items/${lessonId}/grade`, { challenge, code }).then((r) => r.data),
  interviewTurn: (subject: string, level: string, history: TutorMessage[]): Promise<InterviewTurn> =>
    apiClient.post(`/interview/turn`, { subject, level, history }).then((r) => r.data),
}
