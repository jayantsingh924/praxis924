/*
 * Praxis924 — admin dashboard API client.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import { apiClient } from "@/shared/api/api-client"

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
  /** Denormalised by the dashboard endpoint for the activity feed; null elsewhere. */
  lesson_title: string | null
  /** Langfuse trace id of this run (dashboard endpoint only); null when tracing is off. */
  trace_id?: string | null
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
  /** Denormalised by the dashboard endpoint for the activity feed; null elsewhere. */
  lesson_title: string | null
}

export interface GenerationQueue {
  // Lifetime RUN counts — history, not queue depth.
  pending: number
  generating: number
  failed: number
  completed: number
  total: number
  /** queued + generating — what is genuinely in flight right now. */
  active: number
  /** LESSONS still at generation_status=failed. A failed run is not a failed lesson:
   *  attempts 1-3 failing before attempt 4 succeeds leaves 3 failed rows and 0 problems. */
  needs_attention: number
}

/** All four buckets count LESSONS (not review runs) and partition the catalogue, so they
 *  always sum to `total_lessons`. They were run counts once, which is why they used to be
 *  irreconcilable against the lesson total shown elsewhere. */
export interface ContentQuality {
  reviewed: number
  pending_review: number
  failed_review: number
  skipped_review: number
  total_lessons: number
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
  /** Generated but not yet published — the admin's actual review queue. `draft` is
   *  wider: it also counts lessons never generated, which have nothing to review. */
  ai_drafts: number
}

export interface AdminDashboardSummary {
  generation_queue: GenerationQueue
  content_quality: ContentQuality
  content_counts: ContentCounts
  recent_generation_runs: GenerationRunOut[]
  recent_review_runs: LessonReviewRunOut[]
}

/** One trace name (a feature: lesson generation, Lucy chat, a planner). */
export interface AiUsageFeature {
  name: string
  cost: number
  calls: number
  tokens: number
  runs: number
  avg_seconds: number | null
}

export interface AiUsagePrompt {
  name: string
  version: number | string | null
  cost: number
  calls: number
  avg_seconds: number
}

/** Read from Langfuse by the backend. `enabled: false` = tracing not configured;
 *  `error` set = Langfuse did not answer (the rest of the dashboard is unaffected). */
export interface AiUsage {
  enabled: boolean
  error: string | null
  days: number
  totals?: { cost: number; calls: number; tokens: number; runs: number }
  /** avg_review_score: the automatic review's overall score (0-10), over `reviewed` lessons. */
  lessons?: {
    runs: number
    avg_cost: number | null
    avg_seconds: number | null
    avg_review_score?: number | null
    reviewed?: number
  }
  features?: AiUsageFeature[]
  prompts?: AiUsagePrompt[]
  /** Langfuse prompts whose served version differs from the code in prompts.py. */
  prompt_drift?: string[]
  /** The Langfuse environment counted (e.g. development, production). */
  environment?: string
  trace_url_base?: string | null
  generated_at?: string
}

export const adminDashboardService = {
  summary: (): Promise<AdminDashboardSummary> =>
    apiClient.get("/admin/dashboard/summary").then((r) => r.data),

  aiUsage: (days: number): Promise<AiUsage> =>
    apiClient.get("/admin/analytics/ai-usage", { params: { days } }).then((r) => r.data),

  getGenerationRun: (runId: string): Promise<GenerationRunOut> =>
    apiClient.get(`/admin/runs/${runId}`).then((r) => r.data),

  getReviewRun: (runId: string): Promise<LessonReviewRunOut> =>
    apiClient.get(`/admin/review-runs/${runId}`).then((r) => r.data),
}