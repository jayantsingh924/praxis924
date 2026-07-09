/*
 * Praxis924 — in-app notifications API client (currently: new-follower events).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
import { apiClient } from "./api-client"

export interface Notification {
  id: string
  type: string
  actor_id?: string | null
  payload: Record<string, unknown>
  read_at: string | null
  created_at: string
}

export interface NotificationListResponse {
  items: Notification[]
  unread_count: number
}

export const notificationService = {
  list: (): Promise<NotificationListResponse> =>
    apiClient.get("/notifications").then((r) => r.data),
  markRead: (id: string): Promise<Notification> =>
    apiClient.patch(`/notifications/${id}/read`).then((r) => r.data),
  markAllRead: (): Promise<void> =>
    apiClient.patch("/notifications/read-all").then(() => undefined),
}
