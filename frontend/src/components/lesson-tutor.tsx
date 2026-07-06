/*
 * Praxis924 — lesson-anchored "Ask the Tutor" drawer (RAG-grounded in the lesson).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
"use client"

import { useEffect, useRef, useState } from "react"
import { MessageSquare, Sparkles, Send, X } from "lucide-react"
import { TutorMessage } from "../services/content-service"
import { streamPost } from "../services/stream"
import { Markdown } from "./markdown"

export function LessonTutor({ lessonId, lessonTitle }: { lessonId: string; lessonTitle: string }) {
  const [open, setOpen] = useState(false)
  const [query, setQuery] = useState("")
  const [history, setHistory] = useState<TutorMessage[]>([])
  const [loading, setLoading] = useState(false)
  const scrollRef = useRef<HTMLDivElement>(null)
  const abortRef = useRef<AbortController | null>(null)

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" })
  }, [history, loading])

  // Stop the stream (and its setHistory calls) when the drawer unmounts.
  useEffect(() => () => abortRef.current?.abort(), [])

  const send = async (e: React.FormEvent) => {
    e.preventDefault()
    const q = query.trim()
    if (!q || loading) return
    const prior = history
    // Append the user turn + an empty assistant turn we stream into.
    setHistory((h) => [...h, { role: "user", content: q }, { role: "assistant", content: "" }])
    setQuery("")
    setLoading(true)
    const appendToLast = (t: string) =>
      setHistory((h) => {
        const copy = [...h]
        copy[copy.length - 1] = { role: "assistant", content: copy[copy.length - 1].content + t }
        return copy
      })
    const ctrl = new AbortController()
    abortRef.current = ctrl
    try {
      await streamPost(`/content/items/${lessonId}/tutor/stream`, { query: q, history: prior }, appendToLast, ctrl.signal)
    } catch (err: any) {
      if (err?.name !== "AbortError") {
        setHistory((h) => {
          const copy = [...h]
          copy[copy.length - 1] = { role: "assistant", content: "Sorry — I couldn't reach the tutor right now. Please try again." }
          return copy
        })
      }
    } finally {
      setLoading(false)
    }
  }

  return (
    <>
      {/* Floating toggle */}
      <button
        onClick={() => setOpen((v) => !v)}
        className="fixed bottom-6 right-6 z-[60] inline-flex items-center gap-2 pl-4 pr-5 py-3.5 rounded-full bg-primary text-[#04261b] shadow-xl shadow-primary/20 border border-primary/40 hover:scale-105 active:scale-95 transition-transform font-bold"
      >
        <MessageSquare className="w-5 h-5" />
        <span className="text-sm font-bold">Ask the Tutor</span>
      </button>

      {/* Backdrop */}
      {open && <div className="fixed inset-0 z-[60] bg-black/40 sm:hidden" onClick={() => setOpen(false)} />}

      {/* Drawer */}
      <div
        className={`fixed top-0 right-0 z-[61] h-screen w-full sm:w-96 bg-[#0f1714] border-l border-[#3a4a40]/20 shadow-2xl flex flex-col transition-transform duration-300 ${
          open ? "translate-x-0" : "translate-x-full"
        }`}
      >
        <div className="p-4 bg-[#0a100d] border-b border-[#3a4a40]/15 flex items-center justify-between">
          <div className="flex items-center gap-2 min-w-0">
            <Sparkles className="w-5 h-5 text-primary shrink-0" />
            <div className="min-w-0">
              <h4 className="text-sm font-bold text-on-surface">AI Tutor</h4>
              <p className="text-[10px] text-on-surface-variant truncate">Anchored to: {lessonTitle}</p>
            </div>
          </div>
          <button
            onClick={() => setOpen(false)}
            className="p-1.5 rounded-lg bg-[#18221d] text-on-surface-variant hover:text-on-surface"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div ref={scrollRef} className="flex-1 overflow-y-auto p-4 space-y-4">
          {history.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center text-center px-6 text-on-surface-variant">
              <MessageSquare className="w-8 h-8 mb-2 opacity-40" />
              <p className="text-xs font-semibold text-on-surface">Ask anything about this lesson</p>
              <p className="text-[10px] mt-1">Grounded in this lesson&apos;s content — request examples, clarify a concept, or go deeper.</p>
            </div>
          ) : (
            history.map((m, i) => (
              <div key={i} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
                <div
                  className={`max-w-[85%] rounded-2xl px-3.5 py-2.5 text-xs leading-relaxed ${
                    m.role === "user"
                      ? "bg-primary text-[#04261b] font-medium"
                      : "bg-[#18221d] border border-[#3a4a40]/15 text-on-surface"
                  }`}
                >
                  {m.role === "assistant" ? <Markdown>{m.content}</Markdown> : m.content}
                </div>
              </div>
            ))
          )}
          {loading && (
            <div className="flex justify-start">
              <div className="bg-[#18221d] border border-[#3a4a40]/15 text-on-surface-variant rounded-2xl px-4 py-3 text-xs flex items-center gap-2 animate-pulse">
                <Sparkles className="w-3.5 h-3.5 text-primary" /> Thinking…
              </div>
            </div>
          )}
        </div>

        <form onSubmit={send} className="p-3 bg-[#0a100d] border-t border-[#3a4a40]/15 flex gap-2">
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Ask the tutor…"
            className="flex-1 bg-[#0f1714] border border-[#3a4a40]/30 rounded-xl px-3 py-2 text-xs text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40"
          />
          <button
            type="submit"
            disabled={loading}
            className="p-2 bg-primary hover:opacity-90 disabled:opacity-50 text-[#04261b] rounded-xl transition-all"
          >
            <Send className="w-4 h-4" />
          </button>
        </form>
      </div>
    </>
  )
}
