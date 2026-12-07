/*
 * Praxis924 — floating chat dock (Facebook-Messenger style).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Renders the open conversation in a floating bottom-right window on EVERY page
 * except /messages (where the same conversation renders inline in the 2-pane hub).
 * Same store (`activeConversation`) drives both surfaces, so a chat opened on
 * /messages keeps running in the dock when you navigate away, and vice versa.
 * Minimizing collapses to a pill; the thread unmounts while minimized so live
 * toasts + the unread badge take over for that conversation.
 */
"use client"

import { useState } from "react"
import { usePathname } from "next/navigation"
import { ChevronUp, X } from "lucide-react"

import { useChatDockStore } from "../store/use-chat-dock-store"
import { ConversationThread } from "./conversation-thread"
import { ChatAvatar } from "@/shared/ui/chat-avatar"
import { useAuthStore } from "@/shared/session/use-auth-store"

export function ChatDock() {
  const pathname = usePathname()
  const me = useAuthStore((s) => s.user?.id) ?? null
  const active = useChatDockStore((s) => s.activeConversation)
  const closeConversation = useChatDockStore((s) => s.closeConversation)
  const [minimized, setMinimized] = useState(false)

  // The /messages page renders the same conversation inline — never both.
  if (!active || pathname === "/messages") return null

  const other = active.participants.find((p) => p.user_id !== me)
  const title = active.is_group ? active.title || "Group" : other?.full_name || "Conversation"

  if (minimized) {
    return (
      <div className="fixed z-50 right-4 bottom-[calc(6rem+env(safe-area-inset-bottom))] md:bottom-4 flex items-center gap-1 rounded-full bg-[#18221d] border border-[#3a4a40]/40 shadow-2xl pl-1.5 pr-1 py-1">
        <button onClick={() => setMinimized(false)} className="flex items-center gap-2 pr-1" title="Open chat" aria-label={`Open chat with ${title}`}>
          <ChatAvatar name={title} url={active.is_group ? null : other?.avatar_url} size={32} />
          <span className="text-sm font-semibold max-w-[140px] truncate">{title}</span>
          <ChevronUp className="w-4 h-4 text-on-surface-variant" />
        </button>
        <button onClick={closeConversation} className="p-1.5 rounded-full text-on-surface-variant hover:text-on-surface hover:bg-[#22302a]" title="Close" aria-label="Close chat">
          <X className="w-4 h-4" />
        </button>
      </div>
    )
  }

  return (
    <div className="fixed z-50 right-4 bottom-[calc(6rem+env(safe-area-inset-bottom))] md:bottom-4 w-[min(92vw,360px)] h-[min(480px,65dvh)] rounded-xl border border-[#3a4a40]/40 bg-[#0f1714] shadow-2xl overflow-hidden flex">
      <ConversationThread
        conversation={active}
        compact
        onMinimize={() => setMinimized(true)}
        onClose={closeConversation}
      />
    </div>
  )
}
