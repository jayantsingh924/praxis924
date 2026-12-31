/*
 * Praxis924 — mock interview API client.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import { apiClient } from "@/shared/api/api-client"

export type QuestionKind = "yes_no" | "mcq" | "fill_blank" | "explain" | "coding"
export type RoundKey = "quick" | "fill" | "explain" | "coding"
export type Verdict = "ready" | "close" | "practice" | "revise"

export interface InterviewTrack {
  technology_id: string
  name: string
  completed: number
  total: number
  paths: { framework_id: string; name: string; completed: number; total: number }[]
}

export interface InterviewQuestion {
  id: string
  kind: QuestionKind
  prompt: string
  /** yes_no only: the answer somebody gave. Is it right? */
  claim: string | null
  options: string[]
  language: string | null
  starter_code: string | null
  follow_up: boolean
}

export interface InterviewReview extends InterviewQuestion {
  lesson_id: string
  lesson_title: string
  response: string | null
  skipped: boolean
  score: number
  answer: string | null
  explanation: string | null
  key_points: string[]
  feedback: string | null
}

export interface InterviewSummary {
  id: string
  subject: string
  status: "in_progress" | "completed" | "abandoned"
  total_questions: number
  answered_questions: number
  score: number | null
  created_at: string
}

export interface InterviewSession extends InterviewSummary {
  level: string
  /** An old chat-style interview: only `transcript`, `score` and `feedback` are filled. */
  legacy: boolean
  rounds: { key: RoundKey; total: number; answered: number; score: number | null }[]
  current: InterviewQuestion | null
  verdict: Verdict | null
  feedback: string | null
  topics: { lesson_id: string; title: string; score: number }[]
  items: InterviewReview[]
  transcript: { role: "assistant" | "user"; content: string }[]
}

export const interviewService = {
  options: (): Promise<InterviewTrack[]> => apiClient.get("/interview/options").then((r) => r.data),
  start: (technologyId: string, pathId: string | null): Promise<InterviewSession> =>
    apiClient.post("/interview/sessions", { technology_id: technologyId, framework_id: pathId }).then((r) => r.data),
  answer: (sessionId: string, questionId: string, response: string): Promise<InterviewSession> =>
    apiClient.post(`/interview/sessions/${sessionId}/questions/${questionId}/answer`, { response }).then((r) => r.data),
  skip: (sessionId: string, questionId: string): Promise<InterviewSession> =>
    apiClient.post(`/interview/sessions/${sessionId}/questions/${questionId}/answer`, { skip: true }).then((r) => r.data),
  abandon: (sessionId: string): Promise<void> =>
    apiClient.post(`/interview/sessions/${sessionId}/abandon`).then(() => undefined),
  list: (): Promise<InterviewSummary[]> => apiClient.get("/interview/sessions").then((r) => r.data),
  get: (sessionId: string): Promise<InterviewSession> => apiClient.get(`/interview/sessions/${sessionId}`).then((r) => r.data),
}
