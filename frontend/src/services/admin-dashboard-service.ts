/*
 * Praxis924 — admin dashboard API client.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
import { apiClient } from "./api-client"

export interface GenerationRunOut {
  id: string
  lesson_id: string
  workflow_id: string | null
  status: "queued" | "generating" | "generated" | "failed"
  kind: string
  attempt: number
  chunks_used: number
  error: string | null
  result_summary: string | null
  queued_at: string | null
  started_at: string | null
  finished_at: string | null
}

export interface LessonReviewRunOut {
  id: string
  lesson_id: string
  generation_run_id: string | null
  overall_score: number | null
  accuracy_score: number | null
  pedagogy_score: number | null
  completeness_score: number | null
  beginner_score: number | null
  finding_count: number
  error_count: number
  gap_count: number
  prompt_version: string
  review_model: string | null
  review_provider: string | null
  validator_results: any
  ai_review: any
  review_duration_ms: number | null
  status: string
  created_at: string | null
}

export interface GenerationQueue {
  pending: number
  generating: number
  failed: number
  completed: number
  total: number
}

export interface ContentQuality {
  reviewed: number
  pending_review: number
  failed_review: number
  skipped_review: number
  orphaned_attempts: number
}

export interface ContentCounts {
  technologies: number
  frameworks: number
  domains: number
  lessons: number
  published: number
  draft: number
  generating: number
}

export interface AdminDashboardSummary {
  generation_queue: GenerationQueue
  content_quality: ContentQuality
  content_counts: ContentCounts
  recent_generation_runs: GenerationRunOut[]
  recent_review_runs: LessonReviewRunOut[]
}

export const adminDashboardService = {
  summary: (): Promise<AdminDashboardSummary> =>
    apiClient.get("/admin/dashboard/summary").then((r) => r.data),

  getGenerationRun: (runId: string): Promise<GenerationRunOut> =>
    apiClient.get(`/admin/runs/${runId}`).then((r) => r.data),

  getReviewRun: (runId: string): Promise<LessonReviewRunOut> =>
    apiClient.get(`/admin/review-runs/${runId}`).then((r) => r.data),
}