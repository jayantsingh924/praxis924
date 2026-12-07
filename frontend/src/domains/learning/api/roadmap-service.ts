/*
 * Praxis924 — learner roadmap API client (uses apiClient: JWT + env base URL).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import { apiClient } from "@/shared/api/api-client"

export interface RoadmapTask {
  id: string
  title: string
  type: string
  status: "completed" | "active" | "pending"
  tag?: string
  lesson_id?: string   // present when the task is linked to a real lesson
  action?: string      // "mock_interview" | "quiz" for goal-aware checkpoints
}

export interface RoadmapWeek {
  id: string
  title: string
  subtitle: string
  status: "completed" | "active" | "locked"
  tasks: RoadmapTask[]
}

export const roadmapService = {
  get: (): Promise<RoadmapWeek[]> => apiClient.get("/roadmap").then((r) => r.data),
  generate: (): Promise<RoadmapWeek[]> => apiClient.post("/roadmap/generate").then((r) => r.data),
  updateTask: (taskId: string, status: string): Promise<RoadmapWeek[]> =>
    apiClient.patch(`/roadmap/task/${taskId}`, { status }).then((r) => r.data),
}
