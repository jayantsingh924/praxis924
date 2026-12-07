/*
 * Praxis924 — full-screen practice workspace.
 * Quiz is the primary tab (full-width, comfortable); the coding Challenge is an
 * optional LeetCode-style split (problem pane + Monaco editor + AI verdict); About lists sources.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect, useMemo, useRef, useState } from "react"
import { useParams, useRouter } from "next/navigation"
import {
  ArrowLeft, Play, Loader2, RotateCcw, CheckCircle2, XCircle, Sparkles,
  Dumbbell, Database, Bot, Terminal, FileText, BookOpen, BookMarked,
  Lightbulb, ChevronDown, ChevronRight, History,
} from "lucide-react"
import {
  contentService, LearnerLesson, CodingChallenge, ChallengeExample, ChallengeSummary,
  ChallengeAttempt, GradeResult, GradeScores, RunResult,
} from "@/domains/curriculum/api/content-service"
import { progressService, stateAtLeast } from "@/domains/learning/api/progress-service"
import type { LessonState, PriorAttempt } from "@/domains/learning/api/progress-service"
import { Citation, ContentSummary } from "@/domains/curriculum/types"
import { extractError } from "@/shared/api/errors"
import { summarizeCitations } from "@/domains/curriculum/lib/citation-display"
import { useAuthStore } from "@/shared/session/use-auth-store"
import { Markdown } from "@/shared/ui/markdown/markdown"
import { useLessonContext } from "@/domains/mentor/components/lucy-lesson-frame"
import { verdictWhy, verdictNext, QUIZ_REVIEW, QUIZ_NAV, LESSON_STATE_LABELS, FINISH, JOURNEY_ACTS, LUCY_QUIZ } from "@/domains/mentor/lib/lucy-voice"
import { FinishLayer } from "@/domains/learning/components/finish-layer"
import { CodeEditor } from "@/shared/ui/code-editor"
import { ExerciseItem } from "@/domains/learning/components/exercise-item"
import { useLucyStore } from "@/domains/mentor/store/use-lucy-store"
import { LucyCelebration, type CelebrationFacts } from "@/domains/mentor/components/lucy-celebration"
import Link from "next/link"
import { LucyFace } from "@/domains/mentor/components/lucy-face"
import { LUCY_EDITOR } from "@/domains/mentor/lib/lucy-voice"
import { useLanguage } from "@/shared/lib/i18n"

type Tab = "quiz" | "challenge" | "about"
type BottomTab = "output" | "result" | "attempts"

// Exercise kinds that record a definitive answer (drive auto-completion).
const GRADEABLE = new Set(["mcq", "fill_blank"])

// Editor autosave (per challenge) — survives refreshes and question switches.
const codeKey = (challengeId: string) => `praxis924:code:${challengeId}`

export default function PracticePage() {
  const router = useRouter()
  const params = useParams()
  const lessonId = params.lessonId as string
  const token = useAuthStore((s) => s.token)
  // Auth is read from localStorage synchronously, so the first client render must match the
  // token-less server render (CLAUDE.md: React #418) — gate everything behind mounted.
  const [mounted, setMounted] = useState(false)
  useEffect(() => setMounted(true), [])

  const [lesson, setLesson] = useState<LearnerLesson | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [siblingChapters, setSiblingChapters] = useState<ContentSummary[]>([])
  const [neighbors, setNeighbors] = useState<{ prev: { id: string; title: string } | null; next: { id: string; title: string } | null }>({ prev: null, next: null })

  // Challenge flow: question list first (lazy, on first tab open) → pick one → split editor.
  // Questions and problems are persisted server-side; the client cache only avoids
  // refetching within this session.
  const [questions, setQuestions] = useState<ChallengeSummary[] | null>(null)
  const [questionsLoading, setQuestionsLoading] = useState(false)
  const [questionsError, setQuestionsError] = useState<string | null>(null)
  const questionsRequested = useRef(false)
  const [selected, setSelected] = useState<ChallengeSummary | null>(null)
  const [challenge, setChallenge] = useState<CodingChallenge | null>(null)
  const [challengeLoading, setChallengeLoading] = useState(false)
  const [challengeError, setChallengeError] = useState<string | null>(null)
  const challengeCache = useRef<Map<string, CodingChallenge>>(new Map())
  const selectedIdRef = useRef<string | null>(null)

  // Lucy's lesson context for the verdict's WHY beat (S2-8) — silent-absent on failure.
  const lucyCtx = useLessonContext(token ? lessonId : "")
  const lucySkillName = lucyCtx?.skills[0]?.name ?? null

  const [tab, setTab] = useState<Tab>("quiz")
  // Topic Practice deep-link: /practice/{lessonId}?challenge={id} lands on the Challenge
  // tab with that question preselected (read once from location — no useSearchParams, so
  // no Suspense requirement). One-shot: cleared after the first successful open.
  const preselectRef = useRef<string | null>(null)
  useEffect(() => {
    const id = new URLSearchParams(window.location.search).get("challenge")
    if (id) {
      preselectRef.current = id
      setTab("challenge")
    }
  }, [])
  const [challengeTab, setChallengeTab] = useState<"description" | "solution">("description")
  const [bottomTab, setBottomTab] = useState<BottomTab>("output")
  const [bottomOpen, setBottomOpen] = useState(true)

  const [code, setCode] = useState("")
  const [result, setResult] = useState<GradeResult | null>(null)
  const [runResult, setRunResult] = useState<RunResult | null>(null)
  const [attempts, setAttempts] = useState<ChallengeAttempt[] | null>(null)
  const [attemptsLoading, setAttemptsLoading] = useState(false)
  const [busy, setBusy] = useState<"run" | "submit" | null>(null)
  const [passed, setPassed] = useState(false)
  // Sources tab: collapsed to "[Primary] [+N more]" by default, same as the lesson viewer.
  const [sourcesExpanded, setSourcesExpanded] = useState(false)

  // Lucy's body register, read as actions only (never subscribed to her state here —
  // this page drives her, it does not render her; she lives at shell level, TR-1).
  const lucy = useLucyStore.getState()

  // Facts for Lucy's celebration, captured at submit time.
  //
  // C8 — only what is ACTUALLY known may be claimed. Server-side attempt history is
  // nulled right after a submit (it is refetched lazily), so instead of guessing at a
  // lifetime attempt count this tracks what is genuinely observable: submissions made
  // in THIS sitting, and how correctness moved across them. C-1 then decides whether
  // that amounts to a demonstrated capability change worth marking at all — a
  // first-attempt pass with nothing to compare against is activity, not evidence, and
  // evidenceSentence() returns null for it.
  const [celebration, setCelebration] = useState<CelebrationFacts | null>(null)
  const submitStats = useRef<Record<string, { count: number; best: number | null }>>({})

  // The open challenge IS Lucy's object of attention. Without this she sat in `present`
  // through the whole workspace — i.e. the body register claimed she was attending to
  // nothing while the learner did the hardest work on the platform (§6.3), and R3's
  // "presence maintained, intervention withheld" was only half-true: she was present
  // but not with anything.
  //
  // Intent `guarding` is the accurate one here — she is holding the protected silence
  // (S-2), not merely observing. It is recorded, not yet used to drive motion.
  useEffect(() => {
    const l = useLucyStore.getState()
    // Owner ruling 5: the practice workspace is a LEARNING surface from the moment it
    // opens, not only once a challenge is picked. Sitting in `present/none` here read as
    // "she is there but with nothing" while the learner was already working through the
    // quiz — effectively absent. `preparing` is the honest state before a specific
    // problem exists; `guarding` once one does, because she is then holding the
    // protected silence (S-2).
    l.setObject(true, selected ? "guarding" : "preparing")
    l.toAttending(selected ? "guarding" : "preparing", "work")
  }, [selected])

  // Completion State Machine (contract 2026-07-31): the canonical state, consumed
  // verbatim. The legacy `completed` boolean, its auto-setComplete effect, and the
  // local `answered` set are DELETED (Amendment 2 — no fallback branches):
  // quiz_done DERIVES server-side from attempts, and the progress bar reads the
  // server's facts, so it finally survives a reload.
  const [lessonState, setLessonState] = useState<LessonState | null>(null)
  // Step 2 (contract D5): what the learner answered last time. Fetched once —
  // hydration is a page-load concern, and re-fetching mid-quiz would fight the
  // learner's in-progress answers.
  const [priors, setPriors] = useState<Record<string, PriorAttempt>>({})
  const [priorsReady, setPriorsReady] = useState(false)
  /**
   * D22 — the checkpoint filter reads the priors AS THEY WERE AT HYDRATION, never
   * the live ones. The filter drops a checkpoint question once an attempt for it
   * exists; with a scrolling list that merely removed a card, but a stepper indexes
   * the list BY POSITION, so answering a not-yet-answered checkpoint question
   * mid-quiz would shrink the array under the cursor and slide the *next* question
   * in under the feedback the learner is still reading. Freezing the membership
   * input keeps the question list stable for the whole sitting — which is the same
   * reasoning that already makes `priors` a load-time fetch.
   */
  const [initialPriors, setInitialPriors] = useState<Record<string, PriorAttempt>>({})
  /**
   * Which question is on screen. `cursor === practiceExercises.length` is the END
   * panel (review + where-to-next), not a question — so the last Next has somewhere
   * to land instead of dead-ending on the final card.
   */
  const [cursor, setCursor] = useState(0)
  // Mirror, for the same reason `lessonStateRef` exists: the finish trigger runs
  // inside a promise callback and must read the CURRENT position, not a capture.
  const cursorRef = useRef(0)
  const goTo = (n: number) => {
    cursorRef.current = n
    setCursor(n)
  }
  /**
   * The ladder crossed into `quiz_done` during THIS sitting. Recorded here and
   * acted on nowhere near the answer.
   *
   * OWNER RULING (2026-08-08): *"The quiz completion moment must not fire merely
   * because the final answer was recorded. It fires when the learner advances from
   * the final question via the final Next action."* Answering the last question then
   * being interrupted mid-feedback is the exact beat this prevents.
   *
   * Keeping it a CROSSING (not `quizDone`) also preserves the original contract that
   * the moment cannot fire on a revisit: a learner who finished this quiz last week
   * has no crossing today, so stepping through again stays quiet.
   */
  const crossedRef = useRef(false)
  // Step 2D — the finish moment fires when the LADDER crosses into quiz_done
  // (derived server-side, so it cannot fire twice, cannot fire on a revisit, and
  // cannot disagree with the dashboard). `finishSeen` latches for this mount so
  // re-deriving after the review act doesn't reopen it.
  const [finishOpen, setFinishOpen] = useState(false)
  // Refs, not state: the crossing check must read the PREVIOUS state without a
  // stale closure, and the latch must survive re-renders without being part of
  // render output. `applyLessonState` keeps the mirror truthful — use it for
  // every write, or the crossing check silently compares against a stale value.
  const finishSeenRef = useRef(false)
  const lessonStateRef = useRef<LessonState | null>(null)

  /**
   * The finish moment's ONE next step, named by the Journey Authority.
   *
   * What was here before: `challenge ? … : nextChapter ? … : back to lesson`. A local
   * ternary with no branch for review and none for practice — so the beat that should
   * have carried the learner into the review walk offered "Back to Lesson / Next Lesson"
   * instead, which is exactly the confusion the walkthrough reported. It is deleted, not
   * kept as a fallback: a fallback would quietly reassert itself the first time the act
   * arrived a tick late.
   *
   * The act's `lesson_id` is where the act happens — for `next_lesson` that is the lesson
   * AFTER this one, which this screen has no business working out for itself.
   */
  const finishNext = useMemo(() => {
    const a = lessonState?.next_action
    const label = (a && JOURNEY_ACTS[a.act]?.cta) || FINISH.ctaLesson
    if (!a) return { label, onGo: () => router.push(`/learn/lessons/${lessonId}`) }
    if (a.act === "continue_practice" || a.act === "review_answers") {
      // Already in the workspace: the act is here, so close the layer rather than navigate.
      return { label, onGo: () => setFinishOpen(false) }
    }
    return {
      label,
      onGo: () => router.push(`/learn/lessons/${a.lesson_id ?? lessonId}`),
    }
  }, [lessonState, lessonId, router])

  const applyLessonState = (s: LessonState) => {
    lessonStateRef.current = s
    setLessonState(s)
  }
  // Resizable horizontal split inside the Challenge tab (left % of the body width, desktop only).
  const [leftWidth, setLeftWidth] = useState(45)
  const containerRef = useRef<HTMLDivElement>(null)
  // Below `lg` the split becomes a stacked single-pane view with a Problem/Code switcher.
  const [mobilePane, setMobilePane] = useState<"problem" | "editor">("problem")
  const [isDesktop, setIsDesktop] = useState(false)
  useEffect(() => {
    const mq = window.matchMedia("(min-width: 1024px)")
    setIsDesktop(mq.matches)
    const onChange = (e: MediaQueryListEvent) => setIsDesktop(e.matches)
    mq.addEventListener("change", onChange)
    return () => mq.removeEventListener("change", onChange)
  }, [])
  const draggingRef = useRef(false)

  // Challenge + grading require a logged-in learner.
  useEffect(() => {
    if (!token) router.replace("/login")
  }, [token, router])

  // Exercises are served per-language, so this must be a fetch dependency —
  // otherwise a language change leaves the practice workspace on stale text.
  const language = useLanguage()

  useEffect(() => {
    let active = true
    contentService
      .getLesson(lessonId)
      .then((l) => active && setLesson(l))
      .catch(() => active && setError("Couldn't load this practice session."))
      .finally(() => active && setLoading(false))
    // Opening the workspace is a legitimate open act (deep links land here
    // without the viewer); idempotent, returns the canonical state.
    progressService.openLesson(lessonId).then((s) => {
      if (active) applyLessonState(s)
    }).catch(() => {})
    progressService.lessonAttempts(lessonId)
      .then((r) => {
        if (!active) return
        const map = Object.fromEntries(r.attempts.map((a) => [a.exercise_id, a]))
        setPriors(map)
        setInitialPriors(map) // frozen from here on — see the field's note
      })
      .catch(() => { /* quiz simply renders fresh */ })
      .finally(() => { if (active) setPriorsReady(true) })
    return () => { active = false }
  }, [lessonId, language])

  // `passed` stays a local optimistic flag for the submit flow; its source of
  // truth is the canonical state's challenge_proven marker (OQ-3).
  useEffect(() => {
    if (lessonState?.challenge_proven) setPassed(true)
  }, [lessonState])

  // Sibling chapters, for the "what's next" card under the last question. Same
  // fetch + ordering the lesson viewer uses, so the two agree on what "next"
  // means. Best-effort: the quiz itself doesn't depend on it.
  useEffect(() => {
    if (!lesson?.framework_id) return
    let active = true
    contentService
      .getLessonContext(lessonId)
      .then((ctx) => {
        if (!active) return
        setSiblingChapters(ctx.lessons as unknown as ContentSummary[])
        setNeighbors({ prev: ctx.prev, next: ctx.next })
      })
      .catch(() => {})
    return () => { active = false }
  }, [lesson?.framework_id, lessonId])

  // Load the persisted question list the first time the tab is opened. Server generates
  // it once per lesson; afterwards this is a plain DB read.
  const fetchQuestions = () => {
    setQuestionsLoading(true)
    setQuestionsError(null)
    contentService
      .listChallenges(lessonId)
      .then(setQuestions)
      .catch((e) => {
        setQuestions(null)
        setQuestionsError(extractError(e, "Couldn't prepare challenge questions."))
      })
      .finally(() => setQuestionsLoading(false))
  }
  useEffect(() => {
    if (tab !== "challenge" || questionsRequested.current) return
    questionsRequested.current = true
    fetchQuestions()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [tab, lessonId])

  // Complete the deep-link: once the question list is in, open the preselected one.
  // Unknown id (stale link after regeneration) degrades to the normal list — never an error.
  useEffect(() => {
    if (!preselectRef.current || !questions) return
    const q = questions.find((x) => x.id === preselectRef.current)
    preselectRef.current = null
    if (q) openQuestion(q)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [questions])

  // Pick a question from the list → load (server generates + persists on first open).
  const openQuestion = (q: ChallengeSummary) => {
    selectedIdRef.current = q.id
    setSelected(q)
    setResult(null)
    setRunResult(null)
    setAttempts(null)
    setChallengeError(null)
    setBottomTab("output")
    setMobilePane("problem")
    const cached = challengeCache.current.get(q.id)
    if (cached) {
      setChallenge(cached)
      setChallengeLoading(false)
      setCode(localStorage.getItem(codeKey(q.id)) ?? cached.starting_code ?? "")
      return
    }
    setChallenge(null)
    setCode("")
    setChallengeLoading(true)
    contentService
      .getChallenge(lessonId, q.id)
      .then((c) => {
        challengeCache.current.set(q.id, c)
        if (selectedIdRef.current !== q.id) return // switched away meanwhile
        setChallenge(c)
        setCode(localStorage.getItem(codeKey(q.id)) ?? c.starting_code ?? "")
      })
      .catch((e) => {
        if (selectedIdRef.current === q.id)
          setChallengeError(extractError(e, "Couldn't generate this challenge."))
      })
      .finally(() => {
        if (selectedIdRef.current === q.id) setChallengeLoading(false)
      })
  }

  const backToQuestions = () => {
    selectedIdRef.current = null
    setSelected(null)
    setResult(null)
    setRunResult(null)
    setChallengeError(null)
  }

  // Autosave the editor per challenge (debounced) — survives refreshes and switches.
  useEffect(() => {
    if (!selected || !challenge) return
    const t = setTimeout(() => localStorage.setItem(codeKey(selected.id), code), 400)
    return () => clearTimeout(t)
  }, [code, selected, challenge])

  // Attempt history — fetched lazily when the Attempts tab is opened.
  useEffect(() => {
    if (bottomTab !== "attempts" || !selected || attempts !== null || attemptsLoading) return
    const qid = selected.id
    setAttemptsLoading(true)
    contentService
      .listAttempts(lessonId, qid)
      .then((rows) => { if (selectedIdRef.current === qid) setAttempts(rows) })
      .catch(() => { if (selectedIdRef.current === qid) setAttempts([]) })
      .finally(() => { if (selectedIdRef.current === qid) setAttemptsLoading(false) })
  }, [bottomTab, selected, attempts, attemptsLoading, lessonId])

  // Reflect a graded attempt into the list view (attempt count + solved checkmark).
  const noteAttempt = (id: string, solvedNow: boolean) =>
    setQuestions((prev) =>
      prev ? prev.map((q) => (q.id === id ? { ...q, attempts: q.attempts + 1, solved: q.solved || solvedNow } : q)) : prev,
    )

  // Drag-to-resize the split pane.
  useEffect(() => {
    const onMove = (e: MouseEvent) => {
      if (!draggingRef.current || !containerRef.current) return
      const rect = containerRef.current.getBoundingClientRect()
      const pct = ((e.clientX - rect.left) / rect.width) * 100
      setLeftWidth(Math.min(68, Math.max(28, pct)))
    }
    const onUp = () => {
      draggingRef.current = false
      document.body.style.cursor = ""
      document.body.style.userSelect = ""
    }
    window.addEventListener("mousemove", onMove)
    window.addEventListener("mouseup", onUp)
    return () => {
      window.removeEventListener("mousemove", onMove)
      window.removeEventListener("mouseup", onUp)
    }
  }, [])

  const gradeableIds = useMemo(
    () => new Set((lesson?.exercises ?? []).filter((e) => GRADEABLE.has(e.exercise_type)).map((e) => e.id)),
    [lesson],
  )
  // Server-derived facts (state machine): the bar reads what the engine knows,
  // not a session-local set — so it survives reloads. quiz_done needs no client
  // trigger at all; it derives from the attempts themselves.
  const answeredCount = lessonState?.facts.gradeable_attempted ?? 0
  const quizDone = stateAtLeast(lessonState?.state, "quiz_done")
  const reviewPending = quizDone && !stateAtLeast(lessonState?.state, "reviewed")

  // Fired only AFTER the attempt is persisted — re-deriving before that reads
  // the ladder as it was before this answer, and the crossing is missed.
  //
  // Both reads are awaited TOGETHER before the finish moment may open: the layer
  // reads its review list once, at mount, so opening it while the attempts fetch
  // is still in flight silently drops the review walk — the learner would get
  // "that part is behind us" over a question they just got wrong (caught by the
  // learner demo, 2026-07-31).
  const handleRecorded = () => {
    Promise.all([
      progressService.lessonState(lessonId),
      progressService.lessonAttempts(lessonId),
    ])
      .then(([s, a]) => {
        setPriors(Object.fromEntries(a.attempts.map((x) => [x.exercise_id, x])))
        // Computed OUTSIDE the state updater. React may invoke an updater more
        // than once (StrictMode, re-render), so opening the finish moment from
        // inside one could fire it twice — and the latch read there was a stale
        // closure capture. Caught in review, 2026-08-01.
        const crossed =
          !stateAtLeast(lessonStateRef.current?.state, "quiz_done") &&
          stateAtLeast(s.state, "quiz_done")
        applyLessonState(s)
        // D22 — RECORD the crossing; do not act on it. The finish moment now belongs
        // to the final Next (see `crossedRef`). The one exception is the race in the
        // other direction: if the learner already pressed that final Next while this
        // refetch was in flight, the trigger has been and gone, so it fires here
        // instead. Both paths share `finishSeenRef`, so exactly one of them wins.
        if (crossed) {
          crossedRef.current = true
          if (cursorRef.current >= practiceExercises.length && !finishSeenRef.current) {
            finishSeenRef.current = true
            setFinishOpen(true)
          }
        }
      })
      .catch(() => {})
  }

  // D31 + R9/A1: the checkpoint questions the learner already answered are not repeated
  // here. Membership comes from the AUTHORITY (lesson_state_service via lessonState.facts)
  // — the local "first two MCQs" copy that shipped with D31 was itself the A1 defect class
  // (one truth, two derivations) and has been deleted.
  //
  // DISPLAY ONLY. The quiz gate is "every gradeable exercise has >= 1 attempt"; hiding a
  // question the learner ALREADY ANSWERED cannot change a gate that asks only whether it
  // was attempted.
  const checkpointIds = useMemo(
    () => new Set(lessonState?.facts?.checkpoint_ids ?? []),
    [lessonState],
  )
  /** An UNANSWERED checkpoint still appears: skipping it in the lesson must not make the
   *  question vanish from the platform entirely. */
  const practiceExercises = useMemo(
    () => (lesson?.exercises ?? []).filter((ex) => !(checkpointIds.has(ex.id) && !!initialPriors[ex.id])),
    [lesson, checkpointIds, initialPriors],
  )
  const hiddenCheckpointCount = (lesson?.exercises?.length ?? 0) - practiceExercises.length

  // The ones that slipped, in question order — the review walk's material.
  const wrongForReview = useMemo(
    () =>
      (lesson?.exercises ?? [])
        .map((ex) => ({ ex, prior: priors[ex.id] }))
        .filter((x): x is { ex: typeof x.ex; prior: PriorAttempt } => !!x.prior && !x.prior.is_correct),
    [lesson, priors],
  )
  // "Improvement" = a question answered wrong before and right now. Enough to
  // acknowledge warmly; never enough to claim understanding (owner ruling).
  const improved = useMemo(
    () => Object.values(priors).some((p) => p.attempts > 1 && p.is_correct),
    [priors],
  )
  const correctCount = useMemo(
    () => Object.values(priors).filter((p) => p.is_correct && gradeableIds.has(p.exercise_id)).length,
    [priors, gradeableIds],
  )

  // ── D22 stepper movement (declared here: it reads `practiceExercises`) ────────
  const lastIndex = practiceExercises.length - 1
  /** Past the last question — the END panel, not a question. */
  const atEnd = cursor > lastIndex
  const current = atEnd ? null : practiceExercises[cursor]
  const goPrev = () => { if (cursor > 0) goTo(cursor - 1) }
  /** Forward. On the final question THIS is the act that completes the quiz — never
   *  the answer that preceded it (owner ruling). Skipping stays allowed exactly as it
   *  is at the checkpoint: with no crossing there is simply no moment to open. */
  const goNext = () => {
    if (cursor < lastIndex) { goTo(cursor + 1); return }
    goTo(practiceExercises.length)
    if (crossedRef.current && !finishSeenRef.current) {
      finishSeenRef.current = true
      setFinishOpen(true)
    }
  }
  const unansweredCount = useMemo(
    () => practiceExercises.filter((ex) => gradeableIds.has(ex.id) && !priors[ex.id]).length,
    [practiceExercises, gradeableIds, priors],
  )
  // The list can still settle during the first moments — `checkpoint_ids` and the
  // prior attempts arrive on two separate requests, so the filter is not final on
  // the first paint. Keep the cursor inside the list: an out-of-range cursor would
  // render the END panel for a quiz that still has questions in it.
  useEffect(() => {
    if (cursorRef.current > practiceExercises.length) goTo(practiceExercises.length)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [practiceExercises.length])

  // Mentor Loop (editor): consecutive failed runs on the current problem. Drives
  // Lucy's run-result beat — first wall points at the error, a repeat points at
  // the hint ladder (B9: nudge toward instrumental help, never the solution).
  const [failedRuns, setFailedRuns] = useState(0)
  useEffect(() => { setFailedRuns(0) }, [selected])

  // Run — executes the code for REAL in an isolated sandbox (honest LeetCode semantics).
  const runCode = async () => {
    if (!code.trim() || busy) return
    setBusy("run")
    setRunResult(null)
    setBottomOpen(true)
    setBottomTab("output")
    try {
      const r = await contentService.runCode(code)
      setRunResult(r)
      setFailedRuns((n) => (r.ok ? 0 : n + 1))
    } catch {
      setRunResult({ ok: false, stdout: "", stderr: "", exit_code: -1, error: "Couldn't reach the code sandbox. Please try again." })
    } finally {
      setBusy(null)
    }
  }

  // Submit — AI grades against the full persisted problem; the attempt is recorded and a
  // pass rolls up into per-question + lesson-level progress (all server-side).
  const submitCode = async () => {
    if (!selected || !challenge || !code.trim() || busy) return
    setBusy("submit")
    setResult(null)
    setBottomOpen(true)
    setBottomTab("result")
    // Lucy's body: grading is REAL computation, so `thinking` is a true claim (A4/C7 —
    // a thinking display over an instant result, or held to seem deliberate, is a
    // false claim in the presence channel). It is set from the work, never a timer.
    lucy.setComputing(true)
    lucy.toThinking()
    try {
      const prior = submitStats.current[selected.id] ?? { count: 0, best: null }
      const r = await contentService.gradeChallenge(lessonId, selected.id, code, true)
      setResult(r)
      setAttempts(null) // stale — refetched next time the Attempts tab opens
      noteAttempt(selected.id, r.passed)
      if (r.passed) setPassed(true)

      const correctness = r.scores?.correctness
      submitStats.current[selected.id] = {
        count: prior.count + 1,
        best:
          typeof correctness === "number"
            ? Math.max(prior.best ?? correctness, correctness)
            : prior.best,
      }
      // Celebration marks demonstrated capability change only (C-1). A failed attempt
      // is never celebrated, and the evidence sentence itself declines to speak when
      // there is nothing non-trivial and true to say (C-2: scarce by design).
      setCelebration(
        r.passed
          ? {
              attemptNumber: prior.count + 1,
              previousCorrectness: prior.best ?? undefined,
              correctness,
              skillName: lucySkillName || undefined,
            }
          : null
      )
      // A completed attempt IS a task boundary — the only place Lucy may initiate
      // (T-2). Until this point the surface is `task` and the language guard refuses
      // every Lucy-initiated statement, which is what keeps her out of mid-attempt.
      lucy.setSurface("boundary")
    } catch {
      setResult({ passed: false, feedback: "Couldn't reach the AI grader. Please try again." })
    } finally {
      setBusy(null)
      lucy.setComputing(false)
      // Back to attending the work. NOT to `present`: composition rule 1 keeps the
      // body where it was through language changes, and she is still with this problem.
      lucy.toAttending("following")
    }
  }

  if (!mounted || !token) return null // pre-hydration, or redirecting to /login

  if (loading) {
    return (
      <div className="h-screen flex items-center justify-center bg-[#0f1714]">
        <Loader2 className="w-6 h-6 animate-spin text-primary" />
      </div>
    )
  }
  if (!lesson) {
    return (
      <div className="h-screen flex flex-col items-center justify-center gap-3 bg-[#0f1714] text-on-surface-variant">
        <p className="text-sm">{error || "Practice session not found."}</p>
        <button onClick={() => router.push("/learn")} className="text-sm text-primary hover:underline">Back to library</button>
      </div>
    )
  }

  const exerciseCount = lesson.exercises.length
  // Presentation-layer filter only (same helper the lesson viewer uses) — hides scraped
  // nav/footer boilerplate ("genindex", "Report a bug", ...) from the learner view without
  // touching `lesson.citations` itself.
  const { visible: visibleCitations, primaryName, moreCount } = summarizeCitations(lesson.citations)
  const glossaryCount = lesson.glossary?.length ?? 0

  // SERVER-computed neighbours (ADR 0021); null until the context loads, so the
  // what's-next block simply isn't rendered rather than flashing a wrong one.
  const prevChapter = neighbors.prev
  const nextChapter = neighbors.next
  const canGrade = !!challenge && !!code.trim() && busy === null

  return (
    // SP-5: reserve Lucy's lane here too. This surface sits OUTSIDE the (dashboard)
    // route group, so it does not inherit the shell's reserve and would otherwise let
    // the editor run under her — on the hardest-working screen in the product.
    <div
      className="h-screen flex flex-col bg-[#0f1714] text-on-surface overflow-hidden"
      style={{
        paddingRight: "var(--lucy-lane, 0px)",
        paddingBottom: "var(--lucy-lane-bottom, 0px)",
      }}
    >
      {/* Top bar */}
      <header className="h-14 shrink-0 flex items-center justify-between gap-3 px-4 border-b border-[#3a4a40]/30">
        <div className="flex items-center gap-3 min-w-0">
          <button onClick={() => router.push(`/learn/lessons/${lessonId}`)} className="inline-flex items-center gap-1 text-sm text-on-surface-variant hover:text-on-surface transition-colors shrink-0">
            <ArrowLeft className="w-4 h-4" /> <span className="hidden sm:inline">Lesson</span>
          </button>
          <span className="h-5 w-px bg-[#3a4a40]/40 shrink-0" />
          <h1 className="text-sm font-semibold truncate">{lesson.title}</h1>
          {/* One vocabulary everywhere (owner ruling): the ladder's own words,
              from the single label home — never a screen-local synonym. */}
          {quizDone && lessonState && (
            <span className="hidden sm:inline-flex items-center gap-1 text-[10px] uppercase tracking-wider px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-300 shrink-0">
              <CheckCircle2 className="w-3.5 h-3.5" /> {LESSON_STATE_LABELS[lessonState.state]}
            </span>
          )}
          {passed && (
            <span className="hidden md:inline-flex items-center gap-1 text-[10px] uppercase tracking-wider px-2 py-0.5 rounded bg-primary/10 text-primary shrink-0">
              <Sparkles className="w-3.5 h-3.5" /> Challenge passed
            </span>
          )}
        </div>
        <div className="flex items-center gap-2 shrink-0">
          {tab === "challenge" && selected && (
            <>
              <button
                onClick={runCode}
                disabled={!canGrade}
                className="inline-flex items-center gap-1.5 px-2.5 sm:px-4 py-1.5 rounded-lg text-sm font-semibold border border-[#3a4a40]/40 text-on-surface hover:bg-[#233029] disabled:opacity-40 transition-colors"
              >
                {busy === "run" ? <Loader2 className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />} <span className="hidden sm:inline">Run</span>
              </button>
              <button
                onClick={submitCode}
                disabled={!canGrade}
                aria-label="Submit"
                className="inline-flex items-center gap-1.5 px-2.5 sm:px-4 py-1.5 rounded-lg text-sm font-bold bg-primary-container text-on-primary-container hover:bg-primary disabled:opacity-40 transition-all"
              >
                {busy === "submit" ? <Loader2 className="w-4 h-4 animate-spin" /> : <CheckCircle2 className="w-4 h-4" />} <span className="hidden sm:inline">Submit</span>
              </button>
            </>
          )}
          {quizDone && lessonState && (
            <span className="inline-flex items-center gap-1.5 px-2.5 sm:px-4 py-1.5 rounded-lg text-sm font-bold bg-emerald-500/10 text-emerald-300">
              <CheckCircle2 className="w-4 h-4" />
              <span className="hidden sm:inline">{LESSON_STATE_LABELS[lessonState.state]}</span>
            </span>
          )}
        </div>
      </header>

      {/* Tab bar. overflow-x-auto + shrink-0: three labels carrying counts add up
          to ~397px of intrinsic width against a 412px phone, so without this the
          row squashes rather than scrolls. The "optional" chip on Challenge was
          the cheapest width to give back. */}
      <div className="h-11 shrink-0 flex items-center gap-1 px-3 border-b border-[#3a4a40]/30 overflow-x-auto flex-nowrap">
        <TopTab active={tab === "quiz"} onClick={() => setTab("quiz")} icon={<Dumbbell className="w-4 h-4" />}>
          {exerciseCount > 0 ? `Quiz · ${exerciseCount}` : "Quiz"}
        </TopTab>
        <TopTab active={tab === "challenge"} onClick={() => setTab("challenge")} icon={<Terminal className="w-4 h-4" />} muted>
          Challenge <span className="hidden sm:inline text-[10px] uppercase tracking-wider opacity-60">optional</span>
        </TopTab>
        <TopTab active={tab === "about"} onClick={() => setTab("about")} icon={<BookMarked className="w-4 h-4" />}>
          {glossaryCount > 0 ? `Terms · ${glossaryCount}` : "Terms"}
        </TopTab>
      </div>

      {/* Body */}
      <div className="flex-1 min-h-0">
        {/* QUIZ — primary, full-width, comfortable */}
        {tab === "quiz" && (
          <div className="h-full overflow-y-auto">
            {/* Wider than the other tabs' `max-w-3xl`: the split layout has to fit a 20rem
                feedback panel beside the options, and at 3xl the left column collapsed to
                ~376px. The question text is still capped by its own column, so the reading
                measure is unchanged. */}
            <div className="max-w-5xl mx-auto px-6 py-8">
              {exerciseCount > 0 ? (
                <>
                  <div className="mb-6 flex items-end justify-between gap-4 flex-wrap">
                    <div>
                      <h2 className="text-xl font-bold text-on-surface">Practice quiz</h2>
                      <p className="text-sm text-on-surface-variant mt-1">
                        {gradeableIds.size > 0
                          ? quizDone
                            ? "You've completed this lesson. Keep practicing if you like."
                            : `Answer all ${gradeableIds.size} graded ${gradeableIds.size === 1 ? "question" : "questions"} to complete the lesson.`
                          : "Work through these to reinforce the lesson."}
                      </p>
                    </div>
                    {gradeableIds.size > 0 && (
                      <div className="flex items-center gap-2 shrink-0">
                        <div className="h-1.5 w-32 rounded-full bg-[#233029] overflow-hidden">
                          <div className="h-full bg-primary transition-all duration-300" style={{ width: `${(answeredCount / gradeableIds.size) * 100}%` }} />
                        </div>
                        <span className="text-xs font-mono text-on-surface-variant tabular-nums">{answeredCount}/{gradeableIds.size}</span>
                      </div>
                    )}
                  </div>
                  {/* Say WHY the list is shorter. A silently-shrinking question count reads
                      as missing content; one line turns it into a courtesy. */}
                  {/* Said once, on the way in — the count it explains ("of 8") is on
                      every question, but repeating the explanation there is noise. */}
                  {hiddenCheckpointCount > 0 && cursor === 0 && (
                    <p className="text-xs text-on-surface-variant/80 mb-3">
                      {hiddenCheckpointCount === 1
                        ? "1 question you already answered at the lesson checkpoint is not repeated here."
                        : `${hiddenCheckpointCount} questions you already answered at the lesson checkpoint are not repeated here.`}
                    </p>
                  )}

                  {/* D22 — ONE QUESTION PER SCREEN.
                      The position label sits OUTSIDE the card, exactly as the
                      Checkpoint Overlay puts "Quick Check · 1 of 2" outside its own
                      ExerciseItem — the same pairing, on an owner-approved surface.
                      Deliberately NOT wrapped in <FocusLayer>: that primitive dims and
                      blurs a page you stepped out of, and this workspace IS the page
                      (its own h-screen shell, header and tabs). There is nothing behind
                      it to preserve, and portalling it would hide the workspace's own
                      chrome. What is reused is FinishLayer's cursor/advance shape. */}
                  {!atEnd && current && (
                    <>
                      {/* D24 — Lucy stays reachable DURING the quiz, not only after a miss.
                          Her only entry point here used to appear after a wrong RECORDED
                          attempt; a learner stuck BEFORE answering had nowhere to go, which
                          is exactly when they guess — poisoning the evidence the quiz exists
                          to collect.

                          Deliberately a quiet LINK beside the position label, not a button:
                          the primary action on this screen is answering. `&from=practice`
                          reuses D10's return path, so "Return to practice" brings them back
                          here, and their attempt is already saved server-side either way. */}
                      <div className="flex items-center justify-between gap-3 mb-2">
                        <p className="text-[10px] font-bold uppercase tracking-widest text-primary/80 tabular-nums">
                          {QUIZ_NAV.position(cursor + 1, practiceExercises.length)}
                        </p>
                        <Link
                          href={`/chat?lesson_id=${lessonId}&from=practice`}
                          title={LUCY_QUIZ.stuckHint}
                          className="shrink-0 inline-flex items-center gap-1.5 text-xs text-on-surface-variant hover:text-primary transition-colors"
                        >
                          <LucyFace size="xs" /> {LUCY_QUIZ.stuck}
                        </Link>
                      </div>
                      {/* The key carries `priorsReady`: ExerciseItem hydrates in its
                          useState initialisers (mount-only), so it must remount once
                          the learner's prior attempts land. `ex.id` also makes the
                          remount-per-question explicit rather than incidental. */}
                      <ExerciseItem
                        key={`${current.id}-${priorsReady}`}
                        ex={current}
                        index={cursor + 1}
                        lessonId={lessonId}
                        onRecorded={handleRecorded}
                        variant="modal"
                        prior={priors[current.id] ?? null}
                        // One moment, one teacher: while the finish layer is
                        // walking the learner through these questions, the card
                        // behind it must not teach the same thing at the same time.
                        teachingSuppressed={finishOpen}
                        askLucyReturn="&from=practice"
                        // One card on screen — the list cascade would just read as lag.
                        stagger={false}
                        // Feedback goes to a reserved right panel (bottom sheet below `lg`)
                        // so answering never pushes the question or the Next control down.
                        layout="split"
                      />

                      {/* Movement. Both controls are min-h-11 and stay on one row at
                          375px: two labels + two icons is well inside the width. */}
                      <div className="mt-5 flex items-center gap-3">
                        <button
                          onClick={goPrev}
                          disabled={cursor === 0}
                          // The label is hidden below `sm`, which leaves an ICON-ONLY button
                          // with no accessible name on exactly the width this item exists for.
                          // Found by the 375px browser pass, not by the build. (The Challenge
                          // toolbar's Submit already does this — same reason.)
                          aria-label={QUIZ_NAV.prev}
                          className="inline-flex items-center justify-center gap-2 min-h-11 px-4 rounded-xl border border-[#3a4a40]/30 text-sm font-semibold text-on-surface hover:border-primary/40 hover:bg-[#1d2a23] disabled:opacity-30 disabled:hover:border-[#3a4a40]/30 disabled:hover:bg-transparent transition-colors"
                        >
                          <ArrowLeft className="w-4 h-4" />
                          <span className="hidden sm:inline">{QUIZ_NAV.prev}</span>
                        </button>
                        <button
                          onClick={goNext}
                          className="flex-1 inline-flex items-center justify-center gap-2 min-h-11 px-4 rounded-xl bg-primary-container text-on-primary-container text-sm font-bold hover:bg-primary transition-colors"
                        >
                          {cursor === lastIndex ? QUIZ_NAV.last : QUIZ_NAV.next}
                          <ChevronRight className="w-4 h-4" />
                        </button>
                      </div>
                    </>
                  )}

                  {/* END PANEL — where the final Next lands. It is also the only
                      place the pre-existing review chip and the where-to-next block
                      belong now that the question list is no longer one long page. */}
                  {atEnd && (
                    <div className="animate-fade">
                      {/* Only when there is something to go back TO: a lesson whose
                          every question was already answered at the checkpoint has an
                          empty practice list, and `lastIndex` is -1 there. */}
                      {practiceExercises.length > 0 && (
                        <button
                          onClick={() => goTo(lastIndex)}
                          className="inline-flex items-center gap-1.5 text-sm font-semibold text-primary/90 hover:text-primary transition-colors"
                        >
                          <ArrowLeft className="w-4 h-4" /> {QUIZ_NAV.backToQuestions}
                        </button>
                      )}
                      {unansweredCount > 0 && (
                        <p className="mt-3 text-sm text-on-surface-variant">
                          {QUIZ_NAV.unanswered(unansweredCount)}
                        </p>
                      )}
                    </div>
                  )}

                  {/* The Step-1 stopgap review box is GONE (2D/D5): a checkbox that
                      claimed "I reviewed my mistakes" has been replaced by actually
                      walking them inside the finish moment. Reopening the walk stays
                      possible while the ladder holds at quiz_done. */}
                  {atEnd && reviewPending && wrongForReview.length > 0 && (
                    <div className="mt-6 flex flex-wrap items-center gap-3 rounded-xl border border-amber-500/20 bg-amber-500/5 px-4 py-3">
                      <span className="text-xs text-on-surface-variant flex-1 min-w-[12rem]">
                        {QUIZ_REVIEW.note(wrongForReview.length)}
                      </span>
                      <button
                        onClick={() => setFinishOpen(true)}
                        className="shrink-0 px-3.5 py-2 rounded-lg bg-primary-container text-on-primary-container font-bold text-xs hover:bg-primary transition-colors"
                      >
                        {QUIZ_REVIEW.cta}
                      </button>
                    </div>
                  )}

                  {/* Where to go after the last question. Previously the list just
                      stopped — no way onward, and this workspace has no app nav of
                      its own, so the only exit was an unlabelled arrow in the
                      header. D22: it now belongs to the end panel, so the exits stop
                      competing with the question the learner is actually on. */}
                  {atEnd && (
                  <div className="mt-8 border-t border-[#3a4a40]/20 pt-6 space-y-3">
                    <button
                      onClick={() => router.push(`/learn/lessons/${lessonId}`)}
                      className="w-full inline-flex items-center justify-center gap-2 min-h-11 px-4 rounded-xl border border-[#3a4a40]/30 text-sm font-semibold text-on-surface hover:border-primary/40 hover:bg-[#1d2a23] transition-colors"
                    >
                      <ArrowLeft className="w-4 h-4" /> Back to the lesson
                    </button>

                    {(prevChapter || nextChapter) && (
                      <div className="flex items-stretch gap-3">
                        {prevChapter ? (
                          <button
                            onClick={() => router.push(`/learn/lessons/${prevChapter.id}`)}
                            className="flex-1 min-w-0 text-left px-4 py-3 rounded-xl border border-[#3a4a40]/30 hover:bg-[#1d2a23] transition-colors"
                          >
                            <p className="text-[10px] uppercase tracking-wider text-on-surface-variant/70">← Previous</p>
                            <p className="text-sm font-semibold text-on-surface truncate mt-0.5">{prevChapter.title}</p>
                          </button>
                        ) : (
                          <div className="flex-1" />
                        )}
                        {nextChapter && (
                          <button
                            onClick={() => router.push(`/learn/lessons/${nextChapter.id}`)}
                            className="flex-1 min-w-0 text-right px-4 py-3 rounded-xl border border-[#3a4a40]/30 hover:bg-[#1d2a23] transition-colors"
                          >
                            <p className="text-[10px] uppercase tracking-wider text-on-surface-variant/70">Next →</p>
                            <p className="text-sm font-semibold text-on-surface truncate mt-0.5">{nextChapter.title}</p>
                          </button>
                        )}
                      </div>
                    )}
                  </div>
                  )}
                </>
              ) : (
                <EmptyState icon={<Dumbbell className="w-9 h-9" />} title="No quiz for this lesson" hint="This lesson has no practice questions. Try the Challenge tab instead." />
              )}
            </div>
          </div>
        )}

        {/* CHALLENGE — question list first; picking one opens the LeetCode-style split */}
        {tab === "challenge" && !selected && (
          <div className="h-full overflow-y-auto">
            <div className="max-w-3xl mx-auto px-6 py-8">
              <div className="mb-6">
                <h2 className="text-xl font-bold text-on-surface">Coding challenges</h2>
                <p className="text-sm text-on-surface-variant mt-1">
                  AI-generated from this chapter — pick a question to open the editor.
                </p>
              </div>
              {questionsLoading ? (
                <div className="min-h-[40vh] flex flex-col items-center justify-center text-on-surface-variant">
                  <Loader2 className="w-6 h-6 animate-spin text-primary mb-3" />
                  <p className="text-xs">Preparing challenge questions…</p>
                </div>
              ) : questionsError ? (
                <div className="min-h-[40vh] flex flex-col items-center justify-center text-center gap-4 px-6">
                  <XCircle className="w-8 h-8 text-amber-300/70" />
                  <p className="text-sm text-on-surface-variant max-w-md leading-relaxed">{questionsError}</p>
                  <button
                    onClick={fetchQuestions}
                    className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl text-sm font-bold border border-primary/40 text-primary hover:bg-primary/10 transition-colors"
                  >
                    <RotateCcw className="w-4 h-4" /> Try again
                  </button>
                </div>
              ) : questions && questions.length > 0 ? (
                <div className="space-y-3">
                  {questions.map((q, i) => (
                    <button
                      key={q.id}
                      onClick={() => openQuestion(q)}
                      style={{ animationDelay: `${i * 60}ms` }}
                      className="w-full text-left animate-rise bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-4 hover:border-primary/40 hover:bg-[#1c2822] transition-colors group"
                    >
                      <div className="flex items-center gap-4">
                        {q.solved ? (
                          <span title="Solved" className="shrink-0 w-7 h-7 rounded-full bg-emerald-500/15 grid place-items-center">
                            <CheckCircle2 className="w-4 h-4 text-emerald-300" />
                          </span>
                        ) : (
                          <span className="shrink-0 w-7 h-7 rounded-full bg-primary/10 text-primary text-xs font-bold grid place-items-center">{i + 1}</span>
                        )}
                        <div className="flex-1 min-w-0">
                          <div className="flex flex-wrap items-center gap-2">
                            <span className="text-sm font-semibold text-on-surface">{q.title}</span>
                            <DifficultyPill difficulty={q.difficulty} />
                            {q.topics.map((t) => (
                              <span key={t} className="text-[10px] px-2 py-0.5 rounded-full bg-[#233029] text-on-surface-variant">{t}</span>
                            ))}
                          </div>
                          {q.blurb && <p className="text-xs text-on-surface-variant mt-1.5 leading-relaxed">{q.blurb}</p>}
                          {q.attempts > 0 && (
                            <p className="text-[10px] font-mono text-on-surface-variant/50 mt-1.5">
                              {q.solved ? "Solved" : "Attempted"} · {q.attempts} {q.attempts === 1 ? "attempt" : "attempts"}
                            </p>
                          )}
                        </div>
                        <ChevronRight className="w-4 h-4 shrink-0 text-on-surface-variant/40 group-hover:text-primary group-hover:translate-x-0.5 transition-all" />
                      </div>
                    </button>
                  ))}
                </div>
              ) : (
                <EmptyState icon={<Terminal className="w-9 h-9" />} title="No coding challenges" hint="No challenge questions for this lesson yet — head back to the Quiz tab." />
              )}
            </div>
          </div>
        )}

        {tab === "challenge" && selected && (
          <div ref={containerRef} className="h-full flex flex-col lg:flex-row min-h-0 animate-fade">
            {/* Mobile pane switcher: stacked layout below `lg` swaps Problem/Code instead of a side-by-side split */}
            <div className="lg:hidden h-10 shrink-0 flex items-center gap-1 px-2 border-b border-[#3a4a40]/20">
              <button
                onClick={backToQuestions}
                className="inline-flex items-center gap-1 px-2 py-1 rounded-lg text-xs font-semibold text-on-surface-variant hover:text-on-surface hover:bg-[#18221d] transition-colors"
              >
                <ArrowLeft className="w-3.5 h-3.5" />
              </button>
              <span className="h-4 w-px bg-[#3a4a40]/40 mx-1" />
              <PaneTab small active={mobilePane === "problem"} onClick={() => setMobilePane("problem")} icon={<FileText className="w-3.5 h-3.5" />}>Problem</PaneTab>
              <PaneTab small active={mobilePane === "editor"} onClick={() => setMobilePane("editor")} icon={<Terminal className="w-3.5 h-3.5" />}>Code</PaneTab>
            </div>

            {/* LEFT: problem statement (Description / Solution sub-tabs) */}
            <div
              className={`${mobilePane === "problem" ? "flex" : "hidden"} lg:flex flex-1 lg:flex-none flex-col min-h-0 border-r-0 lg:border-r border-[#3a4a40]/30 w-full lg:w-auto lg:shrink-0`}
              style={isDesktop ? { width: `${leftWidth}%` } : undefined}
            >
              <div className="hidden lg:flex h-10 shrink-0 items-center gap-1 px-2 border-b border-[#3a4a40]/20">
                <button
                  onClick={backToQuestions}
                  className="inline-flex items-center gap-1 px-2 py-1 rounded-lg text-xs font-semibold text-on-surface-variant hover:text-on-surface hover:bg-[#18221d] transition-colors"
                >
                  <ArrowLeft className="w-3.5 h-3.5" /> Questions
                </button>
                <span className="h-4 w-px bg-[#3a4a40]/40 mx-1" />
                <PaneTab small active={challengeTab === "description"} onClick={() => setChallengeTab("description")} icon={<FileText className="w-3.5 h-3.5" />}>Description</PaneTab>
                <PaneTab small active={challengeTab === "solution"} onClick={() => setChallengeTab("solution")} icon={<BookOpen className="w-3.5 h-3.5" />}>Solution</PaneTab>
              </div>
              <div className="lg:hidden h-10 shrink-0 flex items-center gap-1 px-2 border-b border-[#3a4a40]/20">
                <PaneTab small active={challengeTab === "description"} onClick={() => setChallengeTab("description")} icon={<FileText className="w-3.5 h-3.5" />}>Description</PaneTab>
                <PaneTab small active={challengeTab === "solution"} onClick={() => setChallengeTab("solution")} icon={<BookOpen className="w-3.5 h-3.5" />}>Solution</PaneTab>
              </div>
              <div key={challengeTab} className="flex-1 min-h-0 overflow-y-auto p-6 animate-fade">
                {challengeLoading ? (
                  <div className="h-full flex flex-col items-center justify-center text-on-surface-variant">
                    <Loader2 className="w-6 h-6 animate-spin text-primary mb-3" />
                    <p className="text-xs">Generating “{selected.title}”…</p>
                    <p className="text-[10px] text-on-surface-variant/50 mt-1">First open generates the problem; it's saved for everyone after that.</p>
                  </div>
                ) : !challenge ? (
                  <div className="h-full flex flex-col items-center justify-center text-center gap-4 px-6">
                    <XCircle className="w-8 h-8 text-amber-300/70" />
                    <p className="text-sm text-on-surface-variant max-w-xs leading-relaxed">
                      {challengeError || "Couldn't generate this challenge."}
                    </p>
                    <button
                      onClick={() => openQuestion(selected)}
                      className="inline-flex items-center gap-2 px-4 py-2 rounded-xl text-sm font-bold border border-primary/40 text-primary hover:bg-primary/10 transition-colors"
                    >
                      <RotateCcw className="w-4 h-4" /> Try again
                    </button>
                  </div>
                ) : challengeTab === "description" ? (
                  <ChallengeDescription challenge={challenge} />
                ) : (
                  <ChallengeSolution challenge={challenge} />
                )}
              </div>
            </div>

            {/* Drag handle (desktop split only) */}
            <div
              onMouseDown={() => {
                draggingRef.current = true
                document.body.style.cursor = "col-resize"
                document.body.style.userSelect = "none"
              }}
              className="hidden lg:block w-1.5 shrink-0 cursor-col-resize bg-[#3a4a40]/20 hover:bg-primary/40 active:bg-primary/60 transition-colors"
              title="Drag to resize"
            />

            {/* RIGHT: editor + AI verdict */}
            <div className={`${mobilePane === "editor" ? "flex" : "hidden"} lg:flex flex-1 min-w-0 flex-col min-h-0`}>
              <div className="h-11 shrink-0 flex items-center justify-between px-3 border-b border-[#3a4a40]/20">
                <span className="text-xs font-mono text-on-surface-variant flex items-center gap-1.5"><Terminal className="w-3.5 h-3.5 text-primary" /> Python</span>
                <button onClick={() => setCode(challenge?.starting_code || "")} disabled={!challenge} className="inline-flex items-center gap-1 text-xs text-on-surface-variant hover:text-on-surface disabled:opacity-40 transition-colors">
                  <RotateCcw className="w-3.5 h-3.5" /> Reset
                </button>
              </div>

              <div className="flex-1 min-h-0">
                <CodeEditor value={code} onChange={setCode} language="python" />
              </div>

              {/* Bottom panel: real run output / AI verdict / attempt history.
                  Shorter on mobile (h-44) than desktop (sm:h-60) — at the
                  full 240px desktop height, this panel alone would eat most
                  of a phone's vertical space and leave Monaco just a handful
                  of visible lines. */}
              <div className={`shrink-0 border-t border-[#3a4a40]/30 flex flex-col ${bottomOpen ? "h-44 sm:h-60" : "h-10"}`}>
                <div className="h-10 shrink-0 flex items-center justify-between px-3 border-b border-[#3a4a40]/20">
                  <div className="flex items-center gap-1">
                    <PaneTab small active={bottomTab === "output"} onClick={() => { setBottomTab("output"); setBottomOpen(true) }} icon={<Terminal className="w-3.5 h-3.5" />}>Output</PaneTab>
                    <PaneTab small active={bottomTab === "result"} onClick={() => { setBottomTab("result"); setBottomOpen(true) }} icon={<Sparkles className="w-3.5 h-3.5" />}>AI Result</PaneTab>
                    <PaneTab small active={bottomTab === "attempts"} onClick={() => { setBottomTab("attempts"); setBottomOpen(true) }} icon={<History className="w-3.5 h-3.5" />}>Attempts</PaneTab>
                  </div>
                  <button onClick={() => setBottomOpen((v) => !v)} className="text-xs text-on-surface-variant hover:text-on-surface transition-colors">
                    {bottomOpen ? "Hide" : "Show"}
                  </button>
                </div>

                {bottomOpen && (
                  <div className="flex-1 min-h-0 overflow-y-auto p-4 text-sm">
                    {bottomTab === "output" && (
                      busy === "run" ? (
                        <div className="flex items-center gap-2 text-on-surface-variant"><Loader2 className="w-4 h-4 animate-spin text-primary" /> Running your code in the sandbox…</div>
                      ) : runResult ? (
                        <div className="space-y-3">
                          {runResult.error ? (
                            <p className="text-xs text-amber-200 leading-relaxed">{runResult.error}</p>
                          ) : (
                            <>
                              <div className={`inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider px-2.5 py-1 rounded ${runResult.ok ? "bg-emerald-500/10 text-emerald-300" : "bg-rose-500/10 text-rose-300"}`}>
                                {runResult.ok ? <CheckCircle2 className="w-4 h-4" /> : <XCircle className="w-4 h-4" />} Exit code {runResult.exit_code}
                              </div>
                              {runResult.stdout && (
                                <div>
                                  <p className="text-[10px] uppercase tracking-wider font-mono text-on-surface-variant/60 mb-1">stdout</p>
                                  <pre className="bg-[#18221d] border border-[#3a4a40]/30 rounded-lg p-3 text-xs font-mono text-on-surface-variant overflow-x-auto whitespace-pre-wrap">{runResult.stdout}</pre>
                                </div>
                              )}
                              {runResult.stderr && (
                                <div>
                                  {/* Mentor Loop — "Lucy notices": a failed run is a real
                                      boundary, and her one line points at the WORK (the
                                      error, the hint ladder), never at the learner. */}
                                  <p className="flex items-start gap-1.5 text-sm text-primary/90 mb-2">
                                    <LucyFace size="xs" className="mt-0.5" />
                                    <span>{failedRuns >= 2 ? LUCY_EDITOR.runFailedAgain : LUCY_EDITOR.runFailedFirst}</span>
                                  </p>
                                  <p className="text-[10px] uppercase tracking-wider font-mono text-rose-300/70 mb-1">stderr</p>
                                  <pre className="bg-[#18221d] border border-rose-500/20 rounded-lg p-3 text-xs font-mono text-rose-200/90 overflow-x-auto whitespace-pre-wrap">{runResult.stderr}</pre>
                                </div>
                              )}
                              {!runResult.stdout && !runResult.stderr && (
                                <p className="text-xs text-on-surface-variant">No output — add <code className="font-mono bg-[#233029] px-1 rounded">print(...)</code> calls to test your function against the examples.</p>
                              )}
                            </>
                          )}
                        </div>
                      ) : (
                        <p className="text-xs text-on-surface-variant leading-relaxed">
                          <span className="text-primary font-semibold">Run</span> executes your code for real in an isolated sandbox — add <code className="font-mono bg-[#233029] px-1 rounded">print(...)</code> calls to test your function against the examples. <span className="text-primary font-semibold">Submit</span> sends it to the AI grader for the full verdict.
                        </p>
                      )
                    )}
                    {bottomTab === "result" && (
                      busy === "submit" ? (
                        <div className="flex items-center gap-2 text-on-surface-variant"><Loader2 className="w-4 h-4 animate-spin text-primary" /> AI grader reviewing your code…</div>
                      ) : result ? (
                        <div className="space-y-3">
                          {/* S2-8: WHAT (the judge's verdict, untouched) … */}
                          <div className={`inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider px-2.5 py-1 rounded ${result.passed ? "bg-emerald-500/10 text-emerald-300" : "bg-amber-500/10 text-amber-200"}`}>
                            {result.passed ? <CheckCircle2 className="w-4 h-4" /> : <XCircle className="w-4 h-4" />} {result.passed ? "Accepted" : "Needs work"}
                          </div>
                          {/* … WHY (Lucy: the evidence meaning — deterministic, Article III:
                              the judge is never re-run) … */}
                          <p className="flex items-start gap-2 text-sm text-primary/90 bg-primary/5 border border-primary/15 rounded-lg px-3 py-2">
                            {/* Lucy speaks this line — her face, not a sparkle (Move 1). */}
                            <LucyFace size="xs" className="mt-0.5" />
                            <span>{verdictWhy(result.passed, lucySkillName)}</span>
                          </p>
                          {result.scores && <ScoreBars scores={result.scores} />}
                          {/* Lucy marks the capability change — language `stating` (the
                              evidence) plus body `referring` (she looks at the work that
                              shows it). No elated posture: the body never mirrors valence
                              (composition rule 4). Renders nothing unless something true
                              and non-trivial changed. */}
                          {result.passed && celebration && <LucyCelebration facts={celebration} />}
                          <div className="text-on-surface-variant text-sm"><Markdown>{result.feedback}</Markdown></div>
                          {/* … NEXT (one composed action). */}
                          <p className="text-xs text-on-surface-variant">{verdictNext(result.passed, Boolean(neighbors.next))}</p>
                        </div>
                      ) : (
                        <p className="text-xs text-on-surface-variant">Submit your code to see the AI grader's verdict — correctness, complexity, and style, scored like a real debrief.</p>
                      )
                    )}
                    {bottomTab === "attempts" && (
                      attemptsLoading ? (
                        <div className="flex items-center gap-2 text-on-surface-variant"><Loader2 className="w-4 h-4 animate-spin text-primary" /> Loading your attempts…</div>
                      ) : attempts && attempts.length > 0 ? (
                        <ul className="space-y-2">
                          {attempts.map((a) => (
                            <li key={a.id} className="bg-[#18221d] border border-[#3a4a40]/20 rounded-lg p-3">
                              <div className="flex items-center justify-between gap-2 mb-1.5">
                                <div className="flex items-center gap-2">
                                  <span className={`inline-flex items-center gap-1 text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded ${a.passed ? "bg-emerald-500/10 text-emerald-300" : "bg-amber-500/10 text-amber-200"}`}>
                                    {a.passed ? <CheckCircle2 className="w-3 h-3" /> : <XCircle className="w-3 h-3" />} {a.passed ? "Passed" : "Failed"}
                                  </span>
                                  <span className="text-[10px] uppercase tracking-wider text-on-surface-variant/50 font-mono">{a.is_submit ? "Submit" : "Run"}</span>
                                </div>
                                <span className="text-[10px] font-mono text-on-surface-variant/50">{new Date(a.created_at + "Z").toLocaleString()}</span>
                              </div>
                              {a.scores && (
                                <p className="text-[10px] font-mono text-on-surface-variant/60 mb-1">
                                  correctness {a.scores.correctness} · complexity {a.scores.complexity} · style {a.scores.style}
                                </p>
                              )}
                              <p className="text-xs text-on-surface-variant leading-relaxed line-clamp-2">{a.feedback}</p>
                            </li>
                          ))}
                        </ul>
                      ) : (
                        <p className="text-xs text-on-surface-variant">No attempts yet — Submit your solution and your history will show up here.</p>
                      )
                    )}
                  </div>
                )}
              </div>
            </div>
          </div>
        )}

        {/* TERMS — the lesson's glossary, with provenance underneath.
            This tab used to be "About": a citation list the lesson viewer already
            shows, degrading to a static "AI-generated" card for any lesson with
            no dataset — i.e. nothing, most of the time. The glossary was being
            fetched with the lesson and never rendered here, and it's what you
            actually reach for mid-quiz when a term slips. Sources stay, demoted
            below, since that's the one thing this tab did do. */}
        {tab === "about" && (
          <div className="h-full overflow-y-auto">
            <div className="max-w-3xl mx-auto px-4 sm:px-6 py-8">
              {glossaryCount > 0 ? (
                <>
                  <h2 className="text-xl font-bold text-on-surface mb-1">Key terms</h2>
                  <p className="text-sm text-on-surface-variant mb-6">
                    The vocabulary this lesson introduces — here so you don&apos;t have to leave the quiz to look one up.
                  </p>
                  <dl className="space-y-3">
                    {lesson.glossary.map((g) => (
                      <div key={g.term} className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-4">
                        <dt className="font-bold text-on-surface">{g.term}</dt>
                        <dd className="text-sm text-on-surface-variant mt-1">{g.definition}</dd>
                      </div>
                    ))}
                  </dl>
                </>
              ) : (
                <EmptyState
                  icon={<BookMarked className="w-9 h-9" />}
                  title="No key terms"
                  hint="This lesson didn't define any glossary terms. Anything unfamiliar? Ask Lucy from the lesson page."
                />
              )}

              {visibleCitations.length > 0 && (
                <div className="mt-10">
                  <h2 className="text-sm font-bold text-on-surface mb-1">Sources</h2>
                  <p className="text-xs text-on-surface-variant mb-4">This lesson was grounded in the following dataset passages.</p>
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
                      <ol className="space-y-3">
                        {visibleCitations.map((c, i) => <SourceItem key={c.id} c={c} index={i + 1} />)}
                      </ol>
                      <button
                        onClick={() => setSourcesExpanded(false)}
                        className="mt-2 text-xs text-on-surface-variant hover:text-primary transition-colors"
                      >
                        Show less
                      </button>
                    </>
                  )}
                </div>
              )}
            </div>
          </div>
        )}
      </div>

      {/* Step 2D — the finish moment. Fires on the ladder crossing into quiz_done;
          re-openable from the review chip while the ladder still holds there. ONE
          next step (D6): code it if a challenge is waiting, else the next lesson,
          else back to the lesson. */}
      {finishOpen && lessonState && (
        <FinishLayer
          open
          onClose={() => setFinishOpen(false)}
          lessonId={lessonId}
          correct={correctCount}
          total={gradeableIds.size}
          improved={improved}
          wrong={wrongForReview}
          onReviewComplete={() =>
            progressService.quizReviewComplete(lessonId).then(applyLessonState).catch(() => {})
          }
          next={finishNext}
        />
      )}
    </div>
  )
}

