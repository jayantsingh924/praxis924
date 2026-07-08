/*
 * Praxis924 — activity heartbeat client (session + per-lesson time tracking).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
import { apiClient } from "./api-client"

export const activityService = {
  heartbeat: (sessionId: string, lessonId?: string | null) =>
    apiClient.post("/activity/heartbeat", { session_id: sessionId, lesson_id: lessonId || undefined }).catch(() => {}),

  endSession: (sessionId: string) =>
    apiClient.post("/activity/session/end", { session_id: sessionId }).catch(() => {}),
}
