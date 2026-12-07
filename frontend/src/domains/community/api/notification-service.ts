/*
 * Praxis924 — in-app notifications API client (currently: new-follower events).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import { apiClient } from "@/shared/api/api-client"

export interface Notification {
  id: string
  type: string
  actor_id?: string | null
  actor_name?: string | null
  actor_avatar_url?: string | null
  payload: Record<string, unknown>
  read_at: string | null
  created_at: string
}

export interface NotificationListResponse {
  items: Notification[]
  unread_count: number
  next_before: string | null
}

export const notificationService = {
  list: (params: { before?: string; limit?: number } = {}): Promise<NotificationListResponse> =>
    apiClient.get("/notifications", { params }).then((r) => r.data),
  markRead: (id: string): Promise<Notification> =>
    apiClient.patch(`/notifications/${id}/read`).then((r) => r.data),
  markAllRead: (): Promise<void> =>
    apiClient.patch("/notifications/read-all").then(() => undefined),
  dismiss: (id: string): Promise<void> =>
    apiClient.delete(`/notifications/${id}`).then(() => undefined),
  clearAll: (): Promise<void> =>
    apiClient.delete("/notifications").then(() => undefined),
}
