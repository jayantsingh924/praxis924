/*
 * Praxis924 — owns the single app-wide messaging WebSocket (renders nothing).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Mounted once per layout so live messaging works on every page even though the
 * open chat now renders inline on /messages (no floating dock). Responsibilities:
 *   - hold the one socket and publish its send-helpers to the store (so the inline
 *     thread can send/type/read over the same connection — never a second socket);
 *   - re-broadcast every inbound frame on the messaging bus (the inline thread
 *     subscribes for its own conversation);
 *   - raise a live toast + bump the unread badge for a message that arrives for a
 *     conversation you are NOT currently viewing (tracked via `viewingConversationId`).
 */
"use client"

import { useCallback, useEffect, useRef } from "react"

import { useAuthStore } from "../store/use-auth-store"
import { useChatDockStore } from "../store/use-chat-dock-store"
import { emitSocketEvent } from "../services/messaging-bus"
import { type WsEvent } from "../services/messaging-service"
import { useMessagingSocket } from "../services/use-messaging-socket"

// Cap a session-long id set so it can't grow unbounded in a provider that lives for
// the whole session — keep the most-recent half when it gets large.
function addCapped(set: Set<string>, id: string, cap = 1000): void {
  set.add(id)
  if (set.size > cap) {
    const keep = Array.from(set).slice(-Math.floor(cap / 2))
    set.clear()
    keep.forEach((x) => set.add(x))
  }
}

export function MessagingLiveProvider() {
  const token = useAuthStore((s) => s.token)
  const me = useAuthStore((s) => s.user?.id) ?? null
  const setSocket = useChatDockStore((s) => s.setSocket)
  const pushToast = useChatDockStore((s) => s.pushToast)
  const bumpUnread = useChatDockStore((s) => s.bumpUnread)

  const toastedIds = useRef<Set<string>>(new Set())

  const onEvent = useCallback((ev: WsEvent) => {
    // Fan out to the inline thread (it handles the conversation it's showing).
    emitSocketEvent(ev)

    if (ev.type === "connected") {
      // (Re)connected after a gap — messages may have arrived while we were
      // offline. Resync the unread badge + conversation list (both listen to
      // unreadSignal); the open thread rejoins/refetches off the bus event above.
      bumpUnread()
      return
    }
    if (ev.type !== "message") return
    // A message for the conversation the /messages pane is actively showing is
    // handled there (append + auto-read) — don't also toast it.
    const viewing = useChatDockStore.getState().viewingConversationId
    if (ev.conversation_id === viewing) return
    if (!ev.message.sender_id || ev.message.sender_id === me) return
    if (toastedIds.current.has(ev.message.id)) return
    addCapped(toastedIds.current, ev.message.id)
    pushToast({
      id: ev.message.id,
      name: ev.message.sender_name || "New message",
      preview: ev.message.content,
      conversationId: ev.conversation_id,
    })
    bumpUnread()  // refresh the header Messages badge live
  }, [me, pushToast, bumpUnread])

  const socket = useMessagingSocket(onEvent)

  // Publish the send-helpers so the inline thread (a separate component) can send
  // over this one socket. `socket` is a stable memo, so this runs once per connect.
  useEffect(() => {
    setSocket(socket)
    return () => setSocket(null)
  }, [socket, setSocket])

  if (!token) return null
  return null
}
