/*
 * Praxis924 — learner: mock technical interview simulator (stateless turns).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect, useRef, useState } from "react"
import { useParams } from "next/navigation"
import Link from "next/link"
import { ArrowLeft, Sparkles, Send, Award, Loader2 } from "lucide-react"
import { contentService, TutorMessage } from "../../../../../../services/content-service"

const LEVELS = ["basic", "intermediate", "advanced"] as const

export default function MockInterviewPage() {
  const params = useParams()
  const fwId = params.fwId as string

  const [subject, setSubject] = useState("software engineering")
  const [level, setLevel] = useState<(typeof LEVELS)[number]>("basic")

  const [phase, setPhase] = useState<"setup" | "active" | "done">("setup")
  const [messages, setMessages] = useState<TutorMessage[]>([])
  const [answer, setAnswer] = useState("")
  const [busy, setBusy] = useState(false)
  const [progress, setProgress] = useState<{ qnum: number; total: number }>({ qnum: 0, total: 3 })
  const [score, setScore] = useState<number | null>(null)
  const [feedback, setFeedback] = useState("")
  const scrollRef = useRef<HTMLDivElement>(null)

  // Derive the interview subject from this framework's lesson titles.
  useEffect(() => {
    contentService.listLessons(fwId).then((items) => {
      const titles = items.map((i) => i.title).slice(0, 12).join(", ")
      if (titles) setSubject(`the following topics: ${titles}`)
    }).catch(() => {})
  }, [fwId])

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" })
  }, [messages, busy])

  const start = async () => {
    setBusy(true)
    try {
      const turn = await contentService.interviewTurn(subject, level, [])
      setMessages(turn.message ? [{ role: "assistant", content: turn.message }] : [])
      setProgress({ qnum: turn.qnum, total: turn.total })
      setPhase("active")
    } catch {
      alert("Couldn't start the interview. Please try again.")
    } finally {
      setBusy(false)
    }
  }

  const respond = async (e: React.FormEvent) => {
    e.preventDefault()
    const a = answer.trim()
    if (!a || busy) return
    const next: TutorMessage[] = [...messages, { role: "user", content: a }]
    setMessages(next)
    setAnswer("")
    setBusy(true)
    try {
      const turn = await contentService.interviewTurn(subject, level, next)
      if (turn.done) {
        setScore(turn.score ?? null)
        setFeedback(turn.feedback || "")
        setPhase("done")
      } else if (turn.message) {
        setMessages([...next, { role: "assistant", content: turn.message }])
        setProgress({ qnum: turn.qnum, total: turn.total })
      }
    } catch {
      setMessages([...next, { role: "assistant", content: "Sorry — something went wrong. Please try again." }])
    } finally {
      setBusy(false)
    }
  }

  const reset = () => {
    setPhase("setup")
    setMessages([])
    setScore(null)
    setFeedback("")
    setProgress({ qnum: 0, total: 3 })
  }

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <Link href={`/learn/frameworks/${fwId}`} className="inline-flex items-center gap-1 text-sm text-on-surface-variant hover:text-on-surface">
        <ArrowLeft className="w-4 h-4" /> Back to lessons
      </Link>

      <div>
        <h1 className="text-2xl font-bold text-on-surface flex items-center gap-2">
          <Sparkles className="w-6 h-6 text-primary" /> Mock Interview
        </h1>
        <p className="text-on-surface-variant text-sm mt-1">
          Answer {progress.total} progressive questions. The AI evaluates depth, correctness, and communication.
        </p>
      </div>

      {phase === "setup" && (
        <div className="bg-[#18221d] border border-[#3a4a40]/20 rounded-2xl p-6 space-y-5 max-w-md mx-auto text-center">
          <div className="mx-auto w-14 h-14 rounded-full bg-primary/10 border border-primary/20 grid place-items-center text-primary">
            <Sparkles className="w-7 h-7" />
          </div>
          <div>
            <h3 className="font-bold text-on-surface">Choose difficulty</h3>
            <p className="text-xs text-on-surface-variant mt-1">How challenging should the questions be?</p>
          </div>
          <div className="grid grid-cols-3 gap-2">
            {LEVELS.map((lvl) => (
              <button
                key={lvl}
                onClick={() => setLevel(lvl)}
                className={`py-2 rounded-lg text-xs font-bold capitalize border transition-all ${
                  level === lvl
                    ? "bg-primary-container border-primary text-on-primary-container"
                    : "bg-[#0f1714] border-[#3a4a40]/30 text-on-surface-variant hover:text-on-surface"
                }`}
              >
                {lvl}
              </button>
            ))}
          </div>
          <button
            onClick={start}
            disabled={busy}
            className="w-full py-3 rounded-xl font-bold bg-primary-container text-on-primary-container hover:bg-primary disabled:opacity-50 transition-all"
          >
            {busy ? "Starting…" : "Start Interview"}
          </button>
        </div>
      )}

      {phase === "active" && (
        <div className="bg-[#18221d] border border-[#3a4a40]/20 rounded-2xl overflow-hidden flex flex-col min-h-[420px]">
          <div className="px-4 py-3 bg-[#0a100d] border-b border-[#3a4a40]/15 flex items-center justify-between text-xs">
            <span className="font-bold text-on-surface flex items-center gap-1.5">
              <span className="w-2.5 h-2.5 rounded-full bg-primary animate-pulse" /> Live interview
            </span>
            <span className="font-mono text-on-surface-variant">
              Q{Math.min(progress.qnum, progress.total)}/{progress.total} · {level.toUpperCase()}
            </span>
          </div>
          <div ref={scrollRef} className="flex-1 p-5 overflow-y-auto space-y-5 max-h-[50vh]">
            {messages.map((m, i) => (
              <div key={i} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
                <div className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm leading-relaxed ${
                  m.role === "user" ? "bg-primary text-[#04261b] font-medium" : "bg-[#0f1714] border border-[#3a4a40]/20 text-on-surface"
                }`}>
                  <div className="text-[10px] uppercase tracking-wider font-bold opacity-60 mb-1">
                    {m.role === "user" ? "You" : "Interviewer"}
                  </div>
                  <p className="whitespace-pre-wrap">{m.content}</p>
                </div>
              </div>
            ))}
            {busy && (
              <div className="flex justify-start">
                <div className="bg-[#0f1714] border border-[#3a4a40]/20 text-on-surface-variant rounded-2xl px-4 py-3 text-sm flex items-center gap-2 animate-pulse">
                  <Sparkles className="w-4 h-4 text-primary" /> Evaluating…
                </div>
              </div>
            )}
          </div>
          <form onSubmit={respond} className="p-3 bg-[#0a100d] border-t border-[#3a4a40]/15 flex gap-2">
            <input
              value={answer}
              onChange={(e) => setAnswer(e.target.value)}
              disabled={busy}
              placeholder="Type your answer…"
              className="flex-1 bg-[#0f1714] border border-[#3a4a40]/30 rounded-xl px-3 py-2.5 text-sm text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40"
            />
            <button type="submit" disabled={busy} className="p-2.5 bg-primary hover:opacity-90 disabled:opacity-50 text-[#04261b] rounded-xl transition-all">
              <Send className="w-4 h-4" />
            </button>
          </form>
        </div>
      )}

      {phase === "done" && (
        <div className="bg-[#18221d] border border-[#3a4a40]/20 rounded-2xl p-6 space-y-5 text-center">
          <div className="mx-auto w-16 h-16 rounded-full bg-emerald-500/10 border border-emerald-500/20 grid place-items-center text-emerald-400">
            <Award className="w-8 h-8" />
          </div>
          <h2 className="text-xl font-bold text-on-surface">Interview complete</h2>
          {score !== null && (
            <div className="p-5 rounded-xl bg-[#0f1714] border border-[#3a4a40]/20 max-w-xs mx-auto">
              <div className="text-[10px] uppercase tracking-widest text-on-surface-variant">Overall score</div>
              <div className="text-4xl font-extrabold text-on-surface mt-1">{score}<span className="text-lg text-on-surface-variant">/100</span></div>
            </div>
          )}
          <div className="p-4 rounded-xl bg-[#0f1714] border border-[#3a4a40]/20 text-left">
            <div className="text-xs font-bold uppercase tracking-wider text-on-surface-variant mb-1">Evaluation</div>
            <p className="text-sm text-on-surface-variant whitespace-pre-wrap leading-relaxed">{feedback}</p>
          </div>
          <button onClick={reset} className="px-5 py-2.5 rounded-xl font-bold text-sm bg-primary-container text-on-primary-container hover:bg-primary transition-all">
            Start another
          </button>
        </div>
      )}
    </div>
  )
}
