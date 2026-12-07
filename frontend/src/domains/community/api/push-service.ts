/*
 * Praxis924 — Web Push subscribe/unsubscribe API client.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import { apiClient } from "@/shared/api/api-client"

export const pushService = {
  getVapidPublicKey: (): Promise<string> =>
    apiClient.get("/push/vapid-public-key").then((r) => r.data.public_key as string),
  subscribe: (subscription: PushSubscriptionJSON): Promise<void> =>
    apiClient.post("/push/subscribe", {
      endpoint: subscription.endpoint,
      keys: subscription.keys,
    }).then(() => undefined),
  unsubscribe: (endpoint: string): Promise<void> =>
    apiClient.delete("/push/subscribe", { data: { endpoint } }).then(() => undefined),
}
