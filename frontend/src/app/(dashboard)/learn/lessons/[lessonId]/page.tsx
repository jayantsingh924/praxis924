/*
 * Praxis924 — learner: lesson viewer (focused reading view; practice opens in a dedicated workspace).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect, useMemo, useRef, useState } from "react"
import { useParams, useRouter, useSearchParams } from "next/navigation"
import {
  ArrowLeft,
  ArrowUpRight,
  Loader2,
  BookText,
  ChevronDown,
  Clock,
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
  BadgeCheck,
  CheckCircle2,
  Eye,
} from "lucide-react"
import { contentService, LearnerLesson } from "@/domains/curriculum/api/content-service"
import { adminService } from "@/domains/curriculum/api/admin-service"
import { SECTION_LABELS, Citation, ContentSummary } from "@/domains/curriculum/types"
import { extractError } from "@/shared/api/errors"
import { summarizeCitations } from "@/domains/curriculum/lib/citation-display"
import { Markdown } from "@/shared/ui/markdown/markdown"
import { LessonChapters } from "@/domains/learning/components/lesson-chapters"
import { InstagramShare } from "@/domains/learning/components/instagram-share"
import { LessonEngagementBar } from "@/domains/community/components/lesson-engagement-bar"
import { LessonNotes } from "@/domains/community/components/lesson-notes"
import { LessonDiscussion } from "@/domains/community/components/lesson-discussion"
import { SuggestEditModal } from "@/domains/community/components/suggest-edit-modal"
import { LucyLessonIntro, LucyLessonOutro, useLessonContext } from "@/domains/mentor/components/lucy-lesson-frame"
import { LucyFace } from "@/domains/mentor/components/lucy-face"
import { ExerciseItem } from "@/domains/learning/components/exercise-item"
import { MENTOR_LOOP, LESSON_FINISH, CHECKPOINT, JOURNEY_ACTS } from "@/domains/mentor/lib/lucy-voice"
import { isPrimary, mark } from "@/domains/learning/api/journey-service"
import type { NextAction } from "@/domains/learning/api/journey-service"
import { CheckpointOverlay } from "@/domains/learning/components/checkpoint-overlay"
import { progressService, stateAtLeast } from "@/domains/learning/api/progress-service"
import type { LessonState, PriorAttempt } from "@/domains/learning/api/progress-service"
import { useUIStore } from "@/shared/store/use-ui-store"
import { useAuthStore } from "@/shared/session/use-auth-store"
import { useLanguage } from "@/shared/lib/i18n"

const LEVEL_STYLES: Record<string, string> = {
  basic: "text-emerald-300 bg-emerald-500/10",
  intermediate: "text-amber-300 bg-amber-500/10",
  advanced: "text-rose-300 bg-rose-500/10",
}

const WORDS_PER_MINUTE = 200

/** Rough word count across the summary + all sections -> "~N min read". Doesn't
 * bother stripping markdown syntax — close enough for an estimate. */
function estimateReadMinutes(lesson: LearnerLesson): number {
  const text = [lesson.summary || "", ...lesson.sections.map((s) => s.content || "")].join(" ")
  const words = text.trim().split(/\s+/).filter(Boolean).length
  return Math.max(1, Math.round(words / WORDS_PER_MINUTE))
}

/** For each glossary term, find the FIRST section (in display order) whose raw
 * markdown bolds it, and return {sectionId -> Set<lowercased term>} for just
 * that one section — the badge should only ever appear once per lesson. Pure
 * function computed once per lesson (not render-time state), so it's immune to
 * React StrictMode's dev-mode double-render. */
function computeGlossaryHighlights(
  glossary: LearnerLesson["glossary"], sections: LearnerLesson["sections"],
): Record<string, Set<string>> {
  const remaining = new Set((glossary || []).map((g) => g.term.trim().toLowerCase()))
  const bySection: Record<string, Set<string>> = {}
  const boldRegex = /\*\*(.+?)\*\*/g
  for (const s of sections) {
    const found = new Set<string>()
    let m: RegExpExecArray | null
    boldRegex.lastIndex = 0
    while ((m = boldRegex.exec(s.content || "")) !== null) {
      const key = m[1].trim().toLowerCase()
      if (remaining.has(key)) {
        found.add(key)
        remaining.delete(key)
      }
    }
    bySection[s.id] = found
  }
  return bySection
}

/** Isolated so its scroll-driven state updates re-render ONLY this slim bar,
 * never the page around it (which holds the actual lesson content — code
 * blocks, Mermaid diagrams, discussion thread). Listens to whichever element
 * is actually scrolling: `containerRef` on desktop (the split-pane has its
 * own `overflow-y-auto`), or the window on mobile (that pane has no internal
 * scroll there) — rAF-throttled either way so a scroll doesn't cause more
 * than one layout read + state update per frame. */
