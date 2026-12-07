/*
 * Praxis924 — lesson contribution API client (submit + admin review).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import { apiClient } from "@/shared/api/api-client"

export type ContributionStatus = "pending" | "approved" | "rejected"

export interface ContributionOut {
  id: string
  title: string
  topic?: string | null
  level: string
  framework_id?: string | null
  notes?: string | null
  status: ContributionStatus
  review_feedback?: string | null
  reviewed_at?: string | null
  created_at: string
}

export interface ContributionDetailOut extends ContributionOut {
  content_markdown: string
  submitter_id: string
}

export interface ContributionCreate {
  title: string
  topic?: string
  level?: string
  framework_id?: string
  content_markdown: string
  notes?: string
}

export const contributionService = {
  submit: (data: ContributionCreate): Promise<ContributionOut> =>
    apiClient.post("/contributions", data).then((r) => r.data),
  myContributions: (): Promise<ContributionOut[]> =>
    apiClient.get("/contributions/my").then((r) => r.data),
  // Admin
  listAll: (statusFilter = "pending"): Promise<ContributionDetailOut[]> =>
    apiClient.get("/contributions/admin", { params: { status_filter: statusFilter } }).then((r) => r.data),
  getOne: (id: string): Promise<ContributionDetailOut> =>
    apiClient.get(`/contributions/admin/${id}`).then((r) => r.data),
  approve: (id: string, frameworkId: string, feedback?: string): Promise<ContributionOut> =>
    apiClient.post(`/contributions/admin/${id}/approve`, { framework_id: frameworkId, feedback }).then((r) => r.data),
  reject: (id: string, feedback?: string): Promise<ContributionOut> =>
    apiClient.post(`/contributions/admin/${id}/reject`, { feedback }).then((r) => r.data),
}
