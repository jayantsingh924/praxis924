/*
 * Praxis924 — Lucy AI Teacher: real conversational chat (sessions + messages).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import React, { Suspense, useEffect, useRef, useState } from "react"
import { useRouter, useSearchParams } from "next/navigation"
import { Plus, Send, GraduationCap, Trash2, Check, Copy, BookOpen, Menu, X, Download, ShieldAlert, ArrowRight } from "lucide-react"
import Link from "next/link"
import { useAuthStore } from "@/shared/session/use-auth-store"
import { useUIStore } from "@/shared/store/use-ui-store"
import { chatService } from "@/domains/mentor/api/chat-service"
import { contentService } from "@/domains/curriculum/api/content-service"
import {
  streamAgui, LUCY_DAILY_LIMIT_CODE, CurriculumReference,
} from "@/domains/mentor/api/agui-stream"
import { Markdown } from "@/shared/ui/markdown/markdown"
import { GuestWall } from "@/domains/identity/components/guest-wall"
import { LucyFace } from "@/domains/mentor/components/lucy-face"
import { LucyExpression } from "@/domains/mentor/components/lucy-expression"
import { expressionFor } from "@/domains/mentor/lib/lucy-presence-map"
import { LUCY_CHAT, prettyTrack, chatOpener } from "@/domains/mentor/lib/lucy-voice"
import { lucyReturn, parseOrigin, type LucyOrigin } from "@/domains/mentor/lib/lucy-return"
import { useMentorPresence } from "@/domains/mentor/hooks/use-mentor-presence"
import { parseExplainTarget, type ExplainTarget } from "@/domains/learning/api/explain-service"
import { mentorService } from "@/domains/mentor/api/mentor-service"

interface ChatMessage {
  id: string; sender: string; content: string; created_at: string
  style_used?: string | null; grounding_source?: string | null
  // Backend-derived citations for this turn (AG-UI CUSTOM "curriculum_references").
  references?: CurriculumReference[]
  // A coded refusal/failure rendered in place of a reply — styled as a notice,
  // not as something Lucy "said".
  isNotice?: boolean
}
interface ChatSession {
  id: string; role: string; created_at: string; messages: ChatMessage[]
  lesson_id?: string | null; framework_id?: string | null; technology_id?: string | null
}

// Contextual starters live in lib/lucy-voice (LUCY_CHAT) — Lucy infers the current
// lesson server-side, so "today's lesson" is honest even in a cold session.

// Friendly labels for Lucy's auto-selected reply style (see lucy_service.select_style).
const STYLE_LABELS: Record<string, string> = {
  tech_grad: "Rule-first mode",
  default: "Example-first mode",
  topper_socratic: "Socratic mode",
  motivator: "Encouraging mode",
}

function triggerJsonDownload(filename: string, data: unknown): void {
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" })
  const url = URL.createObjectURL(blob)
  const a = document.createElement("a")
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  a.remove()
  URL.revokeObjectURL(url)
}

function storageKey(userId?: string): string {
  return `lucy_active_session_${userId || "anon"}`
}

function getStoredActiveId(userId?: string): string | null {
  if (typeof window === "undefined") return null
  try {
    return window.localStorage.getItem(storageKey(userId))
  } catch {
    return null
  }
}

function setStoredActiveId(userId: string | undefined, sessionId: string | null): void {
  if (typeof window === "undefined") return
  try {
    if (sessionId) window.localStorage.setItem(storageKey(userId), sessionId)
    else window.localStorage.removeItem(storageKey(userId))
  } catch {
    // ignore (private browsing / storage disabled)
  }
}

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

function ChatPageContent() {
  const router = useRouter()
  const searchParams = useSearchParams()
  const token = useAuthStore((s) => s.token)
  const user = useAuthStore((s) => s.user)
  const setMobileImmersive = useUIStore((s) => s.setMobileImmersive)
  // Context for the opening beat: what the learner is actually studying right now
  // (today's focus if a plan exists, else their track). Ambient — null is fine.
  const presence = useMentorPresence("dashboard")
  const studyingLabel =
    presence?.today_focus?.[0]?.lesson_title ||
    (user?.learning_track ? prettyTrack(user.learning_track) : "")

  // Slice 3C (ADR 0024 D6): chat OPENS knowing — a deterministic invitation from
  // the same active observations Mentor Notes narrates, in chat's own register (a
  // question, never the notes' insight sentence). Silent-absent: any failure keeps
  // the default opener.
  // D10: where the learner was when they opened Lucy. Held in state, not the URL —
  // the entry-point effect calls router.replace("/chat") to keep the address clean, so
  // the query is gone a tick later. Lost on refresh by design; lucyReturn() then falls
  // back to the session's own lesson and labels it honestly.
  const [origin, setOrigin] = useState<{ origin: LucyOrigin; lessonId: string; checkpoint: number | null } | null>(null)
  // The lesson block the learner opened Lucy from. Sent with every message of that session, so
  // a follow-up is about the same block; gone on refresh, like the origin above.
  const [explainRef, setExplainRef] = useState<{ sessionId: string; lessonId: string; ref: ExplainTarget } | null>(null)
  // D11: the title of the lesson THIS session is grounded in. Deliberately not
  // `presence.today_focus[0].lesson_title` — a learner can open Lucy from a lesson that is
  // not today's focus, and naming the wrong lesson is worse than naming none. Fetched from
  // the session's own `lesson_id`; any failure leaves it null and the generic starters stand.
  const [groundedTitle, setGroundedTitle] = useState<string | null>(null)
  const [opener, setOpener] = useState<string | null>(null)
  useEffect(() => {
    if (!token) return
    let alive = true
    mentorService.observations()
      .then((o) => { if (alive) setOpener(chatOpener(o.observations)) })
      .catch(() => { /* default opener stands */ })
    return () => { alive = false }
  }, [token])
  const openingLine = opener ?? LUCY_CHAT.emptyLine

  // Auth is read from localStorage synchronously, so branching the render on
  // `token` without this gate hydration-mismatches (server = guest, client's
  // first paint = logged-in). Same pattern as the dashboard layout.
  const [mounted, setMounted] = useState(false)
  useEffect(() => { setMounted(true) }, [])

  const [sessions, setSessions] = useState<ChatSession[]>([])
  const [activeId, setActiveId] = useState<string | null>(null)
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [input, setInput] = useState("")
  const [newRole, setNewRole] = useState("General Tutor")
  const [aiLoading, setAiLoading] = useState(false)
  const [copiedId, setCopiedId] = useState<string | null>(null)
  const [mobileSessionsOpen, setMobileSessionsOpen] = useState(false)
  const [exporting, setExporting] = useState(false)
  const [deletingData, setDeletingData] = useState(false)
  // Set when arriving via an exercise-result "Ask Lucy about this" entry point;
  // attached to the very next message sent, then cleared (one-shot).
  const [pendingExerciseAttemptId, setPendingExerciseAttemptId] = useState<string | null>(null)
  const scrollRef = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLTextAreaElement>(null)
  const streamAbortRef = useRef<AbortController | null>(null)
  // Mirrors `activeId` for use inside async callbacks (e.g. after a stream
  // finishes) where the state captured at call-time could be stale if the
  // learner switched conversations while the request was still in flight.
  const activeIdRef = useRef<string | null>(null)

  const activeLessonId = sessions.find((x) => x.id === activeId)?.lesson_id ?? null
  useEffect(() => {
    if (!activeLessonId) { setGroundedTitle(null); return }
    let alive = true
    contentService.getLesson(activeLessonId)
      .then((l) => { if (alive) setGroundedTitle(l?.title || null) })
      .catch(() => { if (alive) setGroundedTitle(null) })   // silent: generic starters stand
    return () => { alive = false }
  }, [activeLessonId])

  // Cancel any in-flight stream on unmount so tokens stop arriving (and stop
  // calling setMessages) after the user navigates away.
  useEffect(() => () => streamAbortRef.current?.abort(), [])

  useEffect(() => {
    if (!token) return   // guest — GuestWall renders below, no redirect
    chatService.listSessions().then(async (data: ChatSession[]) => {
      setSessions(data)

      // Arrived via an "Ask Lucy" entry point (e.g. the lesson viewer, or an
      // exercise result) — that takes priority over restoring whatever was
      // open before. Reuse an existing session already scoped to this lesson
      // rather than piling up a fresh one every time the learner clicks the button.
      const lessonIdParam = searchParams.get("lesson_id")
      const exerciseAttemptIdParam = searchParams.get("exercise_attempt_id")
      // D10: capture the origin BEFORE the router.replace below strips the query —
      // otherwise the one moment we know where the learner came from is thrown away.
      const originParam = parseOrigin(searchParams.get("from"))
      const cpRaw = searchParams.get("checkpoint")
      const cp = cpRaw !== null && /^\d+$/.test(cpRaw) ? Number(cpRaw) : null
      const blockParam = parseExplainTarget(searchParams)
      if (originParam && lessonIdParam) {
        setOrigin({ origin: originParam, lessonId: lessonIdParam, checkpoint: cp })
      }
      if (lessonIdParam) {
        const existing = data.find((s) => s.lesson_id === lessonIdParam)
        const opened = existing && await loadSession(existing.id)
          ? existing.id
          : await startSession(undefined, { lesson_id: lessonIdParam })
        if (opened && blockParam) {
          setExplainRef({ sessionId: opened, lessonId: lessonIdParam, ref: blockParam })
          setInput("I still don't get this part. Can you help?")
        }
        if (exerciseAttemptIdParam) {
          // Pre-populate the next message with this attempt's id (per design —
          // error-correction grounding is a per-message field, not a session-level
          // scope like lesson_id) and suggest a starter question the learner can edit/send.
          setPendingExerciseAttemptId(exerciseAttemptIdParam)
          setInput("Why did I get this wrong?")
        }
        router.replace("/chat")
        return
      }

      // Restore whichever session was open before a refresh/navigation, if it
      // still exists; otherwise fall back to the most recent one. If there are
      // no sessions at all, stay blank (first-time / all-deleted state).
      const storedId = getStoredActiveId(user?.id)
      const restored = data.find((s) => s.id === storedId)
      const target = restored || data[0]
      if (!target) { setStoredActiveId(user?.id, null); return }
      const ok = await loadSession(target.id)
      if (!ok) {
        // Stored session vanished server-side — fall back to the most recent one, if different.
        const fallback = data.find((s) => s.id !== target.id)
        if (fallback) await loadSession(fallback.id)
      }
    }).catch(console.error)
    // Default new sessions to the learner's own technology track, if known.
    contentService.listTechnologies().then((techs) => {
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

  // An open conversation owns the phone screen — same rule as /messages: the
  // bottom nav hides so it can't sit under the composer, and the mobile top bar
  // (Conversations / New chat) is the way back out.
  useEffect(() => {
    setMobileImmersive(!!activeId)
    return () => setMobileImmersive(false)
  }, [activeId, setMobileImmersive])

  // Auto-grow the composer. `rows={1}` is only a starting height — a textarea
  // does NOT grow on its own, so without this the box stayed one line tall and
  // everything past the first line scrolled inside it, dragging the caret out of
  // view as you typed. Height is re-measured from scrollHeight on every change
  // (reset to "auto" first, or it can only ever ratchet upwards); max-h-32 caps
  // it and the overflow flips to scrolling past that point.
  useEffect(() => {
    const el = inputRef.current
    if (!el) return
    el.style.height = "auto"
    el.style.height = `${el.scrollHeight}px`
  }, [input])

  useEffect(() => { activeIdRef.current = activeId }, [activeId])

  const loadSession = async (id: string): Promise<boolean> => {
    try {
      const data = await chatService.getSession(id)
      setActiveId(data.id)
      setMessages(data.messages || [])
      setStoredActiveId(user?.id, data.id)
      return true
    } catch (e) {
      console.error(e)
      // Stale/deleted session id (e.g. from another tab or stored pointer) — don't get stuck on it.
      setStoredActiveId(user?.id, null)
      return false
    }
  }

  const startSession = async (
    role?: string, curriculumScope?: { lesson_id?: string; framework_id?: string; technology_id?: string },
  ): Promise<string | null> => {
    try {
      const s = await chatService.createSession(role || newRole, curriculumScope)
      setSessions((prev) => [s, ...prev])
      setActiveId(s.id)
      setMessages([])
      setStoredActiveId(user?.id, s.id)
      return s.id
    } catch (e) { console.error(e); return null }
  }

  const deleteSession = async (e: React.MouseEvent, id: string) => {
    e.stopPropagation()
    try {
      await chatService.deleteSession(id)
      setSessions((prev) => prev.filter((s) => s.id !== id))
      if (activeId === id) {
        setActiveId(null)
        setMessages([])
        setStoredActiveId(user?.id, null)
      }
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
    // Mirror the first user message into the sidebar's session list right away —
    // sessionLabel() reads from here, and otherwise it keeps showing the generic
    // role/persona until the next full refetch (e.g. a page refresh).
    setSessions((prev) => prev.map((s) =>
      s.id === sid && !s.messages?.some((m) => m.sender === "user")
        ? { ...s, messages: [...(s.messages || []), { id: `tmp-label-${Date.now()}`, sender: "user", content: text, created_at: new Date().toISOString() }] }
        : s
    ))
    setAiLoading(true)
    const appendToAi = (t: string) =>
      setMessages((prev) => prev.map((m) => (m.id === aiId ? { ...m, content: m.content + t } : m)))
    const ctrl = new AbortController()
    streamAbortRef.current = ctrl
    const exerciseAttemptId = pendingExerciseAttemptId
    if (exerciseAttemptId) setPendingExerciseAttemptId(null)  // one-shot — only attaches to this message
    let refused = false
    try {
      await streamAgui(
        `/chat/sessions/${sid}/message/stream`,
        {
          content: text,
          ...(exerciseAttemptId ? { exercise_attempt_id: exerciseAttemptId } : {}),
          ...(explainRef?.sessionId === sid ? { lesson_id: explainRef.lessonId, explain: explainRef.ref } : {}),
        },
        {
          onDelta: appendToAi,
          // Backend-derived, never model-authored — safe to render as links.
          onReferences: (refs) =>
            setMessages((prev) => prev.map((m) => (m.id === aiId ? { ...m, references: refs } : m))),
          onError: (err) => {
            refused = true
            // A coded refusal is NOT a crash. Before AG-UI the status was
            // discarded and a quota exhaustion — the most common failure here —
            // read exactly like a bug.
            const msg =
              err.code === LUCY_DAILY_LIMIT_CODE
                ? `You've reached your daily Lucy limit${err.limit ? ` of ${err.limit} messages` : ""}. It resets tomorrow — your conversations are all still here.`
                : "Lucy couldn't finish that reply — the AI service is having trouble. Please try again."
            setMessages((prev) =>
              prev.map((m) => (m.id === aiId ? { ...m, content: msg, isNotice: true } : m)),
            )
          },
        },
        ctrl.signal,
      )
      // Re-sync with the DB-persisted truth — swaps the temp ids/content for
      // real ones and picks up style_used/grounding_source. Skipped after a
      // refusal (nothing was persisted for a pre-run 429) and when the learner
      // has since switched to a different conversation.
      if (!refused && activeIdRef.current === sid) await loadSession(sid)
    } catch (err: any) {
      if (err?.name !== "AbortError") {
        setMessages((prev) => prev.map((m) => (m.id === aiId ? { ...m, content: "Sorry — I couldn't respond right now. Please try again.", isNotice: true } : m)))
      }
    } finally {
      setAiLoading(false)
    }
  }

  const handleExport = async () => {
    setExporting(true)
    try {
      const data = await chatService.exportLucyData()
      triggerJsonDownload(`lucy_data_export_${new Date().toISOString().slice(0, 10)}.json`, data)
    } catch (e) {
      console.error(e)
    } finally {
      setExporting(false)
    }
  }

  const handleDeleteAllData = async () => {
    const confirmed = window.confirm(
      "Delete all of your Lucy chat data? This permanently removes every conversation and cannot be undone. Your account and other progress are not affected."
    )
    if (!confirmed) return
    setDeletingData(true)
    try {
      await chatService.deleteLucyData()
      setSessions([])
      setMessages([])
      setActiveId(null)
      setStoredActiveId(user?.id, null)
    } catch (e) {
      console.error(e)
    } finally {
      setDeletingData(false)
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

  const renderSessionList = (closeOnSelect: boolean) => (
    <>
      <div className="p-4 border-b border-[#3a4a40]/10">
        <button
          onClick={() => { startSession(); if (closeOnSelect) setMobileSessionsOpen(false) }}
          className="w-full flex items-center justify-center gap-2 rounded-lg border border-[#3a4a40]/30 bg-[#0f1714] px-3 py-2.5 text-sm font-semibold text-on-surface hover:border-primary/40 hover:bg-[#18221d] active:scale-[0.99] transition-all"
        >
          <Plus className="w-4 h-4 text-primary" />
          New chat
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-3 space-y-1">
        {sessions.length === 0 ? (
          <p className="text-[11px] text-on-surface-variant text-center mt-6 px-4">No conversations yet. Start one above.</p>
        ) : (
          sessions.map((s) => (
            <div
              key={s.id}
              onClick={() => { loadSession(s.id); if (closeOnSelect) setMobileSessionsOpen(false) }}
              className={`group w-full text-left px-3 py-2.5 rounded-lg flex items-center gap-2 cursor-pointer transition-colors ${
                activeId === s.id ? "bg-[#233029] text-on-surface" : "text-on-surface-variant hover:bg-[#18221d]"
              }`}
            >
              {s.lesson_id ? (
                <span title="Grounded in a lesson" className="shrink-0 inline-flex">
                  <BookOpen className="w-4 h-4 text-primary" />
                </span>
              ) : (
                <GraduationCap className="w-4 h-4 shrink-0 text-primary" />
              )}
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

      {/* GDPR self-service: export/delete the learner's own Lucy data. */}
      <div className="p-3 border-t border-[#3a4a40]/10 space-y-1">
        <button
          onClick={handleExport}
          disabled={exporting}
          className="w-full flex items-center gap-2 rounded-lg px-3 py-2 text-xs text-on-surface-variant hover:text-on-surface hover:bg-[#18221d] transition-colors disabled:opacity-50"
        >
          <Download className="w-3.5 h-3.5 shrink-0" />
          {exporting ? "Exporting…" : "Export my data"}
        </button>
        <button
          onClick={handleDeleteAllData}
          disabled={deletingData}
          className="w-full flex items-center gap-2 rounded-lg px-3 py-2 text-xs text-on-surface-variant hover:text-red-400 hover:bg-[#18221d] transition-colors disabled:opacity-50"
        >
          <ShieldAlert className="w-3.5 h-3.5 shrink-0" />
          {deletingData ? "Deleting…" : "Delete my Lucy data"}
        </button>
      </div>
    </>
  )

  if (!mounted) return null
  if (!token) {
    return (
      <GuestWall
        icon={<LucyFace size={30} />}
        feature="Lucy AI Teacher"
        description="Have a real conversation with Lucy, an AI that knows your curriculum. Ask anything — concept questions, architecture trade-offs, code review — and get answers grounded in your lesson content."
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
    // Height budget (same math as /messages): mobile = 100dvh − h-14 header
    // (3.5rem) − h-16 bottom nav (4rem) − 0.5rem slack = −8rem; desktop has no
    // bottom nav → −3.5rem. An open conversation hides the bottom nav
    // (mobileImmersive), so it gets the desktop budget on mobile too. dvh, not
    // vh: vh is the toolbars-retracted height on iOS Safari, which buries the
    // composer under the toolbar.
    // Right margin cancels exactly what <main> applied: its right padding is set inline to
    // max(1rem, var(--lucy-lane)), which beats md:p-6, so md:-mx-6 overshot by 8px and the
    // page scrolled sideways on desktop (same fix as /messages).
    <div
      className={`flex ${activeId ? "h-[calc(100dvh-3.5rem)]" : "h-[calc(100dvh-8rem)]"} md:h-[calc(100dvh-3.5rem)] -mx-4 -my-4 md:-mx-6 md:-my-6 bg-[#0f1714] overflow-hidden`}
      style={{ marginRight: "calc(-1 * max(1rem, var(--lucy-lane, 0px)))" }}
    >
      {/* Sessions sidebar (desktop) */}
      <section className="hidden md:flex w-72 border-r border-[#3a4a40]/10 flex-col bg-[#0a100d] shrink-0">
        {renderSessionList(false)}
      </section>

      {/* Sessions drawer (mobile) */}
      {mobileSessionsOpen && (
        <div className="md:hidden fixed inset-0 z-50 flex">
          <div className="absolute inset-0 bg-black/60 backdrop-blur-sm" onClick={() => setMobileSessionsOpen(false)} />
          <div className="relative w-72 max-w-[80vw] h-full bg-[#0a100d] border-r border-[#3a4a40]/20 flex flex-col animate-slide-in-left">
            <div className="flex items-center justify-between px-4 pt-4">
              <span className="text-sm font-bold text-primary">Conversations</span>
              <button
                onClick={() => setMobileSessionsOpen(false)}
                aria-label="Close conversations"
                className="inline-flex items-center justify-center w-8 h-8 rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-[#233029] transition-colors"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            {renderSessionList(true)}
          </div>
        </div>
      )}

      {/* Conversation */}
      <section className="flex-1 flex flex-col min-w-0">
        {/* Mobile top bar: open sessions drawer */}
        <div className="md:hidden shrink-0 flex items-center justify-between px-3 py-2.5 border-b border-[#3a4a40]/10 bg-[#0a100d]">
          <button
            onClick={() => setMobileSessionsOpen(true)}
            className="inline-flex items-center gap-2 px-2.5 py-1.5 rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-[#233029] transition-colors"
          >
            <Menu className="w-4 h-4" />
            <span className="text-xs font-semibold">Conversations</span>
          </button>
          <button
            onClick={() => startSession()}
            title="New chat"
            className="inline-flex items-center justify-center w-8 h-8 rounded-lg text-primary hover:bg-[#233029] transition-colors"
          >
            <Plus className="w-4 h-4" />
          </button>
        </div>
        {!activeId ? (
          // overflow-y-auto, not just flex-1: the outer container is
          // overflow-hidden, so on a short phone the last starter was clipped
          // with no way to scroll to it.
          /* The opening beat (owner IA pass): SHE asks, with context — never a role
             announcement ("Lucy AI Teacher" was a label; "What are we working on?"
             is a mentor). Her question = unprompted_question via the presence map. */
          <div className="flex-1 min-h-0 overflow-y-auto flex flex-col items-center justify-center text-center p-8">
            <LucyExpression expression={expressionFor("unprompted_question")} size="lg" priority className="mb-4" />
            <h3 className="font-headline-lg font-bold text-on-surface text-2xl">{openingLine}</h3>
            {studyingLabel && (
              <p className="text-sm mt-1.5 text-on-surface-variant">{LUCY_CHAT.studying(studyingLabel)}</p>
            )}
            <div className="mt-6 grid sm:grid-cols-2 gap-2 max-w-lg w-full">
              {LUCY_CHAT.starters(groundedTitle).map((p) => (
                <button
                  key={p}
                  onClick={() => sendText(p)}
                  className="text-left text-sm px-4 py-3 rounded-xl border border-[#3a4a40]/30 bg-[#18221d] text-on-surface hover:border-primary/40 hover:bg-[#1d2a23] lift transition-all"
                >
                  {p}
                </button>
              ))}
            </div>
          </div>
        ) : (
          <>
            {/* D10: the way back. The banner already said Lucy knows the lesson; it now
                also says how to get back to it. Same row on purpose — a learner deep in a
                lesson should not have to find the app nav to return to what they were
                doing. `min-w-0`/`truncate` keep the sentence from pushing the link off a
                375px screen; the link itself never wraps or shrinks. */}
            {(() => {
              const back = lucyReturn(
                origin?.origin ?? null,
                origin?.lessonId,
                sessions.find((s) => s.id === activeId)?.lesson_id,
                origin?.checkpoint,
                explainRef?.ref.block_id,
              )
              if (!back && !sessions.find((s) => s.id === activeId)?.lesson_id) return null
              return (
                <div className="flex items-center gap-2 px-4 py-2 text-xs text-primary bg-primary/5 border-b border-primary/10">
                  <BookOpen className="w-3.5 h-3.5 shrink-0" />
                  <span className="min-w-0 truncate">
                    Grounded in this lesson — Lucy already knows what you&apos;re studying.
                  </span>
                  {back && (
                    <Link
                      href={back.href}
                      className="ml-auto shrink-0 inline-flex items-center gap-1 font-bold rounded-lg px-2 py-1 hover:bg-primary/10 transition-colors"
                    >
                      {back.label} <ArrowRight className="w-3.5 h-3.5" />
                    </Link>
                  )}
                </div>
              )
            })()}
            <div ref={scrollRef} className="flex-1 overflow-y-auto p-6 space-y-4">
              {messages.length === 0 ? (
                <div className="h-full flex flex-col items-center justify-center text-center text-on-surface-variant">
                  <LucyExpression expression={expressionFor("unprompted_question")} size={104} className="mb-3" />
                  <p className="text-sm font-bold text-on-surface mb-4">{openingLine}</p>
                  <div className="grid sm:grid-cols-2 gap-2 max-w-lg w-full">
                    {LUCY_CHAT.starters(groundedTitle).map((p) => (
                      <button
                        key={p}
                        onClick={() => sendText(p)}
                        className="text-left text-sm px-4 py-3 rounded-xl border border-[#3a4a40]/30 bg-[#18221d] text-on-surface hover:border-primary/40 hover:bg-[#1d2a23] lift transition-all"
                      >
                        {p}
                      </button>
                    ))}
                  </div>
                </div>
              ) : (
                messages.map((m) => (
                  <div key={m.id} className={`group flex flex-col ${m.sender === "user" ? "items-end" : "items-start"}`}>
                    {m.sender === "ai" && m.style_used && (
                      <span className="text-[10px] text-primary/70 mb-1 px-1 inline-flex items-center gap-1">
                        {/* Was 12px: below the size at which any drawing of her is
                            legible. `xs` is the floor for her face. */}
                        <LucyFace size="xs" />
                        Lucy is in {(STYLE_LABELS[m.style_used] || m.style_used).toLowerCase()}
                      </span>
                    )}
                    {/* 90% on phones / 75% on desktop: an answer spanning the full pane reads
                        as a document, not a conversation — the visible margin is the bubble. */}
                    <div className={`relative max-w-[90%] md:max-w-[75%] rounded-2xl px-4 py-3 text-sm leading-relaxed ${
                      m.sender === "user"
                        ? "bg-primary text-[#04261b] font-medium"
                        : m.isNotice
                          ? "bg-amber-500/10 border border-amber-500/25 text-amber-100"
                          : "bg-[#18221d] border border-[#3a4a40]/15 text-on-surface"
                    }`}>
                      {m.sender === "ai" && !m.isNotice ? <Markdown>{m.content}</Markdown> : m.content}
                      {m.sender === "ai" && m.content && !m.isNotice && (
                        <button
                          onClick={() => copyMsg(m.id, m.content)}
                          title="Copy"
                          className="absolute -bottom-2 -right-2 opacity-0 group-hover:opacity-100 transition-opacity bg-[#233029] border border-[#3a4a40]/40 rounded-md p-1 text-on-surface-variant hover:text-on-surface"
                        >
                          {copiedId === m.id ? <Check className="w-3 h-3 text-emerald-300" /> : <Copy className="w-3 h-3" />}
                        </button>
                      )}
                    </div>
                    {/* Clickable curriculum citations. These come from the backend's
                        already-resolved grounding scope, never from the model, so the
                        links always point at something real. */}
                    {m.sender === "ai" && !!m.references?.length && (
                      <div className="mt-1.5 flex flex-wrap gap-1.5 max-w-[90%] md:max-w-[75%]">
                        {m.references.map((r) => (
                          <button
                            key={r.id}
                            onClick={() => router.push(r.url)}
                            title={`Open ${r.title}`}
                            className="inline-flex items-center gap-1 text-[11px] px-2 py-1 rounded-md bg-primary/10 border border-primary/25 text-primary hover:bg-primary/20 transition-colors"
                          >
                            <BookOpen className="w-3 h-3 shrink-0" />
                            <span className="truncate max-w-[180px]">{r.title}</span>
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                ))
              )}
              {aiLoading && (
                <div className="flex justify-start">
                  <div className="bg-[#18221d] border border-[#3a4a40]/15 text-on-surface-variant rounded-2xl px-4 py-3 text-sm flex items-center gap-1.5">
                    {/* Her face on the thinking bubble — real computation is running,
                        so the display is honest (A4). */}
                    <LucyFace size="sm" />
                    <span className="flex gap-1">
                      <span className="w-1.5 h-1.5 rounded-full bg-primary/70 animate-bounce" style={{ animationDelay: "0ms" }} />
                      <span className="w-1.5 h-1.5 rounded-full bg-primary/70 animate-bounce" style={{ animationDelay: "150ms" }} />
                      <span className="w-1.5 h-1.5 rounded-full bg-primary/70 animate-bounce" style={{ animationDelay: "300ms" }} />
                    </span>
                  </div>
                </div>
              )}
            </div>

            {pendingExerciseAttemptId && (
              <div className="flex items-center justify-between gap-2 px-4 py-2 text-xs text-primary bg-primary/5 border-t border-primary/10">
                <span className="flex items-center gap-1.5">
                  <BookOpen className="w-3.5 h-3.5" />
                  Your next message will be grounded in your recent exercise attempt.
                </span>
                <button
                  onClick={() => setPendingExerciseAttemptId(null)}
                  className="text-on-surface-variant hover:text-on-surface"
                >
                  <X className="w-3.5 h-3.5" />
                </button>
              </div>
            )}
            <form onSubmit={onSubmit} className="shrink-0 p-4 border-t border-[#3a4a40]/10 bg-[#0a100d] flex gap-2 items-end">
              {/* Short placeholder on purpose: the box auto-grows from typed
                  content, not from the placeholder, so a 1-line box with a
                  2-line placeholder clipped the second line (and a browser
                  extension's injected icons ate the rest of the row). The
                  Enter/Shift+Enter hint moved to a caption below, desktop-only —
                  it's meaningless on a touch keyboard anyway. */}
              <textarea
                ref={inputRef}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={onKeyDown}
                rows={1}
                placeholder="Ask Lucy…"
                className="flex-1 resize-none overflow-y-auto max-h-32 rounded-lg border border-[#3a4a40]/30 bg-[#0f1714] px-4 py-3 text-sm text-on-surface placeholder-on-surface-variant focus:outline-none focus:ring-2 focus:ring-primary/40"
              />
              <button
                type="submit"
                disabled={aiLoading || !input.trim()}
                className="rounded-lg bg-primary text-[#04261b] px-4 py-3 hover:opacity-90 disabled:opacity-40 disabled:cursor-not-allowed active:scale-95 transition-all"
              >
                <Send className="w-4 h-4" />
              </button>
            </form>
            {/* Desktop-only: the send/newline hint that used to crowd the
                placeholder. Hidden on phones, where it's meaningless anyway. */}
            <p className="hidden md:block px-4 pb-1.5 -mt-1 text-[10px] text-on-surface-variant/50">
              Enter to send · Shift+Enter for a new line
            </p>
          </>
        )}
      </section>
    </div>
  )
}

export default function ChatPage() {
  return (
    <Suspense fallback={<div className="flex justify-center py-16"><div className="w-6 h-6 animate-spin border-2 border-primary border-t-transparent rounded-full" /></div>}>
      <ChatPageContent />
    </Suspense>
  )
}
