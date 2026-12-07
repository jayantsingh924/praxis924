/*
 * Praxis924 — activity heartbeat client (session + per-lesson time tracking).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import { apiClient } from "@/shared/api/api-client"

export const activityService = {
  heartbeat: (sessionId: string, lessonId?: string | null) =>
    apiClient.post("/activity/heartbeat", { session_id: sessionId, lesson_id: lessonId || undefined }).catch(() => {}),

  // `token` must be passed explicitly by logout: axios runs its request
  // interceptor in a microtask, so by the time the interceptor would read the
  // token from the store, clearAuth() has already nulled it and the request
  // goes out unauthenticated → 401 → the session is never ended. An explicit
  // Authorization header is set at call time, before the teardown.
  endSession: (sessionId: string, token?: string | null) =>
    apiClient
      .post(
        "/activity/session/end",
        { session_id: sessionId },
        token ? { headers: { Authorization: `Bearer ${token}` } } : undefined
      )
      .catch(() => {}),
}
