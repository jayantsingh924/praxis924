/*
 * Praxis924 — learner: lesson viewer (focused reading view; practice opens in a dedicated workspace).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
"use client"

import { useEffect, useRef, useState } from "react"
import { useParams, useRouter } from "next/navigation"
import {
  ArrowLeft,
  ArrowUpRight,
  Loader2,
  BookText,
  ChevronDown,
  Dumbbell,
  Maximize2,
  Minimize2,
  PanelLeftClose,
  PanelLeftOpen,
  X,
  Share2,
  Lock,
  Lightbulb,
  Sparkles,
} from "lucide-react"
import { contentService, LearnerLesson } from "../../../../../services/content-service"
import { SECTION_LABELS, extractError, Citation } from "../../../../../services/admin-service"
import { Markdown } from "../../../../../components/markdown"
import { LessonChapters } from "../../../../../components/lesson-chapters"
import { InstagramShare } from "../../../../../components/instagram-share"
import { LessonEngagementBar } from "../../../../../components/lesson-engagement-bar"
import { LessonNotes } from "../../../../../components/lesson-notes"
import { LessonDiscussion } from "../../../../../components/lesson-discussion"
import { SuggestEditModal } from "../../../../../components/suggest-edit-modal"
import { useUIStore } from "../../../../../store/use-ui-store"
import { useAuthStore } from "../../../../../store/use-auth-store"

const LEVEL_STYLES: Record<string, string> = {
  basic: "text-emerald-300 bg-emerald-500/10",
  intermediate: "text-amber-300 bg-amber-500/10",
  advanced: "text-rose-300 bg-rose-500/10",
}

export default function LessonViewerPage() {
  const router = useRouter()
  const params = useParams()
  const lessonId = params.lessonId as string
  const token = useAuthStore((s) => s.token)
  const [lesson, setLesson] = useState<LearnerLesson | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  // Chapter nav (docs-style table of contents). Persistent rail on desktop; drawer on mobile.
  const [showChapters, setShowChapters] = useState(true)
  const [mobileChapters, setMobileChapters] = useState(false)

  // Distraction-free reading mode (hides the app shell; optional native fullscreen).
  const focusMode = useUIStore((state) => state.focusMode)
  const setFocusMode = useUIStore((state) => state.setFocusMode)

  const enterFocus = async () => {
    setFocusMode(true)
    try {
      await document.documentElement.requestFullscreen?.()
    } catch {
      /* native fullscreen optional; focus styling still applies */
    }
  }
  const exitFocus = async () => {
    setFocusMode(false)
    try {
      if (document.fullscreenElement) await document.exitFullscreen?.()
    } catch {
      /* ignore */
    }
  }

  // If the user leaves native fullscreen (Esc), drop focus mode too so chrome returns.
  useEffect(() => {
    const onFsChange = () => {
      if (!document.fullscreenElement) setFocusMode(false)
    }
    document.addEventListener("fullscreenchange", onFsChange)
    return () => document.removeEventListener("fullscreenchange", onFsChange)
  }, [setFocusMode])

  // Never leave another page stuck in focus mode when navigating away.
  useEffect(() => {
    return () => setFocusMode(false)
  }, [setFocusMode])

  // Attribute activity-heartbeat time-spent to this lesson while it's open.
  const setActiveLessonId = useUIStore((state) => state.setActiveLessonId)
  useEffect(() => {
    setActiveLessonId(lessonId)
    return () => setActiveLessonId(null)
  }, [lessonId, setActiveLessonId])

  // Reading progress for the slim top bar (tracks the study-guide scroll container).
  const readRef = useRef<HTMLDivElement>(null)
  const [readProgress, setReadProgress] = useState(0)
  const onReadScroll = () => {
    const el = readRef.current
    if (!el) return
    const max = el.scrollHeight - el.clientHeight
    setReadProgress(max > 0 ? Math.min(100, (el.scrollTop / max) * 100) : 0)
  }

  // Instagram carousel share modal.
  const [sharing, setSharing] = useState(false)

  // "Suggest an edit" — null = closed, undefined = whole-lesson report, id = section report.
  const [suggestSectionId, setSuggestSectionId] = useState<string | null | undefined>(null)

  useEffect(() => {
    // active flag: quickly switching lessons via the chapters rail races two
    // fetches — without it the slower (older) response wins and the page shows
    // the wrong lesson under the new URL. Also reset loading/error per lesson.
    let active = true
    setLoading(true)
    setError(null)
    contentService
      .getLesson(lessonId)
      .then((l) => { if (active) setLesson(l) })
      .catch((e) => { if (active) { setLesson(null); setError(extractError(e, "Lesson not found")) } })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [lessonId])

  if (loading) return <div className="flex justify-center py-16"><Loader2 className="w-6 h-6 animate-spin text-primary" /></div>
  if (!lesson) return <p className="text-red-400 text-sm">{error || "Lesson not found"}</p>

  const exerciseCount = lesson.exercises.length
  const citationCount = lesson.citations.length

  return (
    <div className={focusMode ? "" : "flex gap-6 lg:gap-8"}>
      {/* Floating exit button while in focus mode (app chrome is hidden) */}
      {focusMode && (
        <button
          onClick={exitFocus}
          title="Exit focus mode (Esc)"
          className="fixed top-4 right-4 z-50 inline-flex items-center gap-1.5 text-xs font-bold px-3 py-2 rounded-lg bg-[#18221d] border border-[#3a4a40]/30 text-on-surface-variant hover:text-on-surface hover:bg-[#233029] transition-colors shadow-lg"
        >
          <Minimize2 className="w-4 h-4" /> Exit focus
        </button>
      )}

      {/* Chapter rail: docs-style table of contents (desktop, collapsible) */}
      {!focusMode && showChapters && (
        <aside className="hidden lg:block lg:w-60 lg:shrink-0 lg:h-[calc(100vh-7rem)] lg:overflow-y-auto lg:pr-1">
          <LessonChapters frameworkId={lesson.framework_id} currentId={lessonId} />
        </aside>
      )}

      {/* Chapter drawer (mobile) */}
      {!focusMode && mobileChapters && (
        <div className="lg:hidden fixed inset-0 z-50 flex">
          <div className="absolute inset-0 bg-black/60 backdrop-blur-sm" onClick={() => setMobileChapters(false)} />
          <div className="relative w-72 max-w-[80vw] h-full bg-[#0f1714] border-r border-[#3a4a40]/20 p-4 overflow-y-auto animate-slide-in-left">
            <div className="flex items-center justify-end mb-2">
              <button
                onClick={() => setMobileChapters(false)}
                aria-label="Close chapters"
                className="inline-flex items-center justify-center w-8 h-8 rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-[#233029] transition-colors"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <LessonChapters frameworkId={lesson.framework_id} currentId={lessonId} onNavigate={() => setMobileChapters(false)} />
          </div>
        </div>
      )}

      {/* Reading column: a comfortable, centred measure that scrolls independently on desktop.
          overflow-x-hidden is deliberate — `overflow-y-auto` alone promotes overflow-x to `auto`
          (CSS: the two axes can't be visible+scroll), so any child a hair too wide (a long code
          line, an unbreakable URL) would add a horizontal scrollbar to the whole pane. A reading
          column should only scroll vertically; genuinely-wide children (code blocks) keep their
          own internal horizontal scroll. min-w-0 lets the column shrink inside the flex row. */}
      <div
        ref={readRef}
        onScroll={onReadScroll}
        className={focusMode ? "w-full min-w-0" : "w-full min-w-0 lg:flex-1 lg:h-[calc(100vh-7rem)] lg:overflow-y-auto overflow-x-hidden"}
      >
        {/* Reading measure: hugs the chapters rail when it's open (no dead gap), widens + centres when collapsed. */}
        <div className={`w-full min-w-0 space-y-6 transition-[max-width] duration-300 ${focusMode ? "mx-auto max-w-3xl px-4 py-8" : showChapters ? "max-w-5xl lg:px-2" : "mx-auto max-w-[96rem] lg:px-8"}`}>
          {/* Sticky top bar: reading progress + actions */}
          <div className="sticky top-0 z-20 -mt-1 pt-1 bg-[#0f1714]/85 backdrop-blur-md">
            <div className="h-1 w-full rounded-full bg-[#233029] overflow-hidden">
              <div
                className="h-full rounded-full bg-gradient-to-r from-primary to-[#10c98c] transition-[width] duration-150 ease-out"
                style={{ width: `${readProgress}%` }}
              />
            </div>
            {/* flex-nowrap + overflow-x-auto: on narrow phones the two control
                groups don't fit one row — scroll horizontally instead of
                clipping or wrapping mid-toolbar. */}
            <div className="flex items-center justify-between gap-2 py-3 overflow-x-auto flex-nowrap">
              <div className="flex items-center gap-1.5 shrink-0">
                <button onClick={() => router.back()} className="inline-flex items-center gap-1 text-sm text-on-surface-variant hover:text-on-surface transition-colors shrink-0">
                  <ArrowLeft className="w-4 h-4" /> Back
                </button>
                {/* Chapters: drawer on mobile, rail toggle on desktop */}
                <button
                  onClick={() => setMobileChapters(true)}
                  title="Chapters"
                  className="lg:hidden inline-flex items-center gap-1.5 text-xs px-2.5 py-1.5 rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-[#233029] transition-colors"
                >
                  <BookText className="w-4 h-4" /> Chapters
                </button>
                <button
                  onClick={() => setShowChapters((v) => !v)}
                  title={showChapters ? "Hide chapters" : "Show chapters"}
                  className="hidden lg:inline-flex items-center gap-1.5 text-xs px-2.5 py-1.5 rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-[#233029] transition-colors"
                >
                  {showChapters ? <PanelLeftClose className="w-4 h-4" /> : <PanelLeftOpen className="w-4 h-4" />}
                  <span className="hidden sm:inline">Chapters</span>
                </button>
              </div>
              <div className="flex items-center gap-1.5 shrink-0">
                {!focusMode && token && <LessonEngagementBar lessonId={lessonId} />}
                {!focusMode && token && (
                  <a
                    href={`/chat?lesson_id=${lessonId}`}
                    title="Ask Lucy about this lesson"
                    className="inline-flex items-center gap-1.5 text-xs font-bold px-2.5 py-1.5 rounded-lg text-primary hover:bg-primary/10 transition-colors"
                  >
                    <Sparkles className="w-4 h-4" /> <span className="hidden sm:inline">Ask Lucy</span>
                  </a>
                )}
                {!focusMode && token && <LessonNotes lessonId={lessonId} />}
                <button
                  onClick={() => setSharing(true)}
                  title="Share as an Instagram carousel"
                  className="inline-flex items-center justify-center w-8 h-8 rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-[#233029] transition-colors"
                >
                  <Share2 className="w-4 h-4" />
                </button>
                <button
                  onClick={focusMode ? exitFocus : enterFocus}
                  title={focusMode ? "Exit fullscreen" : "Fullscreen reading"}
                  className="inline-flex items-center justify-center w-8 h-8 rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-[#233029] transition-colors"
                >
                  {focusMode ? <Minimize2 className="w-4 h-4" /> : <Maximize2 className="w-4 h-4" />}
                </button>
              </div>
            </div>
          </div>

          {/* Lesson header */}
          <div>
            <div className="flex items-center gap-2">
              <span className={`text-[10px] uppercase tracking-wider px-2 py-1 rounded ${LEVEL_STYLES[lesson.level] || ""}`}>{lesson.level}</span>
              {lesson.topic && <span className="text-xs text-on-surface-variant">{lesson.topic}</span>}
            </div>
            <h1 className="text-3xl font-extrabold mt-2 tracking-tight bg-gradient-to-r from-[#10e0a0] via-[#5eead4] to-[#10c98c] bg-clip-text text-transparent animate-gradient-x bg-[length:200%_auto]">{lesson.title}</h1>
            {lesson.summary && <p className="text-on-surface-variant mt-2 leading-7">{lesson.summary}</p>}
          </div>

          {/* Sections — clean article flow (no heavy card chrome, comfortable rhythm) */}
          <div className="space-y-8">
            {lesson.sections.map((s, i) => (
              <section key={s.id} style={{ animationDelay: `${i * 80}ms` }} className={`animate-rise ${i > 0 ? "pt-8 border-t border-[#3a4a40]/15" : ""}`}>
                <div className="flex items-center justify-between gap-2 mb-4">
                  <h2 className="text-xl font-bold text-primary flex items-center gap-2.5">
                    <span className="h-5 w-1 rounded-full bg-gradient-to-b from-[#10e0a0] to-[#10c98c]" />
                    {SECTION_LABELS[s.section_type] || s.section_type}
                  </h2>
                  {!focusMode && token && (
                    <button
                      onClick={() => setSuggestSectionId(s.id)}
                      title="Suggest an edit to this section"
                      className="shrink-0 inline-flex items-center gap-1 text-[11px] text-on-surface-variant hover:text-primary transition-colors"
                    >
                      <Lightbulb className="w-3.5 h-3.5" /> Suggest an edit
                    </button>
                  )}
                </div>
                <Markdown>{s.content || ""}</Markdown>
              </section>
            ))}
          </div>

          {/* Practice — opens the focused full-screen workspace (quiz + Monaco + AI grader) */}
          {!focusMode && (
            <PracticeCallout lessonId={lessonId} exerciseCount={exerciseCount} loggedIn={!!token} />
          )}

          {/* Sources — RAG citations, shown as a closing reference section */}
          {!focusMode && citationCount > 0 && (
            <section className="bg-[#18221d] border border-[#3a4a40]/20 rounded-2xl p-6">
              <h2 className="text-lg font-bold text-primary mb-1 flex items-center gap-2">
                <span className="h-4 w-1 rounded-full bg-gradient-to-b from-[#10e0a0] to-[#10c98c]" />
                Sources
              </h2>
              <p className="text-xs text-on-surface-variant mb-3">Grounded on the following material retrieved via vector search.</p>
              <ol className="space-y-2">
                {lesson.citations.map((c, i) => (
                  <CitationItem key={c.id} c={c} index={i + 1} />
                ))}
              </ol>
            </section>
          )}

          {/* Discussion — reading is open to anyone viewing the published lesson;
              posting/replying/reporting require login. */}
          {!focusMode && <LessonDiscussion lessonId={lessonId} canPost={!!token} />}
        </div>
      </div>

      {/* Instagram carousel share — renders the lesson into downloadable 1080×1080 slides */}
      {sharing && <InstagramShare lesson={lesson} onClose={() => setSharing(false)} />}

      {/* Suggest an edit / report a content issue */}
      {suggestSectionId !== null && (
        <SuggestEditModal
          lessonId={lessonId}
          sectionId={suggestSectionId}
          onClose={() => setSuggestSectionId(null)}
        />
      )}
    </div>
  )
}

