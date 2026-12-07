/*
 * Praxis924 — inline conversation thread (the right pane of the messaging hub).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Renders one open conversation full-height: header (identity + presence), the
 * message list (grouped bubbles, live typing, "Seen"), and the compose bar. Sends
 * over REST (reliable persistence) with optimistic append; live delivery/typing/
 * read come from the ONE app-wide socket via the messaging bus + the store's
 * published send-helpers (no second socket). Marks itself as "viewing" so the
 * provider won't toast the chat you're actively reading.
 */
"use client"

import { useCallback, useEffect, useMemo, useRef, useState } from "react"
import { ArrowLeft, Info, Minus, Plus, Send, Smile, X } from "lucide-react"

import { useAuthStore } from "@/shared/session/use-auth-store"
import { useChatDockStore } from "../store/use-chat-dock-store"
import { ChatAvatar } from "@/shared/ui/chat-avatar"
import { subscribeSocketEvents } from "../api/messaging-bus"
import { messagingService, type Conversation, type Message, type Participant } from "../api/messaging-service"

function addCapped(set: Set<string>, id: string, cap = 2000): void {
  set.add(id)
  if (set.size > cap) {
    const keep = Array.from(set).slice(-Math.floor(cap / 2))
    set.clear()
    keep.forEach((x) => set.add(x))
  }
}

// A stable time label without leaking Date.now nondeterminism into render logic.
function clockLabel(iso: string): string {
  try {
    return new Date(iso).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" })
  } catch {
    return ""
  }
}

// "TODAY" / "YESTERDAY" / "12 JUL 2026" chip between messages from different days.
function dayLabel(iso: string): string {
  const d = new Date(iso)
  const today = new Date()
  const yesterday = new Date(today)
  yesterday.setDate(today.getDate() - 1)
  if (d.toDateString() === today.toDateString()) return "Today"
  if (d.toDateString() === yesterday.toDateString()) return "Yesterday"
  return d.toLocaleDateString([], { day: "numeric", month: "short", year: "numeric" })
}

function sameDay(a: string, b: string): boolean {
  return new Date(a).toDateString() === new Date(b).toDateString()
}

