/*
 * Praxis924 — header Messages icon with an aggregate-unread badge.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Messages are their own surface (separate from the notification bell). This shows
 * total unread across conversations, updating live when the live provider signals
 * an incoming message, plus a periodic poll as a backstop.
 */
"use client"

import { useCallback, useEffect, useState } from "react"
import Link from "next/link"
import { MessageCircle } from "lucide-react"

import { messagingService } from "../services/messaging-service"
import { useChatDockStore } from "../store/use-chat-dock-store"

const POLL_INTERVAL_MS = 30_000

/**
 * Total unread across conversations, live. Shared by the header badge and the
 * mobile bottom-nav Messages slot so the two can't drift or double-poll their
 * own way to different numbers.
 */
export function useUnreadCount() {
  const [unread, setUnread] = useState(0)
  const unreadSignal = useChatDockStore((s) => s.unreadSignal)
  const viewingId = useChatDockStore((s) => s.viewingConversationId)

  const load = useCallback(async () => {
    try {
      setUnread(await messagingService.unreadCount())  // single-query endpoint, not the full list
    } catch {
      /* silent */
    }
  }, [])

  useEffect(() => {
    load()
    const t = setInterval(load, POLL_INTERVAL_MS)
    return () => clearInterval(t)
  }, [load])

  // Live: an incoming message (unreadSignal) or opening/switching a chat (viewingId,
  // which just marked one read) both change the unread total.
  useEffect(() => { load() }, [unreadSignal, viewingId, load])

  return unread
}

export function MessagesNavBadge() {
  const unread = useUnreadCount()

  return (
    <Link
      href="/messages"
      title="Messages"
      aria-label="Messages"
      className="relative w-8 h-8 flex items-center justify-center rounded-full text-on-surface-variant hover:text-on-surface hover:bg-[#233029] transition-colors"
    >
      <MessageCircle className="w-4 h-4" />
      {unread > 0 && (
        <span className="absolute -top-0.5 -right-0.5 min-w-[16px] h-4 px-1 rounded-full bg-primary text-on-primary text-[10px] font-bold flex items-center justify-center">
          {unread > 9 ? "9+" : unread}
        </span>
      )}
    </Link>
  )
}
