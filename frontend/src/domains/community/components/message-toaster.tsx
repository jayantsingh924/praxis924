/*
 * Praxis924 — live message toasts (pop up when a message arrives elsewhere).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Mounted once per layout. Reads toasts raised by <MessagingLiveProvider/> when a
 * message arrives for a conversation you're not currently viewing, and lets you
 * jump straight into that chat (opens it inline on /messages).
 */
"use client"

import { useEffect } from "react"
import { X } from "lucide-react"

import { useChatDockStore, type MessageToast } from "../store/use-chat-dock-store"
import { messagingService } from "../api/messaging-service"
import { ChatAvatar } from "@/shared/ui/chat-avatar"

const AUTO_DISMISS_MS = 6000

function ToastCard({ toast }: { toast: MessageToast }) {
  const dismiss = useChatDockStore((s) => s.dismissToast)
  const openConversation = useChatDockStore((s) => s.openConversation)

  useEffect(() => {
    const t = setTimeout(() => dismiss(toast.id), AUTO_DISMISS_MS)
    return () => clearTimeout(t)
  }, [toast.id, dismiss])

  const openChat = async () => {
    dismiss(toast.id)
    try {
      const res = await messagingService.listConversations()
      const conv = res.items.find((c) => c.id === toast.conversationId)
      // Just open it — the floating ChatDock shows it right here on the current
      // page (Facebook-style); on /messages the inline pane picks it up instead.
      if (conv) openConversation(conv)
    } catch {
      /* ignore */
    }
  }

  return (
    <div className="w-[300px] rounded-xl bg-[#18221d] border border-[#3a4a40]/40 shadow-2xl p-3 flex items-start gap-3">
      <button onClick={openChat} className="flex items-start gap-3 flex-1 min-w-0 text-left">
        <ChatAvatar name={toast.name} size={40} />
        <div className="min-w-0">
          <p className="font-semibold text-sm truncate">{toast.name}</p>
          <p className="text-xs text-on-surface-variant truncate">{toast.preview}</p>
        </div>
      </button>
      <button onClick={() => dismiss(toast.id)} className="text-on-surface-variant hover:text-on-surface shrink-0" aria-label="Dismiss">
        <X className="w-4 h-4" />
      </button>
    </div>
  )
}

export function MessageToaster() {
  const toasts = useChatDockStore((s) => s.toasts)
  if (toasts.length === 0) return null
  return (
    <div className="fixed z-[60] top-20 right-4 flex flex-col gap-2">
      {toasts.map((t) => <ToastCard key={t.id} toast={t} />)}
    </div>
  )
}
