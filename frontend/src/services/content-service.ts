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

export interface GlossaryEntry {
  term: string
  definition: string
}

/** localStorage key for the last lesson opened — powers the "Continue" shortcut
 * on the Library home page. Just a `{id, title}` pointer, not real progress data. */
export const LAST_LESSON_KEY = "learn.lastLesson"

export interface LearnerLesson extends ContentSummary {
  sections: LessonSection[]
  exercises: Exercise[]
  citations: Citation[]
  glossary: GlossaryEntry[]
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
  search: (q: string): Promise<ContentSummary[]> =>
    apiClient.get("/content/search", { params: { q } }).then((r) => r.data),
  listTechnologies: (): Promise<Technology[]> =>
    apiClient.get("/content/technologies").then((r) => r.data),
  listFrameworks: (techSlug: string): Promise<Framework[]> =>
    apiClient.get(`/content/technologies/${techSlug}/frameworks`).then((r) => r.data),
  getFramework: (fwId: string): Promise<Framework> =>
    apiClient.get(`/content/frameworks/${fwId}`).then((r) => r.data),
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