export function ConversationThread({
  conversation,
  onBack,
  onMinimize,
  onClose,
  compact = false,
}: {
  conversation: Conversation
  onBack?: () => void
  // Dock mode: minimize/close buttons in the header + tighter paddings.
  onMinimize?: () => void
  onClose?: () => void
  compact?: boolean
}) {
  const me = useAuthStore((s) => s.user?.id) ?? null
  const socket = useChatDockStore((s) => s.socket)
  const setViewing = useChatDockStore((s) => s.setViewing)
  const bumpUnread = useChatDockStore((s) => s.bumpUnread)

  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState("")
  const [typingName, setTypingName] = useState<string | null>(null)
  const [online, setOnline] = useState(false)
  const [otherReadAt, setOtherReadAt] = useState<string | null>(null)

  const cid = conversation.id
  const cidRef = useRef(cid)
  const seenIds = useRef<Set<string>>(new Set())
  const typingTimer = useRef<ReturnType<typeof setTimeout> | null>(null)
  const typingSentAt = useRef(0)
  const bodyRef = useRef<HTMLDivElement | null>(null)
  const socketRef = useRef(socket)
  useEffect(() => { socketRef.current = socket }, [socket])

  const other = useMemo<Participant | undefined>(
    () => conversation.participants.find((p) => p.user_id !== me),
    [conversation, me],
  )
  const title = conversation.is_group ? conversation.title || "Group" : other?.full_name || "Conversation"
  const avatarUrl = conversation.is_group ? null : other?.avatar_url

  const nameFor = useCallback((userId: string | null): string => {
    if (!userId) return "Unknown"
    if (userId === me) return "You"
    return conversation.participants.find((p) => p.user_id === userId)?.full_name || "User"
  }, [conversation, me])

  const avatarFor = useCallback((userId: string | null): string | null | undefined =>
    conversation.participants.find((p) => p.user_id === userId)?.avatar_url, [conversation])

  // (Re)load the newest page of history, replacing local state. Used on open AND
  // on socket reconnect (messages that arrived while offline are never pushed —
  // they can only be recovered by refetching). Guarded against a stale response
  // landing after the user switched conversations.
  const loadHistory = useCallback(async (conversationId: string) => {
    try {
      const res = await messagingService.listMessages(conversationId)
      if (cidRef.current !== conversationId) return
      seenIds.current = new Set()
      res.items.forEach((m) => addCapped(seenIds.current, m.id))
      setMessages(res.items)
    } catch { /* silent — the poll/backstop surfaces persistent API failures */ }
  }, [])

  // Mark read over REST (not the socket): a WS frame is silently DROPPED while the
  // socket is still connecting/reconnecting, and the old fire-and-forget socket
  // read raced the badge refetch (badge often refetched BEFORE the server marked
  // read → stale unread count). REST is awaited, then the badge resyncs.
  const markReadAndSync = useCallback(async (conversationId: string) => {
    try { await messagingService.markRead(conversationId) } catch { /* silent */ }
    bumpUnread()
  }, [bumpUnread])

  // Load history + join the room whenever the open conversation changes.
  useEffect(() => {
    cidRef.current = cid
    setMessages([])
    setTypingName(null)
    setOnline(false)
    setOtherReadAt(null)
    seenIds.current = new Set()
    setViewing(cid)
    loadHistory(cid)
    socketRef.current?.join(cid)
    markReadAndSync(cid)
    return () => {
      socketRef.current?.leave(cid)
      setViewing(null)
    }
  }, [cid, setViewing, loadHistory, markReadAndSync])

  // Live events for THIS conversation, off the shared bus.
  useEffect(() => {
    const unsub = subscribeSocketEvents((ev) => {
      if (ev.type === "connected") {
        // Socket (re)connected: the server forgot our room membership (typing/
        // presence would stay dead) and messages may have arrived while offline.
        // Rejoin + refetch + re-read. Also covers the initial-open race where
        // join() was dropped because the socket was still connecting.
        socketRef.current?.join(cid)
        loadHistory(cid)
        markReadAndSync(cid)
        return
      }
      if (ev.type === "pong") return
      if (ev.conversation_id !== cid) return
      if (ev.type === "message") {
        if (seenIds.current.has(ev.message.id)) return
        addCapped(seenIds.current, ev.message.id)
        setMessages((prev) => [...prev, ev.message])
        if (ev.message.sender_id && ev.message.sender_id !== me) {
          markReadAndSync(cid)  // auto-read while viewing (REST — never dropped)
        }
      } else if (ev.type === "typing" && ev.user_id !== me) {
        if (ev.state === "start") {
          setTypingName(nameFor(ev.user_id))
          if (typingTimer.current) clearTimeout(typingTimer.current)
          typingTimer.current = setTimeout(() => setTypingName(null), 4000)
        } else setTypingName(null)
      } else if (ev.type === "presence" && ev.user_id !== me) {
        setOnline(ev.online)
      } else if (ev.type === "read" && ev.user_id !== me) {
        setOtherReadAt(new Date().toISOString())
      }
    })
    return () => { unsub(); if (typingTimer.current) clearTimeout(typingTimer.current) }
  }, [cid, me, nameFor, loadHistory, markReadAndSync])

  // Keep the thread pinned to the newest message (scroll the body, not the page).
  useEffect(() => {
    if (bodyRef.current) bodyRef.current.scrollTop = bodyRef.current.scrollHeight
  }, [messages, typingName])

  const send = useCallback(async () => {
    const text = input.trim()
    if (!text) return
    setInput("")
    socketRef.current?.sendTyping(cid, "stop")
    try {
      const msg = await messagingService.sendMessage(cid, text)
      if (!seenIds.current.has(msg.id)) {
        addCapped(seenIds.current, msg.id)
        setMessages((prev) => [...prev, msg])
      }
    } catch {
      setInput(text)  // restore so it isn't silently lost
    }
  }, [input, cid])

  const onInput = useCallback((v: string) => {
    setInput(v)
    const now = Date.now()
    if (now - typingSentAt.current > 2000) {
      socketRef.current?.sendTyping(cid, "start")
      typingSentAt.current = now
    }
  }, [cid])

  const seenByOther = useMemo(() => {
    if (conversation.is_group) return false
    const lastMine = [...messages].reverse().find((m) => m.sender_id === me)
    const readAt = otherReadAt || other?.last_read_at
    if (!lastMine || !readAt) return false
    return new Date(readAt).getTime() >= new Date(lastMine.created_at).getTime()
  }, [conversation, messages, me, other, otherReadAt])

  return (
    // flex-1 is load-bearing: the parent is a flex row, and without it this
    // pane sizes to its content instead of filling the remaining width.
    <div className="flex-1 min-w-0 flex flex-col h-full min-h-0 bg-[#0b120f]">
      {/* Header */}
      <div className="flex items-center gap-3 px-4 py-3 border-b border-[#3a4a40]/20 shrink-0 bg-[#0f1714]">
        {onBack && (
          <button onClick={onBack} className="md:hidden p-1 -ml-1 text-on-surface-variant hover:text-on-surface" aria-label="Back to chats">
            <ArrowLeft className="w-5 h-5" />
          </button>
        )}
        <ChatAvatar name={title} url={avatarUrl} size={40} online={online} />
        <div className="flex-1 min-w-0">
          <p className="font-semibold truncate leading-tight">{title}</p>
          {!conversation.is_group && (
            <span className={`text-xs ${online ? "text-primary" : "text-on-surface-variant"}`}>
              {online ? "● Online" : "Offline"}
            </span>
          )}
          {conversation.is_group && (
            <span className="text-xs text-on-surface-variant">{conversation.participants.length} members</span>
          )}
        </div>
        {!compact && (
          <div className="hidden sm:flex items-center gap-1 text-on-surface-variant">
            <span title="Details" className="p-2 rounded-full opacity-50 cursor-default"><Info className="w-5 h-5" /></span>
          </div>
        )}
        {(onMinimize || onClose) && (
          <div className="flex items-center gap-0.5 text-on-surface-variant">
            {onMinimize && (
              <button onClick={onMinimize} title="Minimize" aria-label="Minimize chat" className="p-1.5 rounded-full hover:text-on-surface hover:bg-[#22302a]">
                <Minus className="w-4 h-4" />
              </button>
            )}
            {onClose && (
              <button onClick={onClose} title="Close" aria-label="Close chat" className="p-1.5 rounded-full hover:text-on-surface hover:bg-[#22302a]">
                <X className="w-4 h-4" />
              </button>
            )}
          </div>
        )}
      </div>

      {/* Messages */}
      <div ref={bodyRef} className="flex-1 min-h-0 overflow-y-auto px-4 py-4 space-y-1">
        {messages.map((m, i) => {
          const mine = m.sender_id === me
          const prev = messages[i - 1]
          const next = messages[i + 1]
          const groupStart = !prev || prev.sender_id !== m.sender_id
          const groupEnd = !next || next.sender_id !== m.sender_id
          const newDay = !prev || !sameDay(prev.created_at, m.created_at)
          return (
            <div key={m.id}>
            {newDay && (
              <div className="flex justify-center py-2">
                <span className="text-[10px] font-semibold tracking-widest uppercase text-on-surface-variant bg-[#22302a]/70 rounded-md px-2.5 py-1">
                  {dayLabel(m.created_at)}
                </span>
              </div>
            )}
            <div className={`flex items-end gap-2 ${mine ? "justify-end" : "justify-start"}`}>
              {!mine && (
                <div className="w-7 shrink-0 self-end">
                  {groupEnd && <ChatAvatar name={nameFor(m.sender_id)} url={avatarFor(m.sender_id)} size={28} />}
                </div>
              )}
              <div className={`flex flex-col max-w-[75%] ${mine ? "items-end" : "items-start"}`}>
                <div className={`rounded-2xl px-3.5 py-2 ${mine ? "bg-primary text-black rounded-br-sm" : "bg-[#22302a] rounded-bl-sm"}`}>
                  {conversation.is_group && !mine && groupStart && (
                    <p className="text-[11px] font-semibold text-primary/80 mb-0.5">{nameFor(m.sender_id)}</p>
                  )}
                  <p className="whitespace-pre-wrap break-words text-sm leading-snug">{m.content}</p>
                </div>
                {groupEnd && (
                  <span className="text-[10px] text-on-surface-variant mt-0.5 px-1">
                    {clockLabel(m.created_at)}
                    {mine && seenByOther && next === undefined ? " · Read" : ""}
                  </span>
                )}
              </div>
            </div>
            </div>
          )
        })}
        {typingName && (
          <div className="flex items-end gap-2">
            <div className="w-7 shrink-0" />
            <div className="bg-[#22302a] rounded-2xl rounded-bl-sm px-3.5 py-2.5 flex gap-1">
              <span className="w-1.5 h-1.5 rounded-full bg-on-surface-variant animate-bounce" />
              <span className="w-1.5 h-1.5 rounded-full bg-on-surface-variant animate-bounce" style={{ animationDelay: "150ms" }} />
              <span className="w-1.5 h-1.5 rounded-full bg-on-surface-variant animate-bounce" style={{ animationDelay: "300ms" }} />
            </div>
          </div>
        )}
        {messages.length === 0 && (
          <div className="h-full flex flex-col items-center justify-center text-center text-on-surface-variant">
            <ChatAvatar name={title} url={avatarUrl} size={64} />
            <p className="mt-3 font-semibold text-on-surface">{title}</p>
            <p className="text-sm mt-1">Say hi 👋</p>
          </div>
        )}
      </div>

      {/* Compose — pill input (+ / emoji inside) with a circular send button beside it */}
      <div className="px-4 py-3 border-t border-[#3a4a40]/20 shrink-0 bg-[#0f1714]">
        <div className="flex items-center gap-2">
          <div className="flex-1 flex items-center gap-1 bg-[#22302a] rounded-xl px-2 py-1">
            <span className="p-1.5 text-on-surface-variant opacity-60 cursor-default" title="Attachments coming soon"><Plus className="w-5 h-5" /></span>
            <span className="p-1.5 text-on-surface-variant opacity-60 cursor-default" title="Emoji coming soon"><Smile className="w-5 h-5" /></span>
            <input
              value={input}
              onChange={(e) => onInput(e.target.value)}
              onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send() } }}
              placeholder="Type a message…"
              className="flex-1 bg-transparent outline-none text-sm py-1.5 placeholder:text-on-surface-variant"
            />
          </div>
          <button onClick={send} disabled={!input.trim()} className="shrink-0 w-10 h-10 rounded-full bg-primary text-black flex items-center justify-center disabled:opacity-30 hover:opacity-90" aria-label="Send">
            <Send className="w-4 h-4" />
          </button>
        </div>
        <p className="text-center text-[10px] font-mono text-on-surface-variant/60 mt-1.5">Messages are private to this conversation.</p>
      </div>
    </div>
  )
}
