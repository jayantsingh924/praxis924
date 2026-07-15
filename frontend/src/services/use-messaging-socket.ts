/*
 * Praxis924 — React hook wrapping the messaging WebSocket connection.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 *
 * Connects to the live messaging socket (JWT in the query string), auto-reconnects
 * with backoff, and dispatches inbound events to `onEvent`. Exposes small helpers
 * to send frames (join/leave a conversation, typing, message, read).
 */
import { useCallback, useEffect, useMemo, useRef } from "react"

import { useAuthStore } from "../store/use-auth-store"
import { messagingWsUrl, type WsEvent } from "./messaging-service"

export interface MessagingSocket {
  join: (conversationId: string) => void
  leave: (conversationId: string) => void
  sendMessage: (conversationId: string, content: string) => void
  sendTyping: (conversationId: string, state: "start" | "stop") => void
  sendRead: (conversationId: string) => void
}

export function useMessagingSocket(onEvent: (e: WsEvent) => void): MessagingSocket {
  const token = useAuthStore((s) => s.token)
  const wsRef = useRef<WebSocket | null>(null)
  const onEventRef = useRef(onEvent)
  const reconnectRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const attemptRef = useRef(0)
  const closedRef = useRef(false)

  // Keep the latest callback without forcing a reconnect when it changes.
  useEffect(() => {
    onEventRef.current = onEvent
  }, [onEvent])

  useEffect(() => {
    if (!token) return
    closedRef.current = false

    const connect = () => {
      if (closedRef.current) return
      const ws = new WebSocket(messagingWsUrl(token))
      wsRef.current = ws
      // Only treat the connection as "healthy" (reset backoff) once it has STAYED
      // open a few seconds — otherwise an accept-then-immediately-close (e.g. the
      // token is rejected after the upgrade) resets the counter and we hammer at 1s.
      let stableTimer: ReturnType<typeof setTimeout> | null = null

      ws.onopen = () => {
        stableTimer = setTimeout(() => { attemptRef.current = 0 }, 3000)
      }
      ws.onmessage = (ev) => {
        try {
          onEventRef.current(JSON.parse(ev.data) as WsEvent)
        } catch {
          /* ignore malformed frame */
        }
      }
      ws.onclose = () => {
        if (stableTimer) { clearTimeout(stableTimer); stableTimer = null }
        if (closedRef.current) return
        // Reconnect with capped exponential backoff (1s, 2s, 4s … max 15s).
        const delay = Math.min(1000 * 2 ** attemptRef.current, 15000)
        attemptRef.current += 1
        reconnectRef.current = setTimeout(connect, delay)
      }
      ws.onerror = () => {
        try { ws.close() } catch { /* noop */ }
      }
    }

    connect()

    return () => {
      closedRef.current = true
      if (reconnectRef.current) clearTimeout(reconnectRef.current)
      try { wsRef.current?.close() } catch { /* noop */ }
      wsRef.current = null
    }
  }, [token])

  const sendRaw = useCallback((payload: Record<string, unknown>) => {
    const ws = wsRef.current
    if (ws && ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify(payload))
    }
  }, [])

  // Return a STABLE object — sendRaw is stable, so this memo never changes identity.
  // (A fresh object each render would make effects that depend on it loop forever.)
  return useMemo<MessagingSocket>(() => ({
    join: (cid) => sendRaw({ type: "join", conversation_id: cid }),
    leave: (cid) => sendRaw({ type: "leave", conversation_id: cid }),
    sendMessage: (cid, content) => sendRaw({ type: "message", conversation_id: cid, content }),
    sendTyping: (cid, state) => sendRaw({ type: "typing", conversation_id: cid, state }),
    sendRead: (cid) => sendRaw({ type: "read", conversation_id: cid }),
  }), [sendRaw])
}
