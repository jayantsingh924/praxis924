"use client"

import { FormEvent, useEffect, useState } from "react"
import { ArrowRight, BadgeCheck, Loader2, MessageSquareText, Send, Target } from "lucide-react"
import { extractError } from "@/shared/api/errors"
import { InterviewSession, interviewService } from "@/domains/learning/api/interview-service"

export default function MockInterviewPage() {
  const [sessions, setSessions] = useState<InterviewSession[]>([])
  const [session, setSession] = useState<InterviewSession | null>(null)
  const [answer, setAnswer] = useState("")
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const refreshSessions = async () => {
    try {
      setSessions(await interviewService.list())
    } catch (err) {
      setError(extractError(err, "Could not load interview history"))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { void refreshSessions() }, [])

  const start = async () => {
    setBusy(true)
    setError(null)
    try {
      const result = await interviewService.start()
      setSession(result.session)
      setAnswer("")
      await refreshSessions()
    } catch (err) {
      setError(extractError(err, "Could not start the interview"))
    } finally {
      setBusy(false)
    }
  }

  const submit = async (event: FormEvent) => {
    event.preventDefault()
    if (!session || !answer.trim()) return
    setBusy(true)
    setError(null)
    try {
      const result = await interviewService.answer(session.id, answer.trim())
      setSession(result.session)
      setAnswer("")
      await refreshSessions()
    } catch (err) {
      setError(extractError(err, "Could not submit your answer"))
    } finally {
      setBusy(false)
    }
  }

  const openSession = async (id: string) => {
    setBusy(true)
    setError(null)
    try {
      setSession(await interviewService.get(id))
      setAnswer("")
    } catch (err) {
      setError(extractError(err, "Could not open this interview"))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <header className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <p className="text-xs font-bold uppercase tracking-[0.18em] text-primary">Practice room</p>
          <h1 className="mt-1 text-2xl font-bold text-on-surface">Mock interview</h1>
          <p className="mt-1 max-w-2xl text-sm text-on-surface-variant">
            Practice against your active goal. Each session is saved so you can revisit its answers and feedback.
          </p>
        </div>
        <button
          type="button"
          onClick={start}
          disabled={busy}
          className="inline-flex h-10 items-center gap-2 rounded-lg bg-primary px-4 text-sm font-bold text-on-primary transition hover:opacity-90 disabled:opacity-50"
        >
          {busy && !session ? <Loader2 className="h-4 w-4 animate-spin" /> : <ArrowRight className="h-4 w-4" />}
          Start goal interview
        </button>
      </header>

      {error && <div role="alert" className="rounded-lg border border-red-500/20 bg-red-500/10 p-3 text-sm text-red-300">{error}</div>}

      <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_280px]">
        <section className="min-w-0 rounded-2xl border border-outline-variant/20 bg-surface-container-low p-4 sm:p-6">
          {session ? (
            <>
              <div className="mb-5 flex flex-wrap items-center justify-between gap-2 border-b border-outline-variant/15 pb-4">
                <div>
                  <h2 className="font-semibold text-on-surface">{session.subject}</h2>
                  {session.focus_skill && <p className="mt-1 flex items-center gap-1.5 text-xs text-primary"><Target className="h-3.5 w-3.5" /> Focus: {session.focus_skill}</p>}
                </div>
                <span className="text-xs text-on-surface-variant">{session.answered_questions}/{session.total_questions} answered</span>
              </div>

              <div className="max-h-[55vh] space-y-4 overflow-y-auto pr-1">
                {session.history.map((message, index) => (
                  <div key={`${session.id}-${index}`} className={`flex ${message.role === "user" ? "justify-end" : "justify-start"}`}>
                    <div className={`max-w-[90%] whitespace-pre-wrap rounded-xl px-4 py-3 text-sm leading-relaxed ${message.role === "user" ? "bg-primary/15 text-on-surface" : "border border-outline-variant/15 bg-surface-container-high text-on-surface"}`}>
                      {message.content}
                    </div>
                  </div>
                ))}
              </div>

              {session.status === "in_progress" ? (
                <form onSubmit={submit} className="mt-5 space-y-3 border-t border-outline-variant/15 pt-4">
                  <label htmlFor="interview-answer" className="sr-only">Your answer</label>
                  <textarea
                    id="interview-answer"
                    value={answer}
                    onChange={(event) => setAnswer(event.target.value)}
                    maxLength={8000}
                    rows={4}
                    placeholder="Type your answer…"
                    className="w-full resize-y rounded-xl border border-outline-variant/25 bg-surface-container-high px-4 py-3 text-sm text-on-surface placeholder:text-on-surface-variant/60 focus:outline-none focus:ring-2 focus:ring-primary/40"
                  />
                  <div className="flex justify-end">
                    <button type="submit" disabled={busy || !answer.trim()} className="inline-flex h-9 items-center gap-2 rounded-lg bg-primary px-3.5 text-sm font-semibold text-on-primary disabled:opacity-50">
                      {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />} Submit answer
                    </button>
                  </div>
                </form>
              ) : (
                <div className="mt-5 rounded-xl border border-primary/20 bg-primary/5 p-4">
                  <div className="flex items-center gap-2 font-semibold text-primary"><BadgeCheck className="h-5 w-5" /> Interview report · {session.score ?? "—"}/100</div>
                  <p className="mt-2 whitespace-pre-wrap text-sm leading-relaxed text-on-surface-variant">{session.feedback || "No feedback was saved for this session."}</p>
                </div>
              )}
            </>
          ) : (
            <div className="flex min-h-64 flex-col items-center justify-center text-center">
              <MessageSquareText className="h-9 w-9 text-primary/80" />
              <h2 className="mt-3 font-semibold text-on-surface">Your interview starts from your goal</h2>
              <p className="mt-1 max-w-sm text-sm text-on-surface-variant">Praxis will choose a focus skill from your active goal and keep the full transcript and score here.</p>
            </div>
          )}
        </section>

        <aside className="rounded-2xl border border-outline-variant/20 bg-surface-container-low p-4">
          <h2 className="text-sm font-bold text-on-surface">Past sessions</h2>
          {loading ? (
            <Loader2 className="mt-4 h-4 w-4 animate-spin text-primary" />
          ) : sessions.length ? (
            <ul className="mt-3 space-y-2">
              {sessions.map((item) => (
                <li key={item.id}>
                  <button type="button" onClick={() => openSession(item.id)} className={`w-full rounded-lg border px-3 py-2.5 text-left transition ${session?.id === item.id ? "border-primary/40 bg-primary/5" : "border-outline-variant/15 hover:bg-surface-container-high"}`}>
                    <span className="block truncate text-sm font-medium text-on-surface">{item.subject}</span>
                    <span className="mt-1 flex justify-between gap-2 text-[11px] text-on-surface-variant">
                      <span>{new Date(item.created_at).toLocaleDateString()}</span>
                      <span>{item.status === "completed" ? `${item.score ?? "—"}/100` : `${item.answered_questions}/${item.total_questions}`}</span>
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          ) : <p className="mt-3 text-xs text-on-surface-variant">No saved interviews yet.</p>}
        </aside>
      </div>
    </div>
  )
}
