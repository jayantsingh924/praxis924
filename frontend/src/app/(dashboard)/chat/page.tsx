/*
 * Praxis924 — AI Teacher: real conversational chat (sessions + messages).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
"use client"

import React, { useEffect, useRef, useState } from "react"
import { useRouter } from "next/navigation"
import { Plus, Send, MessageSquare, Sparkles, GraduationCap, ChevronDown, Trash2, Check, Copy } from "lucide-react"
import { useAuthStore } from "../../../store/use-auth-store"
import { chatService } from "../../../services/chat-service"
import { contentService } from "../../../services/content-service"
import { streamPost } from "../../../services/stream"
import { Markdown } from "../../../components/markdown"
import { GuestWall } from "../../../components/guest-wall"

interface ChatMessage { id: string; sender: string; content: string; created_at: string }
interface ChatSession { id: string; role: string; created_at: string; messages: ChatMessage[] }

const STARTERS = [
  "Explain this topic like I'm a beginner",
  "Quiz me with 3 questions",
  "Give me a real-world example",
  "What are the most common mistakes?",
]

function timeAgo(iso?: string): string {
  if (!iso) return ""
  const d = new Date(iso).getTime()
  if (isNaN(d)) return ""
  const sec = Math.floor((Date.now() - d) / 1000)
  if (sec < 60) return "just now"
  if (sec < 3600) return `${Math.floor(sec / 60)}m ago`
  if (sec < 86400) return `${Math.floor(sec / 3600)}h ago`
  return `${Math.floor(sec / 86400)}d ago`
}

export default function ChatPage() {
  const router = useRouter()
  const token = useAuthStore((s) => s.token)
  const user = useAuthStore((s) => s.user)

  const [sessions, setSessions] = useState<ChatSession[]>([])
  const [activeId, setActiveId] = useState<string | null>(null)
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [input, setInput] = useState("")
  const [personas, setPersonas] = useState<string[]>(["General Tutor"])
  const [newRole, setNewRole] = useState("General Tutor")
  const [roleOpen, setRoleOpen] = useState(false)
  const [aiLoading, setAiLoading] = useState(false)
  const [copiedId, setCopiedId] = useState<string | null>(null)
  const scrollRef = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLTextAreaElement>(null)
  const streamAbortRef = useRef<AbortController | null>(null)

  // Cancel any in-flight stream on unmount so tokens stop arriving (and stop
  // calling setMessages) after the user navigates away.
  useEffect(() => () => streamAbortRef.current?.abort(), [])

  useEffect(() => {
    if (!token) return   // guest — GuestWall renders below, no redirect
    chatService.listSessions().then((data: ChatSession[]) => {
      setSessions(data)
      if (data.length > 0) loadSession(data[0].id)
    }).catch(console.error)
    // Build personas from the live content pool (+ a general tutor).
    contentService.listTechnologies().then((techs) => {
      const list = ["General Tutor", ...techs.map((t) => `${t.name} Developer`)]
      setPersonas(list)
      const trackName = techs.find((t) => t.slug === user?.learning_track)?.name
      if (trackName) setNewRole(`${trackName} Developer`)
    }).catch(() => {})
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token])

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" })
  }, [messages, aiLoading])

  useEffect(() => {
    if (activeId) inputRef.current?.focus()
  }, [activeId])

  const loadSession = async (id: string) => {
    try {
      const data = await chatService.getSession(id)
      setActiveId(data.id)
      setMessages(data.messages || [])
    } catch (e) { console.error(e) }
  }

  const startSession = async (role?: string): Promise<string | null> => {
    try {
      const s = await chatService.createSession(role || newRole)
      setSessions((prev) => [s, ...prev])
      setActiveId(s.id)
      setMessages([])
      return s.id
    } catch (e) { console.error(e); return null }
  }

  const deleteSession = async (e: React.MouseEvent, id: string) => {
    e.stopPropagation()
    try {
      await chatService.deleteSession(id)
      setSessions((prev) => prev.filter((s) => s.id !== id))
      if (activeId === id) { setActiveId(null); setMessages([]) }
    } catch (err) { console.error(err) }
  }

  const sendText = async (raw: string) => {
    const text = raw.trim()
    if (!text || aiLoading) return
    let sid = activeId
    if (!sid) {
      sid = await startSession()
      if (!sid) return
    }
    setInput("")
    const aiId = `ai-${Date.now()}`
    setMessages((prev) => [
      ...prev,
      { id: `tmp-${Date.now()}`, sender: "user", content: text, created_at: "" },
      { id: aiId, sender: "ai", content: "", created_at: "" },
    ])
    setAiLoading(true)
    const appendToAi = (t: string) =>
      setMessages((prev) => prev.map((m) => (m.id === aiId ? { ...m, content: m.content + t } : m)))
    const ctrl = new AbortController()
    streamAbortRef.current = ctrl
    try {
      await streamPost(`/chat/sessions/${sid}/message/stream`, { content: text }, appendToAi, ctrl.signal)
    } catch (err: any) {
      if (err?.name !== "AbortError") {
        setMessages((prev) => prev.map((m) => (m.id === aiId ? { ...m, content: "Sorry — I couldn't respond right now. Please try again." } : m)))
      }
    } finally {
      setAiLoading(false)
    }
  }

  const onSubmit = (e: React.FormEvent) => { e.preventDefault(); sendText(input) }
  const onKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); sendText(input) }
  }

  const copyMsg = (id: string, content: string) => {
    navigator.clipboard?.writeText(content)
    setCopiedId(id)
    setTimeout(() => setCopiedId(null), 1500)
  }

  const sessionLabel = (s: ChatSession) => {
    const firstUser = s.messages?.find((m) => m.sender === "user")
    return firstUser?.content?.slice(0, 40) || s.role
  }

  if (!token) {
    return (
      <GuestWall
        icon={<GraduationCap className="w-7 h-7 text-primary" />}
        feature="AI Teacher"
        description="Have a real conversation with an AI that knows your curriculum. Ask anything — concept questions, architecture trade-offs, code review — and get answers grounded in your lesson content."
        bullets={[
          "Persistent chat sessions saved to your account",
          "Answers grounded in your lesson material (no hallucinations)",
          "Topic-filtered: choose the technology context per session",
          "Streamed responses — no waiting for the full answer",
        ]}
      />
    )
  }

  return (
    <div className="flex h-[calc(100vh-80px)] -mx-4 -my-4 md:-mx-6 md:-my-6 bg-[#0f1714] overflow-hidden">
      {/* Sessions sidebar */}
      <section className="w-72 border-r border-[#3a4a40]/10 flex flex-col bg-[#0a100d] shrink-0">
        <div className="p-4 border-b border-[#3a4a40]/10 space-y-2">
          <label className="block text-xs font-semibold text-on-surface-variant">New conversation</label>
          <div className="flex gap-2">
            {/* Custom themed persona dropdown */}
            <div className="relative flex-1">
              <button
                type="button"
                onClick={() => setRoleOpen((v) => !v)}
                className="w-full flex items-center justify-between gap-2 rounded-lg border border-[#3a4a40]/30 bg-[#0f1714] px-3 py-2 text-xs text-on-surface hover:border-primary/40 transition-colors"
              >
                <span className="truncate">{newRole}</span>
                <ChevronDown className={`w-3.5 h-3.5 shrink-0 transition-transform ${roleOpen ? "rotate-180" : ""}`} />
              </button>
              {roleOpen && (
                <>
                  <div className="fixed inset-0 z-10" onClick={() => setRoleOpen(false)} />
                  <div className="absolute z-20 mt-1 w-full max-h-60 overflow-y-auto rounded-lg border border-[#3a4a40]/40 bg-[#131c17] shadow-xl py-1 animate-fade">
                    {personas.map((p) => (
                      <button
                        key={p}
                        onClick={() => { setNewRole(p); setRoleOpen(false) }}
                        className={`w-full text-left px-3 py-2 text-xs transition-colors ${
                          newRole === p ? "bg-primary/15 text-primary font-semibold" : "text-on-surface-variant hover:bg-[#233029] hover:text-on-surface"
                        }`}
                      >
                        {p}
                      </button>
                    ))}
                  </div>
                </>
              )}
            </div>
            <button
              onClick={() => startSession()}
              title="Start new conversation"
              className="rounded-lg bg-primary text-[#04261b] font-bold px-3 hover:opacity-90 active:scale-95 transition-all"
            >
              <Plus className="w-4 h-4" />
            </button>
          </div>
        </div>

        <div className="flex-1 overflow-y-auto p-3 space-y-1">
          {sessions.length === 0 ? (
            <p className="text-[11px] text-on-surface-variant text-center mt-6 px-4">No conversations yet. Start one above.</p>
          ) : (
            sessions.map((s) => (
              <div
                key={s.id}
                onClick={() => loadSession(s.id)}
                className={`group w-full text-left px-3 py-2.5 rounded-lg flex items-center gap-2 cursor-pointer transition-colors ${
                  activeId === s.id ? "bg-[#233029] text-on-surface" : "text-on-surface-variant hover:bg-[#18221d]"
                }`}
              >
                <GraduationCap className="w-4 h-4 shrink-0 text-primary" />
                <div className="min-w-0 flex-1">
                  <p className="text-xs font-medium truncate">{sessionLabel(s)}</p>
                  <p className="text-[10px] text-on-surface-variant truncate">{s.role} · {timeAgo(s.created_at)}</p>
                </div>
                <button
                  onClick={(e) => deleteSession(e, s.id)}
                  title="Delete conversation"
                  className="opacity-0 group-hover:opacity-100 text-on-surface-variant hover:text-red-400 transition-all shrink-0"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            ))
          )}
        </div>
      </section>

      {/* Conversation */}
      <section className="flex-1 flex flex-col min-w-0">
        {!activeId ? (
          <div className="flex-1 flex flex-col items-center justify-center text-center p-8">
            <Sparkles className="w-10 h-10 text-primary mb-3" />
            <h3 className="font-bold text-on-surface text-lg">AI Teacher</h3>
            <p className="text-sm mt-1 max-w-sm text-on-surface-variant">Pick a tutor and ask anything — or jump in with a starter below.</p>
            <div className="mt-6 grid sm:grid-cols-2 gap-2 max-w-lg w-full">
              {STARTERS.map((p) => (
                <button
                  key={p}
                  onClick={() => sendText(p)}
                  className="text-left text-sm px-4 py-3 rounded-xl border border-[#3a4a40]/30 bg-[#18221d] text-on-surface hover:border-primary/40 hover:bg-[#1d2a23] lift transition-all"
                >
                  <Sparkles className="w-3.5 h-3.5 text-primary inline mr-2" />{p}
                </button>
              ))}
            </div>
          </div>
        ) : (
          <>
            <div ref={scrollRef} className="flex-1 overflow-y-auto p-6 space-y-4">
              {messages.length === 0 ? (
                <div className="h-full flex flex-col items-center justify-center text-center text-on-surface-variant">
                  <MessageSquare className="w-8 h-8 mb-3 opacity-40" />
                  <p className="text-xs mb-4">Ask anything to begin, or try:</p>
                  <div className="grid sm:grid-cols-2 gap-2 max-w-lg w-full">
                    {STARTERS.map((p) => (
                      <button
                        key={p}
                        onClick={() => sendText(p)}
                        className="text-left text-sm px-4 py-3 rounded-xl border border-[#3a4a40]/30 bg-[#18221d] text-on-surface hover:border-primary/40 hover:bg-[#1d2a23] lift transition-all"
                      >
                        <Sparkles className="w-3.5 h-3.5 text-primary inline mr-2" />{p}
                      </button>
                    ))}
                  </div>
                </div>
              ) : (
                messages.map((m) => (
                  <div key={m.id} className={`group flex ${m.sender === "user" ? "justify-end" : "justify-start"}`}>
                    <div className={`relative max-w-[80%] rounded-2xl px-4 py-3 text-sm leading-relaxed ${
                      m.sender === "user" ? "bg-primary text-[#04261b] font-medium" : "bg-[#18221d] border border-[#3a4a40]/15 text-on-surface"
                    }`}>
                      {m.sender === "ai" ? <Markdown>{m.content}</Markdown> : m.content}
                      {m.sender === "ai" && m.content && (
                        <button
                          onClick={() => copyMsg(m.id, m.content)}
                          title="Copy"
                          className="absolute -bottom-2 -right-2 opacity-0 group-hover:opacity-100 transition-opacity bg-[#233029] border border-[#3a4a40]/40 rounded-md p-1 text-on-surface-variant hover:text-on-surface"
                        >
                          {copiedId === m.id ? <Check className="w-3 h-3 text-emerald-300" /> : <Copy className="w-3 h-3" />}
                        </button>
                      )}
                    </div>
                  </div>
                ))
              )}
              {aiLoading && (
                <div className="flex justify-start">
                  <div className="bg-[#18221d] border border-[#3a4a40]/15 text-on-surface-variant rounded-2xl px-4 py-3 text-sm flex items-center gap-1.5">
                    <Sparkles className="w-4 h-4 text-primary" />
                    <span className="flex gap-1">
                      <span className="w-1.5 h-1.5 rounded-full bg-primary/70 animate-bounce" style={{ animationDelay: "0ms" }} />
                      <span className="w-1.5 h-1.5 rounded-full bg-primary/70 animate-bounce" style={{ animationDelay: "150ms" }} />
                      <span className="w-1.5 h-1.5 rounded-full bg-primary/70 animate-bounce" style={{ animationDelay: "300ms" }} />
                    </span>
                  </div>
                </div>
              )}
            </div>

            <form onSubmit={onSubmit} className="p-4 border-t border-[#3a4a40]/10 bg-[#0a100d] flex gap-2 items-end">
              <textarea
                ref={inputRef}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={onKeyDown}
                rows={1}
                placeholder="Ask the AI Teacher…  (Enter to send, Shift+Enter for newline)"
                className="flex-1 resize-none max-h-32 rounded-lg border border-[#3a4a40]/30 bg-[#0f1714] px-4 py-3 text-sm text-on-surface placeholder-on-surface-variant focus:outline-none focus:ring-2 focus:ring-primary/40"
              />
              <button
                type="submit"
                disabled={aiLoading || !input.trim()}
                className="rounded-lg bg-primary text-[#04261b] px-4 py-3 hover:opacity-90 disabled:opacity-40 disabled:cursor-not-allowed active:scale-95 transition-all"
              >
                <Send className="w-4 h-4" />
              </button>
            </form>
          </>
        )}
      </section>
    </div>
  )
}