function TopTab({
  active,
  onClick,
  icon,
  children,
  muted,
}: {
  active: boolean
  onClick: () => void
  icon: React.ReactNode
  children: React.ReactNode
  muted?: boolean
}) {
  return (
    <button
      onClick={onClick}
      className={`inline-flex items-center gap-1.5 rounded-lg font-semibold px-3.5 py-1.5 text-sm transition-colors ${
        active
          ? "bg-[#233029] text-on-surface"
          : `${muted ? "text-on-surface-variant/70" : "text-on-surface-variant"} hover:text-on-surface hover:bg-[#18221d]`
      }`}
    >
      {icon}
      <span className="inline-flex items-center gap-1.5">{children}</span>
    </button>
  )
}

function PaneTab({
  active,
  onClick,
  icon,
  children,
  small,
}: {
  active: boolean
  onClick: () => void
  icon: React.ReactNode
  children: React.ReactNode
  small?: boolean
}) {
  return (
    <button
      onClick={onClick}
      className={`inline-flex items-center gap-1.5 rounded-lg font-semibold transition-colors ${small ? "px-2.5 py-1 text-xs" : "px-3 py-1.5 text-sm"} ${
        active ? "bg-[#233029] text-on-surface" : "text-on-surface-variant hover:text-on-surface hover:bg-[#18221d]"
      }`}
    >
      {icon}
      {children}
    </button>
  )
}

function EmptyState({ icon, title, hint }: { icon: React.ReactNode; title: string; hint: string }) {
  return (
    <div className="h-full min-h-[50vh] flex flex-col items-center justify-center text-center text-on-surface-variant py-12">
      <div className="opacity-40 mb-3">{icon}</div>
      <h4 className="font-bold text-on-surface mb-1">{title}</h4>
      <p className="text-xs max-w-xs">{hint}</p>
    </div>
  )
}

function ScoreBars({ scores }: { scores: GradeScores }) {
  const rows: Array<[string, number]> = [
    ["Correctness", scores.correctness],
    ["Complexity", scores.complexity],
    ["Style", scores.style],
  ]
  return (
    <div className="max-w-xs space-y-1.5">
      {rows.map(([label, val]) => (
        <div key={label}>
          <div className="flex justify-between text-[10px] font-mono text-on-surface-variant/60 mb-0.5">
            <span>{label}</span>
            <span className="text-primary tabular-nums">{val}/100</span>
          </div>
          <div className="h-1 bg-[#233029] rounded-full overflow-hidden">
            <div
              className={`h-full rounded-full transition-all duration-500 ${val >= 70 ? "bg-primary/70" : "bg-amber-400/60"}`}
              style={{ width: `${val}%` }}
            />
          </div>
        </div>
      ))}
    </div>
  )
}

function DifficultyPill({ difficulty }: { difficulty: string }) {
  const styles: Record<string, string> = {
    Easy: "bg-emerald-500/10 text-emerald-300",
    Medium: "bg-amber-500/10 text-amber-300",
    Hard: "bg-rose-500/10 text-rose-300",
  }
  return (
    <span className={`text-[11px] font-bold px-2.5 py-0.5 rounded-full ${styles[difficulty] || "bg-[#233029] text-on-surface-variant"}`}>
      {difficulty}
    </span>
  )
}

function ExampleBlock({ ex, index }: { ex: ChallengeExample; index: number }) {
  return (
    <div>
      <p className="text-sm font-bold text-on-surface mb-1.5">Example {index}:</p>
      <div className="border-l-2 border-[#3a4a40]/50 pl-4 py-1 space-y-1.5 text-[13px]">
        <p className="font-mono"><span className="font-bold text-on-surface">Input: </span><span className="text-on-surface-variant break-words">{ex.input}</span></p>
        <p className="font-mono"><span className="font-bold text-on-surface">Output: </span><span className="text-on-surface-variant break-words">{ex.output}</span></p>
        {ex.explanation && (
          <p><span className="font-bold text-on-surface">Explanation: </span><span className="text-on-surface-variant">{ex.explanation}</span></p>
        )}
      </div>
    </div>
  )
}

function HintRow({ hint, index }: { hint: string; index: number }) {
  const [open, setOpen] = useState(false)
  return (
    <div className="rounded-lg border border-[#3a4a40]/20 overflow-hidden bg-[#18221d]/40">
      <button
        onClick={() => setOpen((v) => !v)}
        className="w-full flex items-center justify-between gap-2 px-3 py-2 text-left hover:bg-[#18221d] transition-colors"
      >
        <span className="inline-flex items-center gap-2 text-sm font-semibold text-on-surface">
          <Lightbulb className="w-4 h-4 text-amber-300" /> Hint {index}
        </span>
        <ChevronDown className={`w-4 h-4 text-on-surface-variant transition-transform ${open ? "rotate-180" : ""}`} />
      </button>
      {open && <p className="px-3 pb-3 text-sm text-on-surface-variant leading-relaxed">{hint}</p>}
    </div>
  )
}

function ChallengeDescription({ challenge }: { challenge: CodingChallenge }) {
  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-2xl font-bold text-on-surface">{challenge.title}</h2>
        <div className="mt-2.5 flex flex-wrap items-center gap-2">
          <DifficultyPill difficulty={challenge.difficulty} />
          {challenge.topics.map((t) => (
            <span key={t} className="text-[11px] px-2 py-0.5 rounded-full bg-[#233029] text-on-surface-variant">{t}</span>
          ))}
        </div>
      </div>

      <div className="text-sm leading-relaxed"><Markdown>{challenge.description}</Markdown></div>

      {challenge.examples.length > 0 && (
        <div className="space-y-4">
          {challenge.examples.map((ex, i) => <ExampleBlock key={i} ex={ex} index={i + 1} />)}
        </div>
      )}

      {challenge.constraints.length > 0 && (
        <div>
          <h3 className="text-sm font-bold text-on-surface mb-2">Constraints</h3>
          <ul className="space-y-1.5">
            {challenge.constraints.map((c, i) => (
              <li key={i} className="flex gap-2 items-start text-sm">
                <span className="text-primary mt-1.5 text-[8px]">●</span>
                <code className="font-mono text-xs bg-[#233029] px-1.5 py-0.5 rounded text-on-surface break-words">{c}</code>
              </li>
            ))}
          </ul>
        </div>
      )}

      {challenge.hints.length > 0 && (
        <div className="space-y-2 border-t border-[#3a4a40]/20 pt-4">
          {challenge.hints.map((h, i) => <HintRow key={i} hint={h} index={i + 1} />)}
        </div>
      )}

      {challenge.follow_up && (
        <div className="border-t border-[#3a4a40]/20 pt-4">
          <p className="text-sm">
            <span className="font-bold text-on-surface">Follow-up: </span>
            <span className="text-on-surface-variant">{challenge.follow_up}</span>
          </p>
        </div>
      )}
    </div>
  )
}

function ChallengeSolution({ challenge }: { challenge: CodingChallenge }) {
  return (
    <div className="space-y-5">
      <div className="flex items-center gap-2">
        <Sparkles className="w-4 h-4 text-primary" />
        <h2 className="text-lg font-bold text-on-surface">Approach</h2>
      </div>

      {challenge.hints.length > 0 ? (
        <ol className="space-y-3">
          {challenge.hints.map((h, i) => (
            <li key={i} className="flex gap-3">
              <span className="shrink-0 w-6 h-6 rounded-full bg-primary/10 text-primary text-xs font-bold grid place-items-center">{i + 1}</span>
              <p className="text-sm text-on-surface-variant leading-relaxed">{h}</p>
            </li>
          ))}
        </ol>
      ) : (
        <p className="text-sm text-on-surface-variant leading-relaxed">
          Work through the problem yourself, then hit <span className="text-on-surface font-semibold">Submit</span> — the AI grader reviews your solution for correctness, complexity, and Python style.
        </p>
      )}

      <div>
        <p className="text-[10px] uppercase tracking-wider font-mono text-on-surface-variant/60 mb-1">Starter scaffold</p>
        <pre className="bg-[#18221d] border border-[#3a4a40]/30 rounded-lg p-3 text-xs font-mono text-on-surface-variant overflow-x-auto whitespace-pre">{challenge.starting_code}</pre>
      </div>

      <div className="rounded-xl border border-primary/20 bg-primary/5 p-4 text-sm text-on-surface-variant leading-relaxed">
        💡 There&apos;s no fixed reference solution for this challenge — submit your attempt and the AI grader gives you a full, personalised review in the <span className="text-primary font-semibold">AI Result</span> panel.
      </div>
    </div>
  )
}

function SourceItem({ c, index }: { c: Citation; index: number }) {
  const relevance = c.method === "vector" && typeof c.score === "number" ? Math.round(c.score * 100) : null
  return (
    <li className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-4">
      <div className="flex items-center justify-between gap-2 mb-2">
        <div className="flex items-center gap-2 min-w-0">
          <span className="shrink-0 w-5 h-5 rounded-full bg-primary/10 text-primary text-[11px] font-bold grid place-items-center">{index}</span>
          <span className="text-sm font-medium text-on-surface truncate">{c.source_name || "Source"}</span>
        </div>
        {relevance !== null && (
          <span className="shrink-0 text-[10px] uppercase tracking-wider px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-300">{relevance}% match</span>
        )}
      </div>
      <p className="text-sm text-on-surface-variant whitespace-pre-wrap break-words">{c.snippet}</p>
    </li>
  )
}