function PracticeCallout({ lessonId, exerciseCount, loggedIn }: { lessonId: string; exerciseCount: number; loggedIn: boolean }) {
  return (
    <section className="bg-gradient-to-br from-[#18221d] to-[#13201a] border border-primary/20 rounded-2xl p-6">
      <div className="flex items-start gap-4">
        <div className="w-11 h-11 rounded-xl bg-primary/10 border border-primary/20 grid place-items-center shrink-0">
          <Dumbbell className="w-5 h-5 text-primary" />
        </div>
        <div className="flex-1 min-w-0">
          <h2 className="text-base font-bold text-on-surface">Practice this lesson</h2>
          <p className="text-sm text-on-surface-variant mt-1 leading-relaxed">
            {exerciseCount > 0 ? `${exerciseCount} interactive exercise${exerciseCount > 1 ? "s" : ""}` : "Interactive exercises"} plus an AI-graded coding challenge, in a focused full-screen workspace.
          </p>
          <div className="mt-4">
            {loggedIn ? (
              <a
                href={`/practice/${lessonId}`}
                className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl text-sm font-bold bg-primary-container text-on-primary-container hover:bg-primary transition-all active:scale-[0.99]"
              >
                Open practice <ArrowUpRight className="w-4 h-4" />
              </a>
            ) : (
              <a
                href="/register"
                className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl text-sm font-bold border border-primary/30 text-primary hover:bg-primary/10 transition-colors"
              >
                <Lock className="w-3.5 h-3.5" /> Sign up to practice
              </a>
            )}
          </div>
        </div>
      </div>
    </section>
  )
}

