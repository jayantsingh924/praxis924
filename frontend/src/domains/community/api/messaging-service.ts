/*
 * Praxis924 — direct messaging API client (REST) + WebSocket URL helper.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import { apiClient, API_BASE_URL } from "@/shared/api/api-client"

export interface Message {
  id: string
  conversation_id: string
  sender_id: string | null
  content: string
  created_at: string
  sender_name?: string | null  // only present on live WS message events, not REST history
}

export interface Participant {
  user_id: string
  role: string
  last_read_at: string | null
  full_name: string | null
  avatar_url: string | null
}

export interface Conversation {
  id: string
  is_group: boolean
  title: string | null
  participants: Participant[]
  last_message: Message | null
  unread_count: number
  updated_at: string
}

export interface ConversationListResponse {
  items: Conversation[]
  total_unread: number
}

export interface MessageListResponse {
  items: Message[]
  next_before: string | null
}

// --- Inbound WebSocket events (pushed by the backplane) ---
export type WsEvent =
  | { type: "message"; conversation_id: string; message: Message; recipient_ids?: string[] }
  | { type: "read"; conversation_id: string; user_id: string }
  | { type: "typing"; conversation_id: string; user_id: string; state: "start" | "stop" }
  | { type: "presence"; conversation_id: string; user_id: string; online: boolean }
  // Heartbeat reply (consumed inside the socket hook, never reaches subscribers).
  | { type: "pong" }
  // SYNTHETIC (client-side, emitted by the hook on every (re)connect): the server
  // forgot our room memberships and we may have missed events while offline —
  // subscribers must rejoin + resync.
  | { type: "connected" }

export const messagingService = {
  listConversations: (): Promise<ConversationListResponse> =>
    apiClient.get("/messaging/conversations").then((r) => r.data),

  unreadCount: (): Promise<number> =>
    apiClient.get("/messaging/unread-count").then((r) => r.data.total_unread as number),

  listMessages: (conversationId: string, before?: string): Promise<MessageListResponse> =>
    apiClient
      .get(`/messaging/conversations/${conversationId}/messages`, { params: before ? { before } : {} })
      .then((r) => r.data),

  startDirect: (userId: string): Promise<Conversation> =>
    apiClient.post("/messaging/conversations/direct", { user_id: userId }).then((r) => r.data),

  createGroup: (title: string, memberIds: string[]): Promise<Conversation> =>
    apiClient.post("/messaging/conversations/group", { title, member_ids: memberIds }).then((r) => r.data),

  addMember: (conversationId: string, userId: string): Promise<void> =>
    apiClient.post(`/messaging/conversations/${conversationId}/members`, { user_id: userId }).then(() => undefined),

  // Sending/reading normally go over the WebSocket; these REST calls are a fallback
  // (and how the backend persists — the WS handler calls the same service).
  sendMessage: (conversationId: string, content: string): Promise<Message> =>
    apiClient.post(`/messaging/conversations/${conversationId}/messages`, { content }).then((r) => r.data),

  markRead: (conversationId: string): Promise<void> =>
    apiClient.post(`/messaging/conversations/${conversationId}/read`).then(() => undefined),
}

/** Build the ws:// (or wss://) URL for the live messaging socket, without the
 *  JWT: servers log URLs, so the token goes in `messagingWsProtocols` instead.
 *
 *  IMPORTANT: the Next.js dev server proxies HTTP `/api/*` to the backend via
 *  `rewrites`, but rewrites do NOT proxy the WebSocket `Upgrade`. So in local dev
 *  (localhost/127.0.0.1, relative API base) we must connect straight to the
 *  backend on :8000. In production the app is same-origin behind nginx, whose
 *  `/api/v1/messaging/ws` location block DOES proxy the upgrade — so a same-origin
 *  URL is correct there. */
export function messagingWsUrl(): string {
  let base = API_BASE_URL
  if (base.startsWith("/")) {
    const proto = typeof window !== "undefined" && window.location.protocol === "https:" ? "wss:" : "ws:"
    if (process.env.NODE_ENV !== "production") {
      // Dev: the Next dev server doesn't proxy WS — hit the backend directly on
      // :8000. Keyed on NODE_ENV (not a localhost check) so LAN IPs / custom dev
      // hosts (e.g. testing from a phone at 192.168.x.x:3000) also work.
      const host = typeof window !== "undefined" ? window.location.hostname : "localhost"
      base = `${proto}//${host}:8000/api/v1`
    } else {
      // Prod: same origin; nginx proxies the WS upgrade.
      base = `${proto}//${window.location.host}${base}`
    }
  } else {
    base = base.replace(/^http/, "ws") // absolute NEXT_PUBLIC_API_URL: http->ws, https->wss
  }
  return `${base}/messaging/ws`
}

/** Subprotocols for the messaging socket. Browsers can't set custom headers on a
 *  WebSocket, but this list is sent as `Sec-WebSocket-Protocol`, which is not logged.
 *  The server accepts `praxis924.v1` and never echoes the token entry back. */
export function messagingWsProtocols(token: string): string[] {
  return ["praxis924.v1", `bearer.${token}`]
}
