/*
 * Praxis924 — learner: one lesson, as five screens (?step=): Start, Warm-up, Learn, Quiz, Interview.
 * The interactive half of ./page.tsx, which supplies the anonymous English first paint.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect, useMemo, useRef, useState } from "react"
import Link from "next/link"
import { useParams, useRouter, useSearchParams } from "next/navigation"
import {
  ArrowLeft, BadgeCheck, BookText, CheckCircle2, Clock, Dumbbell, Eye, Loader2, Maximize2, Minimize2,
  PanelLeftClose, PanelLeftOpen, Share2, X,
} from "lucide-react"
import { contentService, LearnerLesson, LessonContext } from "@/domains/curriculum/api/content-service"
import { adminService } from "@/domains/curriculum/api/admin-service"
import { ContentSummary } from "@/domains/curriculum/types"
import { extractError } from "@/shared/api/errors"
import { LessonChapters } from "@/domains/learning/components/lesson-chapters"
import { InstagramShare } from "@/domains/learning/components/instagram-share"
import { LessonEngagementBar } from "@/domains/community/components/lesson-engagement-bar"
import { LessonNotes } from "@/domains/community/components/lesson-notes"
import { LessonDiscussion } from "@/domains/community/components/lesson-discussion"
import { SuggestEditModal } from "@/domains/community/components/suggest-edit-modal"
import { LucyLessonIntro, LucyLessonOutro, useLessonContext } from "@/domains/mentor/components/lucy-lesson-frame"
import { LucyFace } from "@/domains/mentor/components/lucy-face"
import { LessonLearn, LessonSources } from "@/domains/learning/components/lesson/lesson-learn"
import { LessonQuickCheck, showCheck } from "@/domains/learning/components/lesson/lesson-quick-check"
import { LessonStatus } from "@/domains/learning/components/lesson/lesson-status"
import { LessonQuiz } from "@/domains/learning/components/lesson/lesson-quiz"
import { LessonResult } from "@/domains/learning/components/lesson/lesson-result"
import { ActLink, LessonNeighbors, LOUD, QUIET, StepFooter } from "@/domains/learning/components/lesson/lesson-step-footer"
import { LessonStepNav } from "@/domains/learning/components/lesson/lesson-step-nav"
import { LessonWarmup } from "@/domains/learning/components/lesson/lesson-warmup"
import { useLessonAddress } from "@/domains/learning/hooks/use-lesson-address"
import { useLessonVisits } from "@/domains/learning/hooks/use-lesson-visits"
import { useLessonProgress } from "@/domains/learning/hooks/use-lesson-progress"
import {
  challengesHref, LEARN_PART_LABELS, learnParts, parseLessonScreen, readMinutes, stepForAct,
  type LearnPart,
} from "@/domains/learning/lib/lesson-steps"
import { FINISH, JOURNEY_ACTS, LESSON_FINISH, MENTOR_LOOP } from "@/domains/mentor/lib/lucy-voice"
import { isPrimary, mark } from "@/domains/learning/api/journey-service"
import { progressService, stateAtLeast } from "@/domains/learning/api/progress-service"
import { useUIStore } from "@/shared/store/use-ui-store"
import { useAuthStore } from "@/shared/session/use-auth-store"
import { useLanguage } from "@/shared/lib/i18n"

const LEVEL_STYLES: Record<string, string> = {
  basic: "text-emerald-300 bg-emerald-500/10",
  intermediate: "text-amber-300 bg-amber-500/10",
  advanced: "text-rose-300 bg-rose-500/10",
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

export default function LessonView({
  initialLesson, initialContext,
}: {
  initialLesson: LearnerLesson | null
  initialContext: LessonContext | null
}) {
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
  const [lesson, setLesson] = useState<LearnerLesson | null>(initialLesson)
  const [loading, setLoading] = useState(!initialLesson)
  const [error, setError] = useState<string | null>(null)

  // The server's state and this learner's answers, read once for all five screens.
  const progress = useLessonProgress(lessonId, isAuthed)
  const { state: lessonState, priors, recalls, setState: setLessonState } = progress

  const { address, go } = useLessonAddress()
  const view = parseLessonScreen(address.get("step"))

  // Sibling lessons in the same framework, sorted basics→advanced — drives both Previous/Next
  // nav and the <LessonChapters> rail/drawer (passed down as a prop so it fetches only once
  // here instead of duplicating the same listLessons request itself).
  const [siblingChapters, setSiblingChapters] = useState<ContentSummary[]>(
    (initialContext?.lessons ?? []) as unknown as ContentSummary[],
  )
  const [siblingLoading, setSiblingLoading] = useState(!initialContext)
  const [neighbors, setNeighbors] = useState<{ prev: { id: string; title: string } | null; next: { id: string; title: string } | null }>({
    prev: initialContext?.prev ?? null, next: initialContext?.next ?? null,
  })

  // Chapter nav (docs-style table of contents). Closed until asked for, so a learner starts with
  // this lesson and not the other six. Rail on desktop; drawer on mobile.
  const [showChapters, setShowChapters] = useState(false)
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

  // Reading progress for the slim top bar. The %-complete STATE lives in its
  // own isolated <ReadingProgressBar> component (see below), not here — if it
  // lived in this page's state, every scroll-driven update would re-render
  // this WHOLE page (all sections, every CodeBlock/MermaidDiagram instance),
  // which is exactly what made scrolling feel janky/laggy.
  const readRef = useRef<HTMLDivElement>(null)
  const articleRef = useRef<HTMLDivElement>(null)

  // Instagram carousel share modal.
  const [sharing, setSharing] = useState(false)

  // "Suggest an edit" — null = closed, undefined = whole-lesson report, id = section report.
  const [suggestSectionId, setSuggestSectionId] = useState<string | null | undefined>(null)
  const [suggestNote, setSuggestNote] = useState("")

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
    // The server already painted this lesson in English: refresh it in place, and dim it
    // only when the learner's own language is about to replace the words.
    const painted = !!initialLesson && !previewRevisionId
    if (languageOnlyChange || (painted && language !== "en")) setSwapping(true)
    else if (!painted) setLoading(true)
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
                bySlot.has(sec.section_type) ? { ...sec, content: bySlot.get(sec.section_type)!, explain_blocks: [] } : sec,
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
      .catch((e) => {
        if (!active) return
        // Keep the painted lesson if only the refresh failed. Crawlers always land here:
        // robots.txt blocks /api/, so blanking the page would hide the lesson from search.
        if (painted && e?.response?.status !== 404) return
        setLesson(null)
        setError(extractError(e, "Lesson not found"))
      })
      .finally(() => { if (active) { setLoading(false); setSwapping(false) } })
    return () => { active = false }
  }, [lessonId, previewRevisionId, language, initialLesson])

  // Fetch siblings once the lesson (and its framework_id) is known — feeds both the
  // Previous/Next nav below and the <LessonChapters> rail/drawer.
  useEffect(() => {
    if (!lesson) return
    let active = true
    if (!initialContext) setSiblingLoading(true)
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
  }, [lesson?.framework_id, lessonId, initialContext])

  const lessonMinutes = useMemo(
    () => (lesson ? readMinutes([lesson.summary, ...lesson.sections.map((s) => s.content)]) : 0), [lesson],
  )

  const prevChapter = neighbors.prev
  const nextChapter = neighbors.next

  // Mentor Loop state: which checkpoints were answered this session, and how.
  // evidenceKey re-pulls the lesson context after each answer, so the outro's
  // evidence strip MOVES in response to what the learner just did.
  const [checkResults, setCheckResults] = useState<Record<string, boolean>>({})
  const [evidenceKey, setEvidenceKey] = useState(0)
  const onCheckpointAnswered = (exerciseId: string, correct: boolean) => {
    setCheckResults((prev) => ({ ...prev, [exerciseId]: correct }))
  }
  // Server-derived truth only once the attempt is PERSISTED — re-deriving on the
  // immediate callback reads the state as it was before this answer.
  const onCheckpointRecorded = () => {
    setEvidenceKey((k) => k + 1)
    progress.refresh().catch(() => {})
  }
  // The Quick recall: real questions, but formative. Its answers never reach the quiz.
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

  const parts = useMemo(() => learnParts(lesson?.sections ?? []), [lesson])
  const partIndex = Math.max(0, parts.findIndex((p) => p.key === address.get("part")))
  const openPart = parts[partIndex]?.key
  const { marks, add: addMarks } = useLessonVisits(lessonId, view)

  // A new screen starts at its top. The first paint is left alone, so a refresh stays put.
  const shown = `${view}/${partIndex}`
  const lastShown = useRef(shown)
  useEffect(() => {
    if (lastShown.current === shown) return
    lastShown.current = shown
    readRef.current?.scrollTo(0, 0)
    window.scrollTo(0, 0)
  }, [shown])

  // D10 return-to-question: Lucy sends the learner back with ?checkpoint=<n> when they asked
  // from inside the Quick recall. It waits until the question is there to scroll to.
  useEffect(() => {
    const raw = address.get("checkpoint")
    if (raw === null || !/^\d+$/.test(raw) || !progress.ready || !checkpointExercises[Number(raw)]) return
    go("learn", parts.at(-1)?.key, true)
    // After the last part is on screen and the effect above has moved it to its top.
    setTimeout(() => showCheck(Number(raw)), 150)
  }, [checkpointExercises, progress.ready, address, parts, go])

  // The same for ?block=<id>: Lucy sends the learner back to the block they asked about.
  useEffect(() => {
    const block = address.get("block")
    if (!block || !parts.length) return
    go("learn", parts.find((p) => p.sections.some((s) => s.explain_blocks?.some((b) => b.id === block)))?.key, true)
    // After the new part is on screen and the effect above has moved it to its top.
    setTimeout(() => document.getElementById(`explain-${block}`)?.scrollIntoView({ block: "center" }), 150)
  }, [address, parts, go])

  // "I finished reading" covers every part. Before that, a part is read once it was left by Next.
  const readingFinished = !!lessonState?.facts?.reading_finished
  const isRead = (p: LearnPart) => readingFinished || marks.has(`read/${p}`)
  const isAnswered = (exerciseId: string) => checkResults[exerciseId] !== undefined || !!recalls[exerciseId] || !!priors[exerciseId]
  const nextCheckpoint = checkpointExercises.findIndex((e) => !isAnswered(e.id))

  // A link to Learn names no part: carry on at the first unread one, else at the Quick recall
  // under the last one while a question is open. The part then goes into the address, so finishing it does not move the learner.
  // `marks` always holds the open screen once this browser's record has been read.
  const resumePart = parts.find((p) => !isRead(p.key))?.key ?? parts.at(nextCheckpoint >= 0 ? -1 : 0)?.key
  const canResume = view === "learn" && marks.has("learn") && (!isAuthed || progress.ready)
    && !["part", "checkpoint", "block"].some((k) => address.has(k))
  useEffect(() => {
    if (canResume && resumePart) go("learn", resumePart, true)
  }, [canResume, resumePart, go])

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

  if (loading) return <div className="flex justify-center py-16"><Loader2 className="w-6 h-6 animate-spin text-primary" /></div>
  if (!lesson) return <p className="text-red-400 text-sm">{error || "Lesson not found"}</p>

  const action = lessonState?.next_action
  const actStep = stepForAct(action?.act)
  // Only the overview gets the full header; the working screens keep the room for the work.
  const overview = view === "start" || view === "all"
  const isLearn = view === "learn" || view === "all"
  // Reading and answering keep only what helps with that; the rest waits on the other screens.
  const working = view === "warmup" || view === "learn" || view === "quiz"
  const readingEnds = view === "all" || (view === "learn" && partIndex === parts.length - 1)
  // The quiz needs the width for its feedback panel, and nothing beside it to wander off to.
  const railOpen = showChapters && view !== "quiz"

  // One primary control per screen, chosen by the Journey Authority. An act of the Learn screen
  // makes the way there primary; any other act is a link straight to where it happens.
  const actLink = action && actStep !== "learn" && !(view === "quiz" && actStep === "quiz")
    ? <ActLink action={action} lessonId={lessonId} /> : null
  const towardsLearn = actStep === "learn" ? action : null

  const checkpointButton = isPrimary(action, "take_checkpoint") && nextCheckpoint >= 0 && (
    <button type="button" onClick={() => showCheck(nextCheckpoint)} className={LOUD} {...mark(true, "take_checkpoint")}>
      {JOURNEY_ACTS.take_checkpoint.cta}
    </button>
  )

  const footer = () => {
    if (view === "start") {
      return (
        <StepFooter next={{ label: "Next: Warm-up", onGo: () => go("warmup") }} nextAct={towardsLearn} loud={!isAuthed}>
          {actLink}
        </StepFooter>
      )
    }
    if (view === "warmup") {
      return (
        <StepFooter
          back={{ label: "Start", onGo: () => go("start") }}
          next={{ label: "Next: Learn", onGo: () => go("learn") }} nextAct={towardsLearn} loud={!isAuthed}
        >
          {actLink}
        </StepFooter>
      )
    }
    if (view === "learn" && partIndex < parts.length - 1) {
      const following = parts[partIndex + 1].key
      return (
        <StepFooter
          back={partIndex > 0
            ? { label: LEARN_PART_LABELS[parts[partIndex - 1].key], onGo: () => go("learn", parts[partIndex - 1].key) }
            : { label: "Warm-up", onGo: () => go("warmup") }}
          next={{ label: `Next: ${LEARN_PART_LABELS[following]}`, onGo: () => { addMarks([`read/${parts[partIndex].key}`]); go("learn", following) } }}
          nextAct={towardsLearn} loud={!isAuthed}
        >
          {actLink}
        </StepFooter>
      )
    }
    if (isLearn) {
      return (
        <StepFooter
          back={view === "all" || parts.length < 2 ? undefined
            : { label: LEARN_PART_LABELS[parts[partIndex - 1].key], onGo: () => go("learn", parts[partIndex - 1].key) }}
          // "I finished reading" comes first when it is due, and then offers the quiz itself.
          // With the act on the quiz, its own link already goes there.
          next={actStep === "quiz" || isPrimary(action, "finish_reading") ? undefined : {
            label: "Next: Quiz",
            onGo: () => {
              // A signed-in learner has "I finished reading" for this; a guest has only Next.
              if (!isAuthed && openPart) addMarks([`read/${openPart}`])
              go("quiz")
            },
          }}
          loud={!isAuthed}
        >
          {isPrimary(action, "finish_reading") && (
            <button
              type="button"
              onClick={() => progressService.finishReading(lessonId).then(setLessonState).catch(() => {})}
              className={LOUD}
              {...mark(true, "finish_reading")}
            >
              <CheckCircle2 className="w-4 h-4" /> {LESSON_FINISH.cta}
            </button>
          )}
          {checkpointButton}
          {actLink}
        </StepFooter>
      )
    }
    if (view === "quiz") {
      return (
        <StepFooter
          back={{ label: "Learn", onGo: () => go("learn", parts.at(-1)?.key) }}
          next={{ label: FINISH.ctaResult, onGo: () => go("interview") }} loud={!isAuthed}
        >
          {actLink}
        </StepFooter>
      )
    }
    return <StepFooter back={{ label: "Quiz", onGo: () => go("quiz") }}>{actLink}</StepFooter>
  }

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
      {!focusMode && railOpen && (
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
        className={`${focusMode ? "w-full min-w-0" : "reading-scroll w-full min-w-0 lg:order-1 lg:flex-1 lg:h-[calc(100vh-7rem)] lg:overflow-y-auto overflow-x-hidden"}${!focusMode && railOpen ? " lg:max-w-4xl" : ""}`}
      >
        {/* Reading measure: fills the available width rather than capping to a
            fixed narrow measure — hugs the chapters rail when it's open (no
            dead gap), widens + centres when collapsed. */}
        {/* pb-24 (mobile): the floating Lucy launcher parks bottom-right — without this
            clearance it sits ON the Discussion composer / practice CTA at the page end. */}
        {/* Reading measure (owner, Lesson v2): article width, not app width. The old
            rail-collapsed max-w-[96rem] stretched paragraphs across ~1500px — reading
            felt like a blog stretched thin. 3xl then felt narrow (owner, 2026-12-30), so
            the text column is now ~830px on a wide screen. */}
        <div className={`w-full min-w-0 space-y-6 transition-[max-width] duration-300 pb-24 lg:pb-8 ${focusMode ? "mx-auto max-w-4xl px-4 lg:px-8 py-8" : railOpen ? "max-w-4xl px-4 lg:px-2" : view === "quiz" ? "mx-auto max-w-5xl px-4 lg:px-8" : "mx-auto max-w-4xl px-4 lg:px-8"}`}>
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
            {view === "all" && <ReadingProgressBar containerRef={readRef} articleRef={articleRef} />}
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
                  hidden={view === "quiz"}
                  className="hidden lg:[&:not([hidden])]:inline-flex items-center gap-1.5 text-xs px-2.5 py-1.5 rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-[#233029] transition-colors"
                >
                  {showChapters ? <PanelLeftClose className="w-4 h-4" /> : <PanelLeftOpen className="w-4 h-4" />}
                  <span className="hidden sm:inline">Chapters</span>
                </button>
              </div>
              <div className="flex items-center gap-1.5 shrink-0">
                {!focusMode && !working && isAuthed && <LessonEngagementBar lessonId={lessonId} />}
                {/* On the working screens her own button is there, and carries the same lesson. */}
                {!focusMode && !working && isAuthed && (
                  <a
                    href={`/chat?lesson_id=${lessonId}&from=lesson`}
                    title="Ask Lucy about this lesson"
                    className="inline-flex items-center justify-center gap-1.5 text-xs font-bold min-h-11 md:min-h-0 px-2.5 py-1.5 rounded-lg text-primary hover:bg-primary/10 transition-colors"
                  >
                    <LucyFace size="sm" /> <span className="hidden sm:inline">Ask Lucy</span>
                  </a>
                )}
                {!focusMode && isAuthed && <LessonNotes lessonId={lessonId} />}
                {!working && (
                <button
                  onClick={() => setSharing(true)}
                  title="Share as an Instagram carousel"
                  aria-label="Share as an Instagram carousel"
                  className="inline-flex items-center justify-center w-11 h-11 md:w-8 md:h-8 rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-[#233029] transition-colors"
                >
                  <Share2 className="w-4 h-4" />
                </button>
                )}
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
            className={`${overview ? "space-y-8" : "space-y-5"} !mt-0 lg:!mt-2 transition-opacity duration-200 motion-reduce:transition-none ${swapping ? "opacity-40" : "opacity-100"}`}
          >
            <LessonStepNav
              lessonId={lessonId}
              view={view}
              visited={(s) => marks.has(s)}
              completed={(s) => (s === "learn" && readingFinished) || (s === "quiz" && lessonCompleted)}
              onGo={go}
            />

            <div>
              {overview && <div className="flex items-center gap-2 flex-wrap">
                {lessonNumber !== null && siblingChapters.length > 0 && (
                  <span className="text-[10px] font-bold uppercase tracking-wider px-2 py-1 rounded bg-[#233029] text-on-surface-variant">
                    Lesson {lessonNumber} of {siblingChapters.length}
                  </span>
                )}
                <span className={`text-[10px] uppercase tracking-wider px-2 py-1 rounded ${LEVEL_STYLES[lesson.level] || ""}`}>{lesson.level}</span>
                <span className="inline-flex items-center gap-1 text-xs text-on-surface-variant">
                  <Clock className="w-3.5 h-3.5" /> ~{lessonMinutes} min read
                </span>
              </div>}
              <h1 className={overview
                ? "mt-2 text-[2rem] sm:text-3xl leading-[1.08] pb-1 font-extrabold tracking-tight break-words bg-gradient-to-r from-[#10e0a0] via-[#5eead4] to-[#10c98c] bg-clip-text text-transparent animate-gradient-x bg-[length:200%_auto]"
                : "text-sm font-semibold text-on-surface-variant break-words"}>{lesson.title}</h1>
            </div>

            {/* SCREEN 1. Its text and the Learn screen's are always in the page and only hidden,
                so a search engine that never clicks still reads the whole lesson. */}
            <div hidden={!overview}>
              <div className="space-y-6">
                {lesson.summary && <p className="text-on-surface-variant leading-7">{lesson.summary}</p>}
                {lesson.topic && <LessonObjectives topic={lesson.topic} />}
                {/* Lucy's intro (S2-6): past → current → next milestone, from evidence. */}
                {!focusMode && (
                  <LucyLessonIntro
                    ctx={lucyCtx}
                    prevTitle={prevChapter?.title ?? null}
                    prevCompleted={prevCompleted}
                    nextTitle={nextChapter?.title ?? null}
                  />
                )}
              </div>
            </div>

            {view === "warmup" && <LessonWarmup lessonId={lessonId} />}

            <div hidden={!isLearn}>
              <LessonLearn
                lesson={lesson}
                parts={parts}
                part={view === "all" ? "all" : openPart ?? "all"}
                isRead={isRead}
                onSuggestEdit={!focusMode && isAuthed
                  ? (id, note = "") => { setSuggestNote(note); setSuggestSectionId(id) }
                  : undefined}
              />
            </div>

            {(view === "quiz" || view === "interview") && (
              !mounted ? null
                : !isAuthed ? <SignInGate />
                : view === "interview" ? (
                  <>
                    <LessonResult lessonId={lessonId} />
                    {!focusMode && lessonCompleted && (
                      <LucyLessonOutro ctx={lucyCtx} lessonId={lessonId} nextLesson={nextChapter} action={action} />
                    )}
                    <Link href={challengesHref(lessonId)} className="inline-flex min-h-11 items-center gap-2 text-sm font-semibold text-primary hover:underline">
                      <Dumbbell className="w-4 h-4" /> More coding practice
                    </Link>
                  </>
                )
                : progress.ready
                  ? <LessonQuiz lesson={lesson} lessonId={lessonId} progress={progress} onShowResult={() => go("interview")} footer={footer()} />
                  : <Loader2 className="mx-auto w-6 h-6 animate-spin text-primary" aria-label="Loading" />
            )}

            {/* Mounted only here, so coming back to it shows what was answered since. */}
            {readingEnds && progress.ready && checkpointExercises.length > 0 && (
              <LessonQuickCheck
                lessonId={lessonId}
                questions={checkpointExercises}
                priors={recalls}
                onAnswered={onCheckpointAnswered}
                onRecorded={onCheckpointRecorded}
              />
            )}

            {/* What the finished reading leads to, under the last part. */}
            {readingEnds && (
              <>
                {isAuthed && lessonState && <LessonStatus state={lessonState} />}
                {isPrimary(action, "finish_reading") && (
                  <div>
                    <p className="text-xs text-on-surface-variant">{LESSON_FINISH.note}</p>
                    <p className="text-xs text-primary/90 font-semibold mt-0.5">{LESSON_FINISH.handoff}</p>
                  </div>
                )}
                {(isPrimary(action, "take_quiz") || isPrimary(action, "take_checkpoint")) && (
                  <p className="text-sm text-on-surface-variant">
                    <span className="font-semibold text-on-surface">{LESSON_FINISH.done}.</span> {LESSON_FINISH.next}
                  </p>
                )}
                {/* Reflection: only what happened in this sitting. No checks taken, nothing said. */}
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
              </>
            )}

            {/* The quiz shows this itself, after its last question. */}
            {!(view === "quiz" && isAuthed) && footer()}

            {/* A guest never gets past the sign-in, so the way to other lessons is there too. */}
            {!focusMode && (view === "interview" || view === "all" || (view === "quiz" && mounted && !isAuthed)) && (
              <LessonNeighbors prev={prevChapter} next={nextChapter} />
            )}

            {!focusMode && readingEnds && <LessonSources citations={lesson.citations} />}

            {/* Discussion — reading is open to anyone viewing the published lesson;
                posting/replying/reporting require login. */}
            {!focusMode && view === "all" && <LessonDiscussion lessonId={lessonId} canPost={isAuthed} />}
            {!focusMode && view === "learn" && readingEnds && (
              <details>
                <summary className="flex min-h-11 cursor-pointer items-center text-xs text-on-surface-variant hover:text-primary">
                  Questions and comments from learners
                </summary>
                <LessonDiscussion lessonId={lessonId} canPost={isAuthed} />
              </details>
            )}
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
          initialNote={suggestNote}
          onClose={() => setSuggestSectionId(null)}
        />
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

function SignInGate() {
  return (
    <section className="rounded-2xl border border-[#3a4a40]/25 bg-[#18221d] p-6">
      <h2 className="text-lg font-bold text-on-surface">Create an account to take the quiz</h2>
      <p className="mt-1 text-sm text-on-surface-variant">Your answers and your score are saved to it. Reading the lesson stays open to everyone.</p>
      <div className="mt-4 flex flex-wrap gap-3">
        <Link href="/register" className={LOUD}>Sign up</Link>
        <Link href="/login" className={QUIET}>Log in</Link>
      </div>
    </section>
  )
}
