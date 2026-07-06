/*
 * Praxis924 — full-screen practice workspace.
 * Quiz is the primary tab (full-width, comfortable); the coding Challenge is an
 * optional LeetCode-style split (problem pane + Monaco editor + AI verdict); About lists sources.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
"use client"

import { useEffect, useMemo, useRef, useState } from "react"
import { useParams, useRouter } from "next/navigation"
import {
  ArrowLeft, Play, Loader2, RotateCcw, CheckCircle2, XCircle, Sparkles,
  Dumbbell, Database, Bot, Terminal, ClipboardCheck, FileText, BookOpen,
  Lightbulb, ChevronDown, ChevronRight,
} from "lucide-react"
import { contentService, LearnerLesson, CodingChallenge, ChallengeExample, ChallengeSummary, GradeResult } from "../../../services/content-service"
import { progressService } from "../../../services/progress-service"
import { Citation } from "../../../services/admin-service"
import { useAuthStore } from "../../../store/use-auth-store"
import { Markdown } from "../../../components/markdown"
import { CodeEditor } from "../../../components/code-editor"
import { ExerciseItem } from "../../../components/exercise-item"

type Tab = "quiz" | "challenge" | "about"
type BottomTab = "testcase" | "result"

// Exercise kinds that record a definitive answer (drive auto-completion).
const GRADEABLE = new Set(["mcq", "fill_blank"])

export default function PracticePage() {
  const router = useRouter()
  const params = useParams()
  const lessonId = params.lessonId as string
  const token = useAuthStore((s) => s.token)

  const [lesson, setLesson] = useState<LearnerLesson | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  // Challenge flow: question list first (lazy, on first tab open) → pick one → split editor.
  const [questions, setQuestions] = useState<ChallengeSummary[] | null>(null)
  const [questionsLoading, setQuestionsLoading] = useState(false)
  const questionsRequested = useRef(false)
  const [selected, setSelected] = useState<ChallengeSummary | null>(null)
  const [challenge, setChallenge] = useState<CodingChallenge | null>(null)
  const [challengeLoading, setChallengeLoading] = useState(false)
  // Caches keyed by question title: generated problems + in-progress editor code,
  // so switching between questions is instant and never loses work.
  const challengeCache = useRef<Map<string, CodingChallenge>>(new Map())
  const codeCache = useRef<Map<string, string>>(new Map())
  const selectedTitleRef = useRef<string | null>(null)

  const [tab, setTab] = useState<Tab>("quiz")
  const [challengeTab, setChallengeTab] = useState<"description" | "solution">("description")
  const [bottomTab, setBottomTab] = useState<BottomTab>("testcase")
  const [bottomOpen, setBottomOpen] = useState(true)

  const [code, setCode] = useState("")
  const [result, setResult] = useState<GradeResult | null>(null)
  const [busy, setBusy] = useState<"run" | "submit" | null>(null)
  const [passed, setPassed] = useState(false)

  // Completion: a lesson auto-completes once every gradeable question is answered,
  // or the learner can mark it complete manually (e.g. when skipping the quiz).
  const [completed, setCompleted] = useState(false)
  const [answered, setAnswered] = useState<Set<string>>(new Set())

  // Resizable horizontal split inside the Challenge tab (left % of the body width).
  const [leftWidth, setLeftWidth] = useState(45)
  const containerRef = useRef<HTMLDivElement>(null)
  const draggingRef = useRef(false)

  // Challenge + grading require a logged-in learner.
  useEffect(() => {
    if (!token) router.replace("/login")
  }, [token, router])

  useEffect(() => {
    let active = true
    contentService
      .getLesson(lessonId)
      .then((l) => active && setLesson(l))
      .catch(() => active && setError("Couldn't load this practice session."))
      .finally(() => active && setLoading(false))
    progressService.getLesson(lessonId).then((p) => {
      if (!active) return
      setPassed(p.challenge_passed)
      setCompleted(p.completed)
    }).catch(() => {})
    return () => { active = false }
  }, [lessonId])

  // Load the challenge question list the first time the tab is opened (token-frugal:
  // nothing is generated until the learner actually visits the Challenge tab).
  useEffect(() => {
    if (tab !== "challenge" || questionsRequested.current) return
    questionsRequested.current = true
    setQuestionsLoading(true)
    contentService
      .listChallenges(lessonId)
      .then(setQuestions)
      .catch(() => setQuestions([]))
      .finally(() => setQuestionsLoading(false))
  }, [tab, lessonId])

  // Pick a question from the list → generate (or restore) its full problem.
  const openQuestion = (q: ChallengeSummary) => {
    if (selected) codeCache.current.set(selected.title, code)
    selectedTitleRef.current = q.title
    setSelected(q)
    setResult(null)
    setBottomTab("testcase")
    const cached = challengeCache.current.get(q.title)
    if (cached) {
      setChallenge(cached)
      setChallengeLoading(false)
      setCode(codeCache.current.get(q.title) || cached.starting_code || "")
      return
    }
    setChallenge(null)
    setChallengeLoading(true)
    contentService
      .getChallenge(lessonId, q)
      .then((c) => {
        challengeCache.current.set(q.title, c)
        if (selectedTitleRef.current !== q.title) return // switched away meanwhile
        setChallenge(c)
        setCode(codeCache.current.get(q.title) || c.starting_code || "")
      })
      .catch(() => {})
      .finally(() => {
        if (selectedTitleRef.current === q.title) setChallengeLoading(false)
      })
  }

  const backToQuestions = () => {
    if (selected) codeCache.current.set(selected.title, code)
    selectedTitleRef.current = null
    setSelected(null)
    setResult(null)
  }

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
  const answeredCount = useMemo(
    () => Array.from(answered).filter((id) => gradeableIds.has(id)).length,
    [answered, gradeableIds],
  )

  const persistComplete = () => {
    if (completed) return
    setCompleted(true)
    progressService.setComplete(lessonId, true).catch(() => {})
  }

  // Auto-complete once every gradeable question has a definitive answer.
  useEffect(() => {
    if (completed || gradeableIds.size === 0) return
    if (answeredCount >= gradeableIds.size) persistComplete()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [answeredCount, gradeableIds, completed])

  const handleAnswered = (exId: string) =>
    setAnswered((prev) => (prev.has(exId) ? prev : new Set(prev).add(exId)))

  const grade = async (mode: "run" | "submit") => {
    if (!challenge || !code.trim() || busy) return
    setBusy(mode)
    setResult(null)
    setBottomOpen(true)
    setBottomTab("result")
    try {
      const r = await contentService.gradeCode(lessonId, challenge.description, code)
      setResult(r)
      if (mode === "submit" && r.passed) {
        setPassed(true)
        progressService.markChallengePassed(lessonId).catch(() => {})
      }
    } catch {
      setResult({ passed: false, feedback: "Couldn't reach the AI grader. Please try again." })
    } finally {
      setBusy(null)
    }
  }

  if (!token) return null // redirecting to /login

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
  const citationCount = lesson.citations.length
  const canGrade = !!challenge && !!code.trim() && busy === null

  return (
    <div className="h-screen flex flex-col bg-[#0f1714] text-on-surface overflow-hidden">
      {/* Top bar */}
      <header className="h-14 shrink-0 flex items-center justify-between gap-3 px-4 border-b border-[#3a4a40]/30">
        <div className="flex items-center gap-3 min-w-0">
          <button onClick={() => router.push(`/learn/lessons/${lessonId}`)} className="inline-flex items-center gap-1 text-sm text-on-surface-variant hover:text-on-surface transition-colors shrink-0">
            <ArrowLeft className="w-4 h-4" /> <span className="hidden sm:inline">Lesson</span>
          </button>
          <span className="h-5 w-px bg-[#3a4a40]/40 shrink-0" />
          <h1 className="text-sm font-semibold truncate">{lesson.title}</h1>
          {completed && (
            <span className="hidden sm:inline-flex items-center gap-1 text-[10px] uppercase tracking-wider px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-300 shrink-0">
              <CheckCircle2 className="w-3.5 h-3.5" /> Complete
            </span>
          )}
          {passed && (
            <span className="hidden md:inline-flex items-center gap-1 text-[10px] uppercase tracking-wider px-2 py-0.5 rounded bg-primary/10 text-primary shrink-0">
              <Sparkles className="w-3.5 h-3.5" /> Challenge passed
            </span>
          )}
        </div>
        <div className="flex items-center gap-2 shrink-0">
          {tab === "challenge" && (
            <>
              <button
                onClick={() => grade("run")}
                disabled={!canGrade}
                className="inline-flex items-center gap-1.5 px-4 py-1.5 rounded-lg text-sm font-semibold border border-[#3a4a40]/40 text-on-surface hover:bg-[#233029] disabled:opacity-40 transition-colors"
              >
                {busy === "run" ? <Loader2 className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />} Run
              </button>
              <button
                onClick={() => grade("submit")}
                disabled={!canGrade}
                className="inline-flex items-center gap-1.5 px-4 py-1.5 rounded-lg text-sm font-bold bg-primary-container text-on-primary-container hover:bg-primary disabled:opacity-40 transition-all"
              >
                {busy === "submit" ? <Loader2 className="w-4 h-4 animate-spin" /> : <CheckCircle2 className="w-4 h-4" />} Submit
              </button>
            </>
          )}
          <button
            onClick={persistComplete}
            disabled={completed}
            className={`inline-flex items-center gap-1.5 px-4 py-1.5 rounded-lg text-sm font-bold transition-all ${
              completed
                ? "bg-emerald-500/10 text-emerald-300 cursor-default"
                : "border border-emerald-500/40 text-emerald-300 hover:bg-emerald-500/10"
            }`}
          >
            <CheckCircle2 className="w-4 h-4" /> {completed ? "Completed" : "Mark complete"}
          </button>
        </div>
      </header>

      {/* Tab bar */}
      <div className="h-11 shrink-0 flex items-center gap-1 px-3 border-b border-[#3a4a40]/30">
        <TopTab active={tab === "quiz"} onClick={() => setTab("quiz")} icon={<Dumbbell className="w-4 h-4" />}>
          {exerciseCount > 0 ? `Quiz · ${exerciseCount}` : "Quiz"}
        </TopTab>
        <TopTab active={tab === "challenge"} onClick={() => setTab("challenge")} icon={<Terminal className="w-4 h-4" />} muted>
          Challenge <span className="text-[10px] uppercase tracking-wider opacity-60">optional</span>
        </TopTab>
        <TopTab active={tab === "about"} onClick={() => setTab("about")} icon={citationCount > 0 ? <Database className="w-4 h-4" /> : <Bot className="w-4 h-4" />}>
          {citationCount > 0 ? `Sources · ${citationCount}` : "About"}
        </TopTab>
      </div>

      {/* Body */}
      <div className="flex-1 min-h-0">
        {/* QUIZ — primary, full-width, comfortable */}
        {tab === "quiz" && (
          <div className="h-full overflow-y-auto">
            <div className="max-w-3xl mx-auto px-6 py-8">
              {exerciseCount > 0 ? (
                <>
                  <div className="mb-6 flex items-end justify-between gap-4 flex-wrap">
                    <div>
                      <h2 className="text-xl font-bold text-on-surface">Practice quiz</h2>
                      <p className="text-sm text-on-surface-variant mt-1">
                        {gradeableIds.size > 0
                          ? completed
                            ? "You've completed this lesson. Keep practicing if you like."
                            : `Answer all ${gradeableIds.size} graded ${gradeableIds.size === 1 ? "question" : "questions"} to complete the lesson — or use “Mark complete” to finish anytime.`
                          : "Work through these to reinforce the lesson, then mark it complete when you're ready."}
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
                  <div className="space-y-4">
                    {lesson.exercises.map((ex, i) => (
                      <ExerciseItem key={ex.id} ex={ex} index={i + 1} lessonId={lessonId} onAnswered={handleAnswered} />
                    ))}
                  </div>
                  {!completed && (
                    <div className="mt-8 flex items-center justify-center gap-3 border-t border-[#3a4a40]/20 pt-6">
                      <button
                        onClick={persistComplete}
                        className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl text-sm font-bold border border-emerald-500/40 text-emerald-300 hover:bg-emerald-500/10 transition-all"
                      >
                        <ClipboardCheck className="w-4 h-4" /> Mark lesson complete
                      </button>
                    </div>
                  )}
                </>
              ) : (
                <EmptyState icon={<Dumbbell className="w-9 h-9" />} title="No quiz for this lesson" hint="This lesson has no practice questions. Try the Challenge tab, or mark it complete." />
              )}
            </div>
          </div>
        )}

        {/* CHALLENGE — optional, LeetCode-style split */}
        {tab === "challenge" && (
          <div ref={containerRef} className="h-full flex min-h-0">
            {/* LEFT: problem statement (Description / Solution sub-tabs) */}
            <div className="flex flex-col min-h-0 border-r border-[#3a4a40]/30" style={{ width: `${leftWidth}%` }}>
              <div className="h-10 shrink-0 flex items-center gap-1 px-2 border-b border-[#3a4a40]/20">
                <PaneTab small active={challengeTab === "description"} onClick={() => setChallengeTab("description")} icon={<FileText className="w-3.5 h-3.5" />}>Description</PaneTab>
                <PaneTab small active={challengeTab === "solution"} onClick={() => setChallengeTab("solution")} icon={<BookOpen className="w-3.5 h-3.5" />}>Solution</PaneTab>
              </div>
              <div key={challengeTab} className="flex-1 min-h-0 overflow-y-auto p-6 animate-fade">
                {challengeLoading ? (
                  <div className="h-full flex flex-col items-center justify-center text-on-surface-variant">
                    <Loader2 className="w-6 h-6 animate-spin text-primary mb-3" />
                    <p className="text-xs">Generating a coding challenge…</p>
                  </div>
                ) : !challenge ? (
                  <EmptyState icon={<Terminal className="w-9 h-9" />} title="No coding challenge" hint="This lesson doesn't have a coding challenge — head back to the Quiz tab." />
                ) : challengeTab === "description" ? (
                  <ChallengeDescription challenge={challenge} />
                ) : (
                  <ChallengeSolution challenge={challenge} />
                )}
              </div>
            </div>

            {/* Drag handle */}
            <div
              onMouseDown={() => {
                draggingRef.current = true
                document.body.style.cursor = "col-resize"
                document.body.style.userSelect = "none"
              }}
              className="w-1.5 shrink-0 cursor-col-resize bg-[#3a4a40]/20 hover:bg-primary/40 active:bg-primary/60 transition-colors"
              title="Drag to resize"
            />

            {/* RIGHT: editor + AI verdict */}
            <div className="flex-1 min-w-0 flex flex-col min-h-0">
              <div className="h-11 shrink-0 flex items-center justify-between px-3 border-b border-[#3a4a40]/20">
                <span className="text-xs font-mono text-on-surface-variant flex items-center gap-1.5"><Terminal className="w-3.5 h-3.5 text-primary" /> Python</span>
                <button onClick={() => setCode(challenge?.starting_code || "")} disabled={!challenge} className="inline-flex items-center gap-1 text-xs text-on-surface-variant hover:text-on-surface disabled:opacity-40 transition-colors">
                  <RotateCcw className="w-3.5 h-3.5" /> Reset
                </button>
              </div>

              <div className="flex-1 min-h-0">
                <CodeEditor value={code} onChange={setCode} language="python" />
              </div>

              {/* Bottom panel: testcase / AI result */}
              <div className="shrink-0 border-t border-[#3a4a40]/30 flex flex-col" style={{ height: bottomOpen ? 240 : 40 }}>
                <div className="h-10 shrink-0 flex items-center justify-between px-3 border-b border-[#3a4a40]/20">
                  <div className="flex items-center gap-1">
                    <PaneTab small active={bottomTab === "testcase"} onClick={() => { setBottomTab("testcase"); setBottomOpen(true) }} icon={<ClipboardCheck className="w-3.5 h-3.5" />}>Testcase</PaneTab>
                    <PaneTab small active={bottomTab === "result"} onClick={() => { setBottomTab("result"); setBottomOpen(true) }} icon={<Sparkles className="w-3.5 h-3.5" />}>AI Result</PaneTab>
                  </div>
                  <button onClick={() => setBottomOpen((v) => !v)} className="text-xs text-on-surface-variant hover:text-on-surface transition-colors">
                    {bottomOpen ? "Hide" : "Show"}
                  </button>
                </div>

                {bottomOpen && (
                  <div className="flex-1 min-h-0 overflow-y-auto p-4 text-sm">
                    {bottomTab === "testcase" && (
                      <div className="space-y-3">
                        <p className="text-xs text-on-surface-variant leading-relaxed">
                          This challenge is <span className="text-primary font-semibold">AI-graded</span> — it reviews your solution for correctness, time/space complexity, and Python style. There are no fixed unit tests; use the examples in the description as your guide.
                        </p>
                        {challenge?.starting_code && (
                          <div>
                            <p className="text-[10px] uppercase tracking-wider font-mono text-on-surface-variant/60 mb-1">Starter</p>
                            <pre className="bg-[#18221d] border border-[#3a4a40]/30 rounded-lg p-3 text-xs font-mono text-on-surface-variant overflow-x-auto whitespace-pre">{challenge.starting_code}</pre>
                          </div>
                        )}
                      </div>
                    )}
                    {bottomTab === "result" && (
                      busy ? (
                        <div className="flex items-center gap-2 text-on-surface-variant"><Loader2 className="w-4 h-4 animate-spin text-primary" /> AI grader reviewing your code…</div>
                      ) : result ? (
                        <div className="space-y-2">
                          <div className={`inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider px-2.5 py-1 rounded ${result.passed ? "bg-emerald-500/10 text-emerald-300" : "bg-amber-500/10 text-amber-200"}`}>
                            {result.passed ? <CheckCircle2 className="w-4 h-4" /> : <XCircle className="w-4 h-4" />} {result.passed ? "Accepted" : "Needs work"}
                          </div>
                          <div className="text-on-surface-variant text-sm"><Markdown>{result.feedback}</Markdown></div>
                        </div>
                      ) : (
                        <p className="text-xs text-on-surface-variant">Run or Submit your code to see the AI grader's verdict here.</p>
                      )
                    )}
                  </div>
                )}
              </div>
            </div>
          </div>
        )}

        {/* ABOUT — sources / provenance */}
        {tab === "about" && (
          <div className="h-full overflow-y-auto">
            <div className="max-w-3xl mx-auto px-6 py-8">
              {citationCount > 0 ? (
                <>
                  <h2 className="text-xl font-bold text-on-surface mb-1">Sources</h2>
                  <p className="text-sm text-on-surface-variant mb-6">This lesson was grounded in the following dataset passages.</p>
                  <ol className="space-y-3">
                    {lesson.citations.map((c, i) => <SourceItem key={c.id} c={c} index={i + 1} />)}
                  </ol>
                </>
              ) : (
                <EmptyState icon={<Bot className="w-9 h-9" />} title="AI-generated" hint="This lesson was written by the AI without an uploaded dataset, so it has no external sources." />
              )}
            </div>
          </div>
        )}
      </div>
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