function CitationItem({ c, index }: { c: Citation; index: number }) {
  const [expanded, setExpanded] = useState(false)
  const LONG = 220
  const isLong = c.snippet.length > LONG
  const shown = expanded || !isLong ? c.snippet : c.snippet.slice(0, LONG).trimEnd() + "…"
  // Relevance % is only meaningful for semantic (vector) matches that carry a score.
  const relevance = c.method === "vector" && typeof c.score === "number"
    ? Math.round(c.score * 100)
    : null

  return (
    <li className="bg-[#0f1714] border border-[#3a4a40]/20 rounded-xl p-4">
      <div className="flex items-center justify-between gap-2 mb-2">
        <div className="flex items-center gap-2 min-w-0">
          <span className="shrink-0 w-5 h-5 rounded-full bg-primary/10 text-primary text-[11px] font-bold grid place-items-center">
            {index}
          </span>
          <span className="text-sm font-medium text-on-surface truncate">
            {c.source_name || "Source"}
          </span>
        </div>
        {relevance !== null && (
          <span className="shrink-0 text-[10px] uppercase tracking-wider px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-300">
            {relevance}% match
          </span>
        )}
      </div>
      <p className="text-sm text-on-surface-variant whitespace-pre-wrap break-words">{shown}</p>
      {isLong && (
        <button
          onClick={() => setExpanded((v) => !v)}
          className="mt-2 inline-flex items-center gap-1 text-xs text-primary hover:underline"
        >
          <ChevronDown className={`w-3.5 h-3.5 transition-transform ${expanded ? "rotate-180" : ""}`} />
          {expanded ? "Show less" : "Show more"}
        </button>
      )}
    </li>
  )
}