function ReadingProgressBar({
  containerRef, articleRef,
}: {
  containerRef: React.RefObject<HTMLDivElement | null>
  articleRef: React.RefObject<HTMLDivElement | null>
}) {
  const [progress, setProgress] = useState(0)
  const rafPending = useRef(false)

  useEffect(() => {
    const compute = () => {
      if (rafPending.current) return
      rafPending.current = true
      requestAnimationFrame(() => {
        rafPending.current = false
        const el = articleRef.current
        if (!el) return
        const rect = el.getBoundingClientRect()
        const total = rect.height - window.innerHeight
        const scrolled = -rect.top
        setProgress(total > 0 ? Math.min(100, Math.max(0, (scrolled / total) * 100)) : 0)
      })
    }
    const container = containerRef.current
    window.addEventListener("scroll", compute, { passive: true })
    window.addEventListener("resize", compute)
    container?.addEventListener("scroll", compute, { passive: true })
    compute()
    return () => {
      window.removeEventListener("scroll", compute)
      window.removeEventListener("resize", compute)
      container?.removeEventListener("scroll", compute)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  return (
    <div className="h-1 w-full rounded-full bg-[#233029] overflow-hidden">
      <div
        className="h-full rounded-full bg-gradient-to-r from-primary to-[#10c98c] transition-[width] duration-150 ease-out"
        style={{ width: `${progress}%` }}
      />
    </div>
  )
}

export default function LessonViewerPage() {
  const router = useRouter()
  const params = useParams()
  const lessonId = params.lessonId as string
  const token = useAuthStore((s) => s.token)

  // Auth comes out of localStorage synchronously, so the server renders this
  // toolbar as a guest while the client's very first paint already has the
  // engagement bar / Ask Lucy / Notes — a hydration mismatch (React #418) that
  // makes React throw away and re-render the subtree. Gating every token branch
  // behind `mounted` keeps the first paint identical on both sides; the real
  // controls appear a tick later as an ordinary update. Same pattern as the
  // dashboard layout.
  const [mounted, setMounted] = useState(false)
  useEffect(() => { setMounted(true) }, [])
  const isAuthed = mounted && !!token
  const searchParams = useSearchParams()
  const previewRevisionId = searchParams.get("preview")
  const [previewing, setPreviewing] = useState(false)
  const [previewLabel, setPreviewLabel] = useState("Previewing a saved version")
  const [lesson, setLesson] = useState<LearnerLesson | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  // Completion State Machine (contract 2026-07-31): the canonical per-lesson
  // state — derived server-side, consumed verbatim, never re-derived here
  // (Amendment 2: legacy `completed` branches are DELETED, not fallback'd).
  // Opening the lesson IS the first act (unread → reading), so the fetch and
  // the act are one idempotent call. Silent-absent on failure.
  const [lessonState, setLessonState] = useState<LessonState | null>(null)
  useEffect(() => {
    if (!isAuthed || !lessonId) return
    let alive = true
    progressService.openLesson(lessonId)
      .then((s) => { if (alive) setLessonState(s) })
      .catch(() => { /* state chip absent; the lesson still reads fine */ })
    return () => { alive = false }
  }, [isAuthed, lessonId])
  const refreshState = () => {
    progressService.lessonState(lessonId).then(setLessonState).catch(() => {})
  }

  // Step 2 (contract D5): the learner's prior answers, so a revisited checkpoint
  // shows what they answered instead of asking again from scratch.
  const [priors, setPriors] = useState<Record<string, PriorAttempt>>({})
  const [priorsReady, setPriorsReady] = useState(false)
  useEffect(() => {
    if (!isAuthed || !lessonId) return
    let alive = true
    progressService.lessonAttempts(lessonId)
      .then((r) => { if (alive) setPriors(Object.fromEntries(r.attempts.map((a) => [a.exercise_id, a]))) })
      .catch(() => { /* checkpoints render fresh */ })
      .finally(() => { if (alive) setPriorsReady(true) })
    return () => { alive = false }
  }, [isAuthed, lessonId])

  // Sibling lessons in the same framework, sorted basics→advanced — drives both Previous/Next
  // nav and the <LessonChapters> rail/drawer (passed down as a prop so it fetches only once
  // here instead of duplicating the same listLessons request itself).
  const [siblingChapters, setSiblingChapters] = useState<ContentSummary[]>([])
  const [siblingLoading, setSiblingLoading] = useState(true)
  const [neighbors, setNeighbors] = useState<{ prev: { id: string; title: string } | null; next: { id: string; title: string } | null }>({ prev: null, next: null })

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

  // Remember the last lesson opened so the Library home can offer a "Continue" shortcut.
  // Best-effort: private browsing / storage-disabled / quota-exceeded can throw here, and
  // this is a non-essential nicety — never let it break the lesson page itself.
  useEffect(() => {
    if (!lesson) return
    try {
    } catch {
      /* ignore */
    }
  }, [lesson])

  // Reading progress for the slim top bar. The %-complete STATE lives in its
  // own isolated <ReadingProgressBar> component (see below), not here — if it
  // lived in this page's state, every scroll-driven update would re-render
  // this WHOLE page (all sections, every CodeBlock/MermaidDiagram instance),
  // which is exactly what made scrolling feel janky/laggy.
  const readRef = useRef<HTMLDivElement>(null)
  const articleRef = useRef<HTMLDivElement>(null)

  // Instagram carousel share modal.
  const [sharing, setSharing] = useState(false)

  // Sources: collapsed to "[Primary] [+N more]" by default — expands to the full existing
  // per-citation list on click. Compact by default because most lessons carry far more
  // citations than a learner wants to scan; nothing here changes what's stored.
  const [sourcesExpanded, setSourcesExpanded] = useState(false)

  // "Suggest an edit" — null = closed, undefined = whole-lesson report, id = section report.
  const [suggestSectionId, setSuggestSectionId] = useState<string | null | undefined>(null)

  // Learner language. The lesson body is served per-language, so this MUST be a
  // fetch dependency — without it the header toggle changed the stored
  // preference while this already-fetched page kept its old text until a manual
  // refresh, which read as "the toggle does nothing".
  const language = useLanguage()
  // A language switch re-fetches the SAME lesson, so tearing the page down to a
  // skeleton is wrong — it flashes a full loading state for what should feel
  // like the words changing in place. `swapping` fades the current content
  // instead and leaves it on screen until the new copy lands.
  const prevLanguageRef = useRef(language)
  const [swapping, setSwapping] = useState(false)

  useEffect(() => {
    // active flag: quickly switching lessons via the chapters rail races two
    // fetches — without it the slower (older) response wins and the page shows
    // the wrong lesson under the new URL. Also reset loading/error per lesson.
    let active = true
    const languageOnlyChange = prevLanguageRef.current !== language
    prevLanguageRef.current = language
    if (languageOnlyChange) setSwapping(true)
    else setLoading(true)
    setError(null)
    contentService
      .getLesson(lessonId)
      .then(async (l) => {
        if (!active) return
        // PREVIEW MODE (?preview=<revisionId>): render an unpublished draft through the
        // REAL learner UI — the author's actual question is "how will a student see
        // this?", not "what changed on line 142". Only the lesson's PROSE is swapped;
        // everything else (progress, exercises, chapters) stays live, because the draft
        // is content, not a parallel universe. The revision endpoint is admin-only, so a
        // learner who guesses the URL simply gets the published lesson.
        if (previewRevisionId) {
          try {
            const rev = await adminService.getLessonRevision(lessonId, previewRevisionId)
            const bySlot = new Map((rev.sections || []).map((r) => [r.section_type, r.content || ""]))
            setLesson({
              ...l,
              sections: l.sections.map((sec) =>
                bySlot.has(sec.section_type) ? { ...sec, content: bySlot.get(sec.section_type)! } : sec,
              ),
            })
            setPreviewLabel(
              rev.is_draft
                ? "Previewing an unpublished AI draft"
                : `Previewing an older version (v${rev.revision_number})`,
            )
            setPreviewing(true)
            return
          } catch {
            setPreviewing(false)   // not an admin, or the draft is gone: show what learners see
          }
        }
        // D5 fix: `previewing` (and `previewLabel`) must be reset here too, not only in the
        // catch branch above. Without this, "Exit preview" (which navigates to this same URL
        // minus `?preview=`) correctly reloaded the LIVE lesson into `lesson`, but the stale
        // `previewing` state from the earlier preview session never cleared — the amber
        // preview banner stayed on screen over content that was, underneath it, already
        // genuinely live.
        setPreviewing(false)
        setPreviewLabel("Previewing a saved version")
        setLesson(l)
      })
      .catch((e) => { if (active) { setLesson(null); setError(extractError(e, "Lesson not found")) } })
      .finally(() => { if (active) { setLoading(false); setSwapping(false) } })
    return () => { active = false }
  }, [lessonId, previewRevisionId, language])

  // Fetch siblings once the lesson (and its framework_id) is known — feeds both the
  // Previous/Next nav below and the <LessonChapters> rail/drawer.
  useEffect(() => {
    if (!lesson) return
    let active = true
    setSiblingLoading(true)
    // Server-ordered path lessons + SERVER-computed neighbors (ADR 0021): the client no
    // longer sorts or index-derives navigation.
    contentService
      .getLessonContext(lessonId)
      .then((ctx) => {
        if (!active) return
        setSiblingChapters(ctx.lessons as unknown as ContentSummary[])
        setNeighbors({ prev: ctx.prev, next: ctx.next })
      })
      .catch(() => {})
      .finally(() => { if (active) setSiblingLoading(false) })
    return () => { active = false }
  }, [lesson?.framework_id, lessonId])

  const glossaryHighlights = useMemo(
    () => (lesson ? computeGlossaryHighlights(lesson.glossary, lesson.sections) : {}),
    [lesson],
  )
  const readMinutes = useMemo(() => (lesson ? estimateReadMinutes(lesson) : 0), [lesson])

  const prevChapter = neighbors.prev
  const nextChapter = neighbors.next

  // Mentor Loop state: which checkpoints were answered this session, and how.
  // evidenceKey re-pulls the lesson context after each answer, so the outro's
  // evidence strip MOVES in response to what the learner just did.
  const [checkResults, setCheckResults] = useState<Record<string, boolean>>({})
  const [evidenceKey, setEvidenceKey] = useState(0)
  // Step 2C: which checkpoint's focus layer is open (index into
  // checkpointExercises), or null. The lesson NEVER unmounts for it — that is
  // what keeps the reading position exact on close.
  const [openCheckpoint, setOpenCheckpoint] = useState<number | null>(null)
  const onCheckpointAnswered = (exerciseId: string, correct: boolean) => {
    setCheckResults((prev) => ({ ...prev, [exerciseId]: correct }))
  }
  // Server-derived truth only once the attempt is PERSISTED — re-deriving on the
  // immediate callback reads the state as it was before this answer.
  const onCheckpointRecorded = () => {
    setEvidenceKey((k) => k + 1)
    refreshState()
  }
  // The loop's Check beats: the lesson's own first two MCQs, one after each core
  // explanation section. Real exercises, real evidence (recordAttempt) — the same
  // question later in /practice is a revisit, and attempts are attempts.
  // R9 / A1: membership comes from the AUTHORITY (lesson_state_service), never from a
  // local "first two MCQs" rule. Two surfaces used to derive this independently, so a
  // change to the rule had to be made twice and could silently disagree. Empty until the
  // state lands — a consumer renders what it is told and invents nothing in the meantime.
  const checkpointExercises = useMemo(() => {
    const ids = lessonState?.facts?.checkpoint_ids
    if (!ids?.length) return []
    const byId = new Map((lesson?.exercises || []).map((e) => [e.id, e]))
    return ids.map((id) => byId.get(id)).filter((e): e is NonNullable<typeof e> => !!e)
  }, [lesson, lessonState])

  // D10 return-to-question: Lucy sends the learner back with ?checkpoint=<n> when they
  // asked from inside a checkpoint. Reopening waits for `checkpointExercises` — the
  // lesson loads async, so acting on the param at mount would find an empty list and
  // silently drop the learner at the top of the article, which is the very thing this
  // fixes. Runs once per arrival: `restoredCheckpoint` latches so closing the overlay
  // does not immediately reopen it.
  const restoredCheckpoint = useRef(false)
  useEffect(() => {
    if (restoredCheckpoint.current) return
    const raw = searchParams.get("checkpoint")
    if (raw === null || !/^\d+$/.test(raw)) return
    const idx = Number(raw)
    if (!checkpointExercises[idx]) return    // not loaded yet, or out of range
    restoredCheckpoint.current = true
    setOpenCheckpoint(idx)
    // Drop the param so a later refresh does not reopen a question already answered.
    router.replace(`/learn/lessons/${lessonId}`, { scroll: false })
  }, [checkpointExercises, searchParams, lessonId, router])

  // Lucy's lesson context (Lucy Everywhere S2) — silent-absent on failure (S2-5).
  const lucyCtx = useLessonContext(isAuthed ? lessonId : "", evidenceKey)
  const prevCompleted = prevChapter
    ? Boolean((siblingChapters.find((c) => c.id === prevChapter.id) as unknown as { completed?: boolean })?.completed)
    : false

  // Position within the path ("Lesson 3 of 6") — from the sibling list. The
  // lesson's OWN completion no longer reads the legacy `completed` boolean:
  // the Completion State Machine is the only truth (Amendment 2 — old logic
  // deleted, not fallback'd). "Completed" semantics = the quiz gate is earned.
  const lessonIndex = siblingChapters.findIndex((c) => c.id === lessonId)
  const lessonNumber = lessonIndex >= 0 ? lessonIndex + 1 : null
  const lessonCompleted = stateAtLeast(lessonState?.state, "quiz_done")
  // ONE boolean drives both the styling and the acceptance marker, so the two can
  // never disagree about which control is primary.
  const nextIsPrimary = isPrimary(lessonState?.next_action, "next_lesson")

  if (loading) return <div className="flex justify-center py-16"><Loader2 className="w-6 h-6 animate-spin text-primary" /></div>
  if (!lesson) return <p className="text-red-400 text-sm">{error || "Lesson not found"}</p>

  const exerciseCount = lesson.exercises.length
  // Presentation-layer only — nav/footer boilerplate ("genindex", "Report a bug", ...) that
  // sometimes rides along with a scraped doc page is hidden from the learner view here.
  // `lesson.citations` itself (and the admin Citations panel) are untouched.
  const { visible: visibleCitations, primaryName, moreCount } = summarizeCitations(lesson.citations)

  // lg:justify-center — the reading column and the rail are ONE layout block, centred
  // together in whatever width is left. Without it the column (lg:flex-1) ate every surplus
  // pixel while its text stayed capped at the measure, so the two columns drifted apart: a
  // 40px gap at 1440 became 208 at 1728, 400 at 1920, 1040 at 2560. With the rail on the
  // left that dead space landed at the page edge and read as a margin; on the right it reads
  // as a split page. Capping the column (below) is what leaves free space for this to centre.
  return (
    <div className={focusMode ? "" : "flex gap-6 lg:gap-8 lg:justify-center"}>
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

      {/* Chapter rail: docs-style table of contents (desktop, collapsible).
          RIGHT-HAND rail (dogfooding, 2026-08-07). Moved with flex `order` rather than by
          reordering the JSX, deliberately: DOM order stays nav-then-content, so tab order
          and screen-reader order are byte-for-byte what they were. Reordering the markup
          would have moved the rail visually AND changed keyboard behaviour.

          Polish pass (D1, same day):
          - The rail drops to the lesson title's baseline instead of the browser top.
            Starting level with the viewport made it read as a second page next to the
            article rather than part of it. `h-` shrinks by the same amount so the panel
            still ends where it did — the offset is spent, not added.
            ⚠️ This offset is PAIRED with the header's own top margin: D4 pulled the title
            up 36px and the rail did not follow, so it sat 37px low until this was retuned
            (8rem → 7rem, height 14rem → 13rem). Change one, re-measure the other — and measure
            the rail RELATIVE to the title, never by absolute y: the dismissible beta banner
            shifts every absolute coordinate on the page by ~20px.
          - border + tinted surface + radius (the page's own `#3a4a40`/`#18221d` tokens,
            same as every other panel here) so the list looks placed rather than floating.
          - 17rem wide: 15rem truncated chapter titles ("How AI Remembers Convers…"), and
            the extra 32px buys most of them back. */}
      {!focusMode && showChapters && (
        <aside className="hidden lg:block lg:order-2 lg:w-[17rem] lg:shrink-0 lg:mt-[7rem] lg:h-[calc(100vh-13rem)] lg:overflow-y-auto lg:rounded-xl lg:border lg:border-[#3a4a40]/20 lg:bg-[#18221d]/40 lg:p-3">
          <LessonChapters items={siblingChapters} loading={siblingLoading} currentId={lessonId} frameworkId={lesson?.framework_id} />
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
            <LessonChapters items={siblingChapters} loading={siblingLoading} currentId={lessonId} frameworkId={lesson?.framework_id} onNavigate={() => setMobileChapters(false)} />
          </div>
        </div>
      )}

      {/* Reading column: a comfortable, centred measure that scrolls independently on desktop.
          overflow-x-hidden is deliberate — `overflow-y-auto` alone promotes overflow-x to `auto`
          (CSS: the two axes can't be visible+scroll), so any child a hair too wide (a long code
          line, an unbreakable URL) would add a horizontal scrollbar to the whole pane. A reading
          column should only scroll vertically; genuinely-wide children (code blocks) keep their
          own internal horizontal scroll. min-w-0 lets the column shrink inside the flex row. */}
      {/* lg:max-w-4xl is the SAME token the reading measure below already caps at, not a new
          number: the column may no longer grow past the text it holds. Applied only when the
          rail is open — collapsed, the column still fills and centres its own measure exactly
          as before, so that state is untouched. */}
      <div
        ref={readRef}
        className={`${focusMode ? "w-full min-w-0" : "reading-scroll w-full min-w-0 lg:order-1 lg:flex-1 lg:h-[calc(100vh-7rem)] lg:overflow-y-auto overflow-x-hidden"}${!focusMode && showChapters ? " lg:max-w-4xl" : ""}`}
      >
        {/* Reading measure: fills the available width rather than capping to a
            fixed narrow measure — hugs the chapters rail when it's open (no
            dead gap), widens + centres when collapsed. */}
        {/* pb-24 (mobile): the floating Lucy launcher parks bottom-right — without this
            clearance it sits ON the Discussion composer / practice CTA at the page end. */}
        {/* Reading measure (owner, Lesson v2): article width, not app width. The old
            rail-collapsed max-w-[96rem] stretched paragraphs across ~1500px — reading
            felt like a blog stretched thin. Medium-article measure everywhere now. */}
        <div className={`w-full min-w-0 space-y-6 transition-[max-width] duration-300 pb-24 lg:pb-8 ${focusMode ? "mx-auto max-w-3xl px-4 py-8" : showChapters ? "max-w-4xl px-4 lg:px-2" : "mx-auto max-w-3xl px-4 lg:px-8"}`}>
          {/* Reading progress + actions. Desktop scrolls the reading column internally,
              so the bar can stick to that pane. Mobile scrolls the PAGE under the app
              header; making this a second sticky layer created a dead band at the top
              and let the icon row paint over the lesson title while scrolling. On
              phones it stays in normal flow; the title gets real spacing below it. */}
          {/* Preview mode: unmistakable, and one click out. An author must never be
              unsure whether they are looking at the draft or at what learners see. */}
          {previewing && (
            <div className="sticky top-0 z-30 -mt-1 flex flex-wrap items-center gap-2 rounded-b-lg border border-amber-400/40 bg-amber-500/15 px-3 py-2">
              <Eye className="w-4 h-4 text-amber-300 shrink-0" />
              <span className="text-sm font-semibold text-amber-100">{previewLabel}</span>
              <span className="text-xs text-amber-100/80">
                Learners still see the published version.
              </span>
              <button
                onClick={() => router.push(`/learn/lessons/${lessonId}`)}
                className="ml-auto h-8 px-3 rounded-md border border-amber-400/40 text-xs font-semibold text-amber-100 hover:bg-amber-500/20 transition-colors"
              >
                Exit preview
              </button>
            </div>
          )}
          <div className={`${focusMode ? "sticky top-0" : "lg:sticky lg:top-0"} z-20 mt-0 mb-4 pt-1 bg-[#0f1714]/85 backdrop-blur-md`}>
            <ReadingProgressBar containerRef={readRef} articleRef={articleRef} />
            {/* The two groups both used to be shrink-0 inside an overflow-x-auto
                row: at 412px they intrinsically needed ~391px against ~348px of
                space, so the right-hand icons (share, fullscreen) were simply
                scrolled off the edge of a strip with no visible scrollbar —
                unreachable, which reads as "the icons don't work". Now the row
                wraps instead of scrolling, the labels that cost the most width
                drop away on phones, and the tap targets meet 44px. */}
            <div className="flex items-center justify-between gap-2 py-3 flex-wrap">
              <div className="flex items-center gap-1.5 shrink-0">
                <button
                  onClick={() => router.back()}
                  aria-label="Back"
                  className="inline-flex items-center justify-center gap-1 min-h-11 px-2 -ml-2 text-sm text-on-surface-variant hover:text-on-surface transition-colors shrink-0"
                >
                  <ArrowLeft className="w-4 h-4" /> <span className="hidden sm:inline">Back</span>
                </button>
                {/* Chapters: drawer on mobile, rail toggle on desktop */}
                <button
                  onClick={() => setMobileChapters(true)}
                  title="Chapters"
                  aria-label="Chapters"
                  className="lg:hidden inline-flex items-center justify-center gap-1.5 text-xs min-w-11 min-h-11 px-2.5 rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-[#233029] transition-colors"
                >
                  <BookText className="w-4 h-4" /> <span className="hidden sm:inline">Chapters</span>
                </button>
                <button
                  onClick={() => setShowChapters((v) => !v)}
                  title={showChapters ? "Hide chapters" : "Show chapters"}
                  aria-label={showChapters ? "Hide chapters" : "Show chapters"}
                  className="hidden lg:inline-flex items-center gap-1.5 text-xs px-2.5 py-1.5 rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-[#233029] transition-colors"
                >
                  {showChapters ? <PanelLeftClose className="w-4 h-4" /> : <PanelLeftOpen className="w-4 h-4" />}
                  <span className="hidden sm:inline">Chapters</span>
                </button>
              </div>
              <div className="flex items-center gap-1.5 shrink-0">
                {!focusMode && isAuthed && <LessonEngagementBar lessonId={lessonId} />}
                {!focusMode && isAuthed && (
                  <a
                    href={`/chat?lesson_id=${lessonId}&from=lesson`}
                    title="Ask Lucy about this lesson"
                    className="inline-flex items-center justify-center gap-1.5 text-xs font-bold min-h-11 md:min-h-0 px-2.5 py-1.5 rounded-lg text-primary hover:bg-primary/10 transition-colors"
                  >
                    <LucyFace size="sm" /> <span className="hidden sm:inline">Ask Lucy</span>
                  </a>
                )}
                {!focusMode && isAuthed && <LessonNotes lessonId={lessonId} />}
                <button
                  onClick={() => setSharing(true)}
                  title="Share as an Instagram carousel"
                  aria-label="Share as an Instagram carousel"
                  className="inline-flex items-center justify-center w-11 h-11 md:w-8 md:h-8 rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-[#233029] transition-colors"
                >
                  <Share2 className="w-4 h-4" />
                </button>
                <button
                  onClick={focusMode ? exitFocus : enterFocus}
                  title={focusMode ? "Exit fullscreen" : "Fullscreen reading"}
                  aria-label={focusMode ? "Exit fullscreen" : "Fullscreen reading"}
                  className="inline-flex items-center justify-center w-11 h-11 md:w-8 md:h-8 rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-[#233029] transition-colors"
                >
                  {focusMode ? <Minimize2 className="w-4 h-4" /> : <Maximize2 className="w-4 h-4" />}
                </button>
              </div>
            </div>
          </div>

          {/* D4 (owner ruling, 2026-08-07): the badges describe the LESSON, not the page
              chrome, so they belong to the title block — and measurement showed the empty
              band was ABOVE the group, not inside it: the toolbar ended at y=144 and the
              title began at y=207, with the badges floating in between at a 24px-above /
              8px-below asymmetry. `-mt-3` closes that band so chrome → badges → title →
              summary reads as one descent instead of four separate strips. Nothing inside
              the group moves; the space-y-8 below it is untouched.

              `!` is required, not sloppiness: the parent is `space-y-6`, which Tailwind emits
              as `.space-y-6 > :not([hidden]) ~ :not([hidden]) { margin-top: 1.5rem }` —
              specificity 0,3,0 against a bare utility's 0,1,0. A plain `-mt-3` here compiles
              fine, ships, and changes nothing (measured: identical 63px both ways).

              Tuned by measurement, not taste: `space-y-6` (24px) put 32px above the badges;
              `-mt-3` overshot to -4px (they overlapped the Back button); `mt-2` lands ~16px —
              attached to the title block, clearly separated from the chrome. */}
          <div
            ref={articleRef}
            className={`space-y-8 !mt-0 lg:!mt-2 transition-opacity duration-200 motion-reduce:transition-none ${swapping ? "opacity-40" : "opacity-100"}`}
          >
            {/* Lesson header — position, level, and read time up top; the long topic string
                moves into a "What you'll learn" card below the title instead of overflowing
                the meta row (it used to render inline there and wrapped into a wall of text). */}
            <div>
              <div className="flex items-center gap-2 flex-wrap">
                {lessonNumber !== null && siblingChapters.length > 0 && (
                  <span className="text-[10px] font-bold uppercase tracking-wider px-2 py-1 rounded bg-[#233029] text-on-surface-variant">
                    Lesson {lessonNumber} of {siblingChapters.length}
                  </span>
                )}
                <span className={`text-[10px] uppercase tracking-wider px-2 py-1 rounded ${LEVEL_STYLES[lesson.level] || ""}`}>{lesson.level}</span>
                <span className="inline-flex items-center gap-1 text-xs text-on-surface-variant">
                  <Clock className="w-3.5 h-3.5" /> ~{readMinutes} min read
                </span>
              </div>
              <h1 className="text-[2rem] sm:text-3xl leading-[1.08] pb-1 font-extrabold mt-2 tracking-tight break-words bg-gradient-to-r from-[#10e0a0] via-[#5eead4] to-[#10c98c] bg-clip-text text-transparent animate-gradient-x bg-[length:200%_auto]">{lesson.title}</h1>
              {lesson.summary && <p className="text-on-surface-variant mt-2 leading-7">{lesson.summary}</p>}
              {lesson.topic && <LessonObjectives topic={lesson.topic} />}
            </div>

            {/* Lucy's intro (S2-6): past → current → next milestone, from evidence. */}
            {!focusMode && (
              <LucyLessonIntro
                ctx={lucyCtx}
                prevTitle={prevChapter?.title ?? null}
                prevCompleted={prevCompleted}
                nextTitle={nextChapter?.title ?? null}
              />
            )}

            {/* Sections — clean article flow (no heavy card chrome, comfortable rhythm) */}
            <div className="space-y-8">
              {lesson.sections.map((s, i) => (
                <section key={s.id} style={{ animationDelay: `${i * 80}ms` }} className={`animate-rise ${i > 0 ? "pt-8 border-t border-[#3a4a40]/15" : ""}`}>
                  <div className="flex items-center justify-between gap-2 mb-4">
                    <h2 className="text-xl font-bold text-primary flex items-center gap-2.5">
                      <span className="h-5 w-1 rounded-full bg-gradient-to-b from-[#10e0a0] to-[#10c98c]" />
                      {SECTION_LABELS[s.section_type] || s.section_type}
                    </h2>
                    {!focusMode && isAuthed && (
                      <button
                        onClick={() => setSuggestSectionId(s.id)}
                        title="Suggest an edit to this section"
                        className="shrink-0 inline-flex items-center gap-1 text-[11px] text-on-surface-variant hover:text-primary transition-colors"
                      >
                        <Lightbulb className="w-3.5 h-3.5" /> Suggest an edit
                      </button>
                    )}
                  </div>
                  {s.section_type === "key_principles" ? (
                    <PrincipleCards
                      content={s.content || ""}
                      glossary={lesson.glossary}
                      glossaryHighlight={glossaryHighlights[s.id]}
                    />
                  ) : (
                    // collapsibleCode: safe here because a section's full content is
                    // present at mount (fetched once, not streamed) — see CodeBlock's
                    // own note on why this must stay off for anything that re-renders
                    // mid-stream, like Lucy chat.
                    <Markdown glossary={lesson.glossary} glossaryHighlight={glossaryHighlights[s.id]} collapsibleCode>
                      {s.content || ""}
                    </Markdown>
                  )}
                  {/* Mentor Loop — Check beat: a real retrieval question right after the
                      concept (B7: retrieval builds memory; re-exposure does not). One
                      per core section, at the BOUNDARY (T-2), recording real evidence.
                      Lucy's presence here is the question itself, never filler. */}
                  {/* Step 2C — the checkpoint is now an INLINE TRIGGER (never a
                      sticky reminder, owner ruling), and the question itself opens
                      in a focus layer over this lesson. The trigger is quiet on
                      purpose: entering is the learner's choice, and skipping costs
                      them nothing. */}
                  {isAuthed && i <= 1 && checkpointExercises[i] && (
                    <div className="mt-8 flex flex-wrap items-center gap-x-3 gap-y-2 rounded-xl border border-primary/20 bg-primary/5 px-4 py-3">
                      <p className="flex items-center gap-1.5 text-sm text-on-surface min-w-0">
                        <LucyFace size="xs" /> {MENTOR_LOOP.checkpointLead}
                      </p>
                      <button
                        onClick={() => setOpenCheckpoint(i)}
                        className="ml-auto shrink-0 px-3.5 py-2 rounded-lg bg-primary-container text-on-primary-container font-bold text-xs hover:bg-primary transition-colors"
                        // `take_checkpoint` (R9) is the Authority's act once reading is done and
                        // no checkpoint has been tried: the FIRST trigger is then this page's one
                        // primary control. Without the marker the page had none at that rung.
                        {...mark(i === 0 && isPrimary(lessonState?.next_action, "take_checkpoint"), "take_checkpoint")}
                      >
                        {checkResults[checkpointExercises[i].id] !== undefined ||
                        priors[checkpointExercises[i].id]
                          ? CHECKPOINT.closeAnswered
                          : CHECKPOINT.trigger}
                      </button>
                    </div>
                  )}
                </section>
              ))}
            </div>

            {/* Lucy's outro (S2-7): on completion, up to three explained choices —
                challenge / next lesson / weak-skill review. Never forces one. */}
            {/* The explicit finish-reading act (state machine D4). Deliberately NOT
                focus-gated (audit M3): a reader who finishes in focus mode must be
                able to say so. Reading is told, never tracked (C5). */}
            {/* Only while they are actually READING — once the quiz gate is
                earned the reading act is no longer the meaningful next step, so
                the lesson stops asking for it (walkthrough D, 2026-07-31). */}
            {isAuthed && isPrimary(lessonState?.next_action, "finish_reading") && (
              <div className="flex flex-wrap items-center gap-3 border-t border-[#3a4a40]/20 pt-5">
                <button
                  onClick={() => progressService.finishReading(lessonId).then(setLessonState).catch(() => {})}
                  className="inline-flex items-center gap-2 px-4 py-2.5 rounded-lg bg-primary-container text-on-primary-container font-bold text-sm hover:bg-primary transition-colors"
                  {...mark(true, "finish_reading")}
                >
                  <CheckCircle2 className="w-4 h-4" /> {LESSON_FINISH.cta}
                </button>
                {/* Two lines, two different jobs: `note` keeps the C5 promise (we never track
                    reading), `handoff` kills the "this button finished the lesson" reading. */}
                <div className="min-w-0">
                  <p className="text-xs text-on-surface-variant/70">{LESSON_FINISH.note}</p>
                  <p className="text-xs text-primary/90 font-semibold mt-0.5">{LESSON_FINISH.handoff}</p>
                </div>
              </div>
            )}
            {/* Reading is done at both rungs that follow it: the checkpoint (R9) and the quiz. */}
            {isAuthed && (isPrimary(lessonState?.next_action, "take_quiz") || isPrimary(lessonState?.next_action, "take_checkpoint")) && (
              <p className="flex items-center gap-2 text-sm border-t border-[#3a4a40]/20 pt-4">
                <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
                <span className="text-on-surface font-semibold">{LESSON_FINISH.done}</span>
                <span className="text-on-surface-variant">— {LESSON_FINISH.next}</span>
              </p>
            )}

            {/* Mentor Loop — Reflection beat: derived ONLY from what actually happened
                this session. Zero checks taken ⇒ silence (nothing true to say). */}
            {isAuthed && !focusMode && Object.keys(checkResults).length > 0 && (
              <p className="flex items-start gap-2 text-sm text-primary/90">
                <LucyFace size="xs" className="mt-0.5" />
                <span>
                  {MENTOR_LOOP.reflection(
                    Object.keys(checkResults).length,
                    Object.values(checkResults).filter(Boolean).length,
                  )}
                </span>
              </p>
            )}
            {!focusMode && lessonCompleted && (
              <LucyLessonOutro ctx={lucyCtx} lessonId={lessonId} nextLesson={nextChapter} action={lessonState?.next_action} />
            )}

            {/* Practice — opens the focused full-screen workspace (quiz + Monaco + AI grader) */}
            {!focusMode && (
              <PracticeCallout
                lessonId={lessonId}
                exerciseCount={exerciseCount}
                loggedIn={isAuthed}
                completed={lessonCompleted}
                action={lessonState?.next_action}
              />
            )}

            {/* Previous/Next chapter nav — same order as the chapters rail (basics→advanced,
                order_index). Deliberately BELOW the practice callout: moving on to the next
                chapter is the step after practising this one, so the callout shouldn't sit
                past the control that takes you away from the lesson. */}
            {/* Next is primary ONLY when the Journey Authority says the next act is
                `next_lesson`. It used to be "the primary action of the whole page bottom"
                unconditionally, which is the single line the walkthrough's biggest finding
                traces to: a learner who had just finished reading was pulled past the quiz
                by the loudest thing on the page. It never disappears — guided default,
                escape available (owner ruling) — it just stops shouting. */}
            {!focusMode && (prevChapter || nextChapter) && (
              <div className="flex flex-col sm:flex-row items-stretch gap-3 border-t border-[#3a4a40]/20 pt-6">
                {prevChapter ? (
                  <button
                    onClick={() => router.push(`/learn/lessons/${prevChapter.id}`)}
                    className="sm:flex-1 min-w-0 text-left px-4 py-3.5 rounded-xl border border-[#3a4a40]/30 hover:bg-[#233029] transition-colors"
                  >
                    <p className="text-[10px] uppercase tracking-wider text-on-surface-variant/70">← Previous</p>
                    <p className="text-sm font-semibold text-on-surface-variant truncate mt-1">{prevChapter.title}</p>
                  </button>
                ) : (
                  <div className="hidden sm:block sm:flex-1" />
                )}
                {nextChapter && (
                  <button
                    onClick={() => router.push(`/learn/lessons/${nextChapter.id}`)}
                    {...mark(nextIsPrimary, "next_lesson")}
                    className={`group sm:flex-1 min-w-0 text-left sm:text-right px-4 py-3.5 rounded-xl border transition-colors ${
                      nextIsPrimary
                        ? "border-primary/40 bg-primary/[0.07] hover:bg-primary/15"
                        : "border-[#3a4a40]/30 hover:bg-[#233029]"
                    }`}
                  >
                    <p className={`text-[11px] font-bold uppercase tracking-wider inline-flex items-center gap-1 sm:flex-row-reverse ${
                      nextIsPrimary ? "text-primary" : "text-on-surface-variant/70"
                    }`}>
                      Next Lesson <span className="transition-transform group-hover:translate-x-0.5">→</span>
                    </p>
                    <p className="text-[15px] font-bold text-on-surface mt-1 leading-snug">{nextChapter.title}</p>
                  </button>
                )}
              </div>
            )}

            {/* Sources — RAG citations, shown as a closing reference section. Collapsed to
                "[Primary] [+N more]" by default (noise already filtered out by
                summarizeCitations); expands to the full list, unchanged, on click. */}
            {!focusMode && visibleCitations.length > 0 && (
              <section className="bg-[#18221d] border border-[#3a4a40]/20 rounded-2xl p-6">
                <h2 className="text-lg font-bold text-primary mb-1 flex items-center gap-2">
                  <span className="h-4 w-1 rounded-full bg-gradient-to-b from-[#10e0a0] to-[#10c98c]" />
                  Sources
                </h2>
                <p className="text-xs text-on-surface-variant mb-3">Grounded on the following material retrieved via vector search.</p>
                {!sourcesExpanded ? (
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-xs font-semibold px-2.5 py-1 rounded-full bg-primary/10 text-primary">
                      {primaryName}
                    </span>
                    {moreCount > 0 && (
                      <button
                        onClick={() => setSourcesExpanded(true)}
                        className="text-xs font-semibold px-2.5 py-1 rounded-full border border-[#3a4a40]/40 text-on-surface-variant hover:text-on-surface hover:border-primary/40 transition-colors"
                      >
                        +{moreCount} more
                      </button>
                    )}
                  </div>
                ) : (
                  <>
                    <ol className="space-y-2">
                      {visibleCitations.map((c, i) => (
                        <CitationItem key={c.id} c={c} index={i + 1} />
                      ))}
                    </ol>
                    <button
                      onClick={() => setSourcesExpanded(false)}
                      className="mt-2 text-xs text-on-surface-variant hover:text-primary transition-colors"
                    >
                      Show less
                    </button>
                  </>
                )}
              </section>
            )}

            {/* Discussion — reading is open to anyone viewing the published lesson;
                posting/replying/reporting require login. */}
            {!focusMode && <LessonDiscussion lessonId={lessonId} canPost={isAuthed} />}
          </div>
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

      {/* Step 2C — the checkpoint's focus layer. Mounted ONCE at page level (not
          inside the section map) so opening it neither remounts the article nor
          disturbs scroll: the lesson keeps rendering behind the blur, and closing
          returns to the exact same paragraph. */}
      {openCheckpoint !== null && checkpointExercises[openCheckpoint] && (
        <CheckpointOverlay
          open
          onClose={() => setOpenCheckpoint(null)}
          index={openCheckpoint + 1}
          total={checkpointExercises.length}
          answered={
            checkResults[checkpointExercises[openCheckpoint].id] !== undefined ||
            !!priors[checkpointExercises[openCheckpoint].id]
          }
        >
          {/* Same ExerciseItem, same evidence write — 2C changes HOW the question
              is asked, never what it is or what it records. */}
          <ExerciseItem
            key={`${checkpointExercises[openCheckpoint].id}-${priorsReady}`}
            ex={checkpointExercises[openCheckpoint]}
            index={openCheckpoint + 1}
            lessonId={lessonId}
            onAnswered={onCheckpointAnswered}
            onRecorded={onCheckpointRecorded}
            prior={priors[checkpointExercises[openCheckpoint].id] ?? null}
            /* Back to THIS checkpoint, not just the lesson: the learner asked Lucy
               from inside the overlay, so returning to the article top would make
               them find their place again. */
            askLucyReturn={`&from=lesson&checkpoint=${openCheckpoint}`}
          />
        </CheckpointOverlay>
      )}
    </div>
  )
}

/** "What you'll learn" — the lesson's topic string as scannable objectives. Generated
 * topics separate objectives with ";" — bullet those; anything else renders as one line. */
function LessonObjectives({ topic }: { topic: string }) {
  const parts = topic.split(";").map((s) => s.trim()).filter(Boolean)
  return (
    <div className="mt-4 rounded-xl border border-[#3a4a40]/25 bg-[#18221d] px-4 py-3.5">
      <p className="text-[11px] font-bold uppercase tracking-wider text-primary mb-1.5">What you&apos;ll learn</p>
      {parts.length > 1 ? (
        <ul className="space-y-1">
          {parts.map((p, i) => (
            <li key={i} className="flex items-start gap-2 text-sm text-on-surface-variant leading-6">
              <BadgeCheck className="w-3.5 h-3.5 text-primary/70 mt-1 shrink-0" />
              <span>{p.charAt(0).toUpperCase() + p.slice(1)}</span>
            </li>
          ))}
        </ul>
      ) : (
        <p className="text-sm text-on-surface-variant leading-6">{topic}</p>
      )}
    </div>
  )
}

const PRINCIPLE_ICONS = [BadgeCheck, Lightbulb, Sparkles, Clock, BookText, ArrowUpRight]

/** "- **Title**: description" / "- **Title** — description" / "1. **Title** - description"
 * for each top-level list item. Non-list lines (an intro sentence, a `###`
 * sub-heading grouping principles) are collected separately as `intro` and
 * rendered above the card grid via the normal Markdown path. */
function parsePrinciples(markdown: string): { intro: string; items: { title: string; description: string }[] } {
  const lines = markdown.split("\n")
  const introLines: string[] = []
  const items: { title: string; description: string }[] = []
  let seenList = false
  const itemPattern = /^(?:[-*]|\d+\.)\s+\*\*(.+?)\*\*\s*[:—-]?\s*(.*)$/
  for (const raw of lines) {
    const line = raw.trim()
    const match = line.match(itemPattern)
    if (match) {
      seenList = true
      items.push({ title: match[1].trim(), description: match[2].trim() })
    } else if (!seenList) {
      introLines.push(raw)
    }
    // Lines after the list starts that aren't parseable list items (rare —
    // e.g. a stray sub-heading between groups) are simply dropped rather than
    // risking a card with garbled content.
  }
  return { intro: introLines.join("\n").trim(), items }
}

// Below this, a description reliably fits its 2-line clamp at the reading column's
// width — above it, the clamp button matters. Character count on the RAW markdown
// string (not rendered text) is a heuristic, same class of approximation `CitationItem`
// below already uses for citation snippets — good enough to decide "show the toggle",
// never load-bearing for correctness.
const PRINCIPLE_LONG_THRESHOLD = 100

function PrincipleCards({
  content, glossary, glossaryHighlight,
}: {
  content: string
  glossary?: LearnerLesson["glossary"]
  glossaryHighlight?: Set<string>
}) {
  const { intro, items } = useMemo(() => parsePrinciples(content), [content])
  // Presentation-only: which rows are expanded past their 2-line clamp. Nothing here
  // drops or rewrites a word of `items` — `line-clamp-2` is CSS-only overflow hiding,
  // so the full markdown is already in the DOM (and in the SSR'd HTML) either way.
  const [expanded, setExpanded] = useState<Set<number>>(new Set())

  // Fewer than 2 recognizable items -> the content isn't a clean bullet list of
  // bold terms (prose, or an unusual format) — fall back to plain Markdown
  // rather than risk a sparse or garbled card grid.
  if (items.length < 2) {
    return <Markdown glossary={glossary} glossaryHighlight={glossaryHighlight} collapsibleCode>{content}</Markdown>
  }

  const toggle = (i: number) =>
    setExpanded((prev) => {
      const next = new Set(prev)
      if (next.has(i)) next.delete(i)
      else next.add(i)
      return next
    })

  return (
    <div className="space-y-4">
      {intro && <Markdown glossary={glossary} glossaryHighlight={glossaryHighlight} collapsibleCode>{intro}</Markdown>}
      {/* Compact scannable rows, not a 2-column card grid: a small icon + short title
          inline, description clamped to 2 lines by default (expand on demand) — the
          same reading weight as a checklist, not a wall of cards. */}
      <div className="space-y-1.5">
        {items.map((item, i) => {
          const Icon = PRINCIPLE_ICONS[i % PRINCIPLE_ICONS.length]
          const isLong = item.description.length > PRINCIPLE_LONG_THRESHOLD
          const isOpen = expanded.has(i)
          return (
            <div key={i} className="flex items-start gap-2.5 rounded-lg border border-[#3a4a40]/20 bg-[#18221d]/60 px-3 py-2.5">
              <div className="w-6 h-6 rounded-md bg-primary/10 grid place-items-center shrink-0 mt-0.5">
                <Icon className="w-3.5 h-3.5 text-primary" />
              </div>
              <div className="min-w-0 flex-1">
                <span className="text-sm font-bold text-on-surface">{item.title}</span>
                {item.description && (
                  <div
                    className={`text-sm text-on-surface-variant mt-0.5 leading-6 [&>div]:text-sm [&>div]:leading-6 [&>div]:space-y-0 [&_p]:mb-0 [&_p]:mt-0 ${
                      isLong && !isOpen ? "line-clamp-2" : ""
                    }`}
                  >
                    <Markdown glossary={glossary} glossaryHighlight={glossaryHighlight} collapsibleCode>{item.description}</Markdown>
                  </div>
                )}
                {isLong && (
                  <button
                    onClick={() => toggle(i)}
                    className="mt-1 inline-flex items-center gap-1 text-xs text-primary hover:underline"
                  >
                    <ChevronDown className={`w-3 h-3 transition-transform ${isOpen ? "rotate-180" : ""}`} />
                    {isOpen ? "Show less" : "Show more"}
                  </button>
                )}
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}

/**
 * D4 in one component: the callout is LOUD when the journey's next act happens in the
 * practice workspace, and quiet otherwise — but it never disappears, because the ruling
 * is guided-default *with an escape*.
 *
 * Before this, it was one block among several sitting above a Next-Lesson card that
 * called itself "the primary action of the whole page bottom" unconditionally. That is
 * why the walkthrough found the quiz skippable and Practice undiscoverable — one defect
 * wearing two symptoms.
 */
function PracticeCallout({
  lessonId, exerciseCount, loggedIn, completed, action,
}: {
  lessonId: string; exerciseCount: number; loggedIn: boolean; completed?: boolean
  action?: NextAction | null
}) {
  const isNext = isPrimary(action, "take_quiz")
    || isPrimary(action, "review_answers")
    || isPrimary(action, "continue_practice")
  return (
    <section className={isNext
      ? "bg-gradient-to-br from-[#18221d] to-[#13201a] border border-primary/40 rounded-2xl p-6 ring-1 ring-primary/20"
      : "bg-[#18221d] border border-[#3a4a40]/25 rounded-2xl p-6"}>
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
              // The label is the ACT's word (D5) — never invented here. When the act is
              // elsewhere the control stays clickable and simply stops shouting.
              <a
                href={`/practice/${lessonId}`}
                {...mark(isNext, action?.act)}
                className={isNext
                  ? "inline-flex items-center gap-2 px-4 py-2.5 rounded-xl text-sm font-bold bg-primary-container text-on-primary-container hover:bg-primary transition-all active:scale-[0.99]"
                  : "inline-flex items-center gap-2 px-4 py-2.5 rounded-xl text-sm font-semibold border border-primary/30 text-primary hover:bg-primary/10 transition-colors"}
              >
                {isNext && action ? JOURNEY_ACTS[action.act]?.cta
                  : completed ? "Practice again" : "Start practice"}
                <ArrowUpRight className="w-4 h-4" />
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
