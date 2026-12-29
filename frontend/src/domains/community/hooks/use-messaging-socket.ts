/*
 * Praxis924 — React hook wrapping the messaging WebSocket connection.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Connects to the live messaging socket (JWT in the subprotocol list, never the URL), auto-reconnects
 * with backoff, and dispatches inbound events to `onEvent`. Exposes small helpers
 * to send frames (join/leave a conversation, typing, message, read).
 */
import { useCallback, useEffect, useMemo, useRef } from "react"

import { useAuthStore } from "@/shared/session/use-auth-store"
import { messagingWsProtocols, messagingWsUrl, type WsEvent } from "../api/messaging-service"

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

    // Heartbeat state: `lastActivity` is bumped by ANY inbound frame (pongs
    // included). If the socket claims to be OPEN but nothing has arrived for
    // STALE_AFTER_MS, it's half-open (wifi sleep, network change, proxy restart) —
    // the browser would keep believing in it for minutes while events silently
    // vanish. Force-close it; onclose schedules the reconnect.
    const PING_INTERVAL_MS = 25_000
    const STALE_AFTER_MS = 70_000 // ~2 missed pongs — tolerate one slow/lost frame
    let lastActivity = Date.now()

    const connect = () => {
      if (closedRef.current) return
      const ws = new WebSocket(messagingWsUrl(), messagingWsProtocols(token))
      wsRef.current = ws
      // Only treat the connection as "healthy" (reset backoff) once it has STAYED
      // open a few seconds — otherwise an accept-then-immediately-close (e.g. the
      // token is rejected after the upgrade) resets the counter and we hammer at 1s.
      let stableTimer: ReturnType<typeof setTimeout> | null = null

      ws.onopen = () => {
        lastActivity = Date.now()
        stableTimer = setTimeout(() => { attemptRef.current = 0 }, 3000)
        // Tell the app we (re)connected: the server has no memory of our room
        // memberships, and events may have been missed while offline — subscribers
        // rejoin + refetch on this signal.
        onEventRef.current({ type: "connected" })
      }
      ws.onmessage = (ev) => {
        lastActivity = Date.now()
        try {
          const parsed = JSON.parse(ev.data) as WsEvent
          if (parsed.type === "pong") return // heartbeat bookkeeping only
          onEventRef.current(parsed)
        } catch {
          /* ignore malformed frame */
        }
      }
      ws.onclose = () => {
        if (stableTimer) { clearTimeout(stableTimer); stableTimer = null }
        if (closedRef.current) return
        // A newer socket may have replaced this one (wake() reconnected while this
        // was still closing) — only the CURRENT socket may schedule a reconnect,
        // or we'd end up with two live connections.
        if (wsRef.current !== ws) return
        // Reconnect with capped exponential backoff (1s, 2s, 4s … max 15s).
        const delay = Math.min(1000 * 2 ** attemptRef.current, 15000)
        attemptRef.current += 1
        reconnectRef.current = setTimeout(connect, delay)
      }
      ws.onerror = () => {
        try { ws.close() } catch { /* noop */ }
      }
    }

    const pingTimer = setInterval(() => {
      const ws = wsRef.current
      if (!ws || ws.readyState !== WebSocket.OPEN) return
      if (Date.now() - lastActivity > STALE_AFTER_MS) {
        try { ws.close() } catch { /* noop */ } // half-open — onclose reconnects
        return
      }
      try { ws.send(JSON.stringify({ type: "ping" })) } catch { /* noop */ }
    }, PING_INTERVAL_MS)

    // Network restored / tab foregrounded: reconnect NOW instead of waiting out the
    // backoff (and kick a socket that slept through its heartbeats while the tab's
    // timers were throttled in the background).
    const wake = () => {
      if (closedRef.current) return
      const ws = wsRef.current
      if (ws && ws.readyState === WebSocket.CONNECTING) return
      if (ws && ws.readyState === WebSocket.OPEN) {
        if (Date.now() - lastActivity > STALE_AFTER_MS) {
          try { ws.close() } catch { /* noop */ }
        }
        return
      }
      if (reconnectRef.current) { clearTimeout(reconnectRef.current); reconnectRef.current = null }
      attemptRef.current = 0
      connect()
    }
    const onVisible = () => { if (document.visibilityState === "visible") wake() }
    window.addEventListener("online", wake)
    document.addEventListener("visibilitychange", onVisible)

    connect()

    return () => {
      closedRef.current = true
      clearInterval(pingTimer)
      window.removeEventListener("online", wake)
      document.removeEventListener("visibilitychange", onVisible)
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
