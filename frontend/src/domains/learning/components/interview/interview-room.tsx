/*
 * Praxis924 — mock interview: choose what you finished, answer, see the result.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import Link from "next/link"
import { useCallback, useEffect, useRef, useState, type ReactNode } from "react"
import { ArrowRight, Check, Loader2, Lock, X } from "lucide-react"
import {
  interviewService, type InterviewSession, type InterviewSummary, type InterviewTrack, type RoundKey,
} from "@/domains/learning/api/interview-service"
import { extractError } from "@/shared/api/errors"
import { useAuthStore } from "@/shared/session/use-auth-store"
import { InterviewQuestionCard } from "./interview-question"
import { InterviewReport, ROUND_LABELS } from "./interview-report"

const ROUND_INTRO: Record<RoundKey, string> = {
  quick: "Let's warm up. Choose the best answer.",
  fill: "One word or term is missing. What is it?",
  explain: "Now tell me in your own words.",
  coding: "Last one. Write the code, and run it if you like.",
}

const PANEL = "rounded-2xl border border-outline-variant/20 bg-surface-container-low p-5 sm:p-6"
const PRIMARY = "inline-flex h-11 items-center justify-center gap-2 rounded-lg bg-primary px-5 text-sm font-bold text-on-primary transition hover:opacity-90 disabled:opacity-50"
const lessons = (n: number) => `${n} ${n === 1 ? "lesson" : "lessons"}`

/** The running interview covers the whole app: no sidebar, chat or Lucy, because nobody helps you
 *  in a real one. A modal <dialog>, so what is behind it cannot be clicked or tabbed to. */
function FullScreen({ children }: { children: ReactNode }) {
  const ref = useRef<HTMLDialogElement>(null)
  useEffect(() => { if (!ref.current?.open) ref.current?.showModal() }, [])
  return (
    <dialog
      ref={ref}
      aria-label="Mock interview"
      onCancel={(e) => e.preventDefault()} // Escape must not throw the interview away
      className="m-0 h-dvh max-h-none w-full max-w-none overflow-y-auto bg-[#0f1714] text-on-surface"
    >
      {children}
    </dialog>
  )
}

export function InterviewRoom({ pathId }: { pathId: string | null }) {
  const token = useAuthStore((s) => s.token)
  const [tracks, setTracks] = useState<InterviewTrack[] | null>(null)
  const [past, setPast] = useState<InterviewSummary[]>([])
  const [trackId, setTrackId] = useState<string | null>(null)
  const [scope, setScope] = useState<string | null>(null)
  const [session, setSession] = useState<InterviewSession | null>(null)
  const [busy, setBusy] = useState<"start" | "send" | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [mounted, setMounted] = useState(false)
  useEffect(() => setMounted(true), [])

  const load = useCallback(async () => {
    setError(null)
    try {
      const [options, sessions] = await Promise.all([interviewService.options(), interviewService.list()])
      const wanted = options.find((t) => t.paths.some((p) => p.framework_id === pathId))
      setTracks(options)
      setPast(sessions)
      setTrackId((now) => now ?? (wanted ?? options[0])?.technology_id ?? null)
      if (wanted) setScope((now) => now ?? pathId)
    } catch (err) {
      setError(extractError(err, "Couldn't load your interviews."))
    }
  }, [pathId])
  useEffect(() => { if (token) void load() }, [token, load])

  const act = async (kind: "start" | "send", call: () => Promise<InterviewSession>) => {
    if (busy) return
    setBusy(kind)
    setError(null)
    try {
      setSession(await call())
    } catch (err) {
      setError(extractError(err, "Something went wrong. Please try again."))
    } finally {
      setBusy(null)
    }
  }
  const close = () => { setSession(null); setError(null); void load() }
  const end = async () => {
    if (!session || !window.confirm("End this interview? It won't be scored, and you can't come back to it.")) return
    try {
      await interviewService.abandon(session.id)
      close()
    } catch (err) {
      setError(extractError(err, "Couldn't end the interview. Please try again."))
    }
  }

  const alert = error && <div role="alert" className="rounded-xl border border-red-500/25 bg-red-500/10 px-4 py-3 text-sm text-red-200">{error}</div>

  if (session?.current) {
    const question = session.current
    const round = session.rounds.find((r) => r.answered < r.total)?.key ?? "quick"
    const send = (call: () => Promise<InterviewSession>) => void act("send", call)
    return (
      <FullScreen>
      <div className="mx-auto max-w-3xl space-y-6 px-4 py-5 sm:py-8">
        <header className="space-y-4">
          <div className="flex items-center justify-between gap-3">
            <p className="min-w-0 truncate text-sm font-semibold text-on-surface">{session.subject}</p>
            <button type="button" onClick={end} className="inline-flex h-10 shrink-0 items-center gap-1.5 rounded-lg px-2 text-sm font-medium text-on-surface-variant hover:text-on-surface">
              <X className="h-4 w-4" /> End interview
            </button>
          </div>
          <ol className="grid auto-cols-fr grid-flow-col gap-2" aria-label="Rounds">
            {session.rounds.map((r) => (
              <li key={r.key} aria-current={r.key === round ? "step" : undefined}>
                <div className="h-1.5 overflow-hidden rounded-full bg-surface-container-high">
                  <div className="h-full bg-primary transition-[width] duration-300" style={{ width: `${(100 * r.answered) / r.total}%` }} />
                </div>
                <span className={`mt-1.5 hidden text-xs sm:block ${r.key === round ? "font-semibold text-on-surface" : "text-on-surface-variant"}`}>{ROUND_LABELS[r.key]}</span>
              </li>
            ))}
          </ol>
        </header>
        <section className={PANEL}>
          <p className="mb-4 text-sm text-on-surface-variant" aria-live="polite">
            Question {session.answered_questions + 1} of {session.total_questions}. {question.follow_up ? "A follow-up to what you just said." : ROUND_INTRO[round]}
          </p>
          <InterviewQuestionCard
            key={question.id}
            question={question}
            busy={busy !== null}
            onAnswer={(response) => send(() => interviewService.answer(session.id, question.id, response))}
            onSkip={() => send(() => interviewService.skip(session.id, question.id))}
          />
        </section>
        {alert}
      </div>
      </FullScreen>
    )
  }

  if (session) {
    return (
      <div className="mx-auto max-w-4xl space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h1 className="text-2xl font-bold text-on-surface">Your interview result</h1>
          <button type="button" onClick={close} className={PRIMARY}>Take another <ArrowRight className="h-4 w-4" /></button>
        </div>
        <InterviewReport session={session} />
      </div>
    )
  }

  const header = (
    <header>
      <h1 className="text-2xl font-bold text-on-surface">Mock interview</h1>
      <p className="mt-1 max-w-2xl text-sm leading-relaxed text-on-surface-variant">
        About 15 minutes, like a first technical round: quick questions, fill in the blanks, a few answers in your own words, then code. You only get asked about lessons you have finished.
      </p>
    </header>
  )
  if (mounted && !token) {
    return (
      <div className="mx-auto max-w-4xl space-y-6">
        {header}
        <section className={PANEL}>
          <p className="text-sm text-on-surface">Sign in first, so the interview knows which lessons you have finished.</p>
          <Link href="/login" className={`${PRIMARY} mt-4`}>Sign in</Link>
        </section>
      </div>
    )
  }

  const track = tracks?.find((t) => t.technology_id === trackId)
  const scoped = track?.paths.find((p) => p.framework_id === scope)
  const unfinished = past.find((s) => s.status === "in_progress")
  const results = past.filter((s) => s.status === "completed")
  const pathLocked = !!pathId && !!tracks?.length && !tracks.some((t) => t.paths.some((p) => p.framework_id === pathId))
  const chip = (on: boolean) =>
    `inline-flex min-h-10 items-center gap-1.5 rounded-lg border px-3 py-1.5 text-left text-sm transition ${on ? "border-primary bg-primary/10 font-semibold text-on-surface" : "border-outline-variant/30 text-on-surface-variant hover:border-primary/50 hover:text-on-surface"}`

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      {header}
      {alert}
      {!tracks && !error && <Loader2 aria-label="Loading" className="mx-auto h-6 w-6 animate-spin text-primary" />}
      {!tracks && error && <button type="button" onClick={() => void load()} className={PRIMARY}>Try again</button>}

      {tracks?.length === 0 && (
        <section className={`${PANEL} flex flex-col items-start gap-4 sm:flex-row`}>
          <Lock className="h-6 w-6 shrink-0 text-amber-300" />
          <div>
            <h2 className="text-lg font-bold text-on-surface">You can&apos;t take a mock interview yet</h2>
            <p className="mt-1 text-sm leading-relaxed text-on-surface-variant">
              You haven&apos;t finished any lesson, so there is nothing to ask you about. Read one lesson and press &ldquo;I&apos;ve Finished Reading&rdquo; at the end. Your interview unlocks right away.
            </p>
            <Link href="/learn" className={`${PRIMARY} mt-4`}>Choose a lesson <ArrowRight className="h-4 w-4" /></Link>
          </div>
        </section>
      )}

      {unfinished && busy !== "start" && (
        <section className={`${PANEL} flex flex-wrap items-center justify-between gap-4`}>
          <p className="text-sm text-on-surface">
            <span className="font-semibold">You have an unfinished interview.</span>{" "}
            <span className="text-on-surface-variant">{unfinished.subject}, {unfinished.answered_questions} of {unfinished.total_questions} answered.</span>
          </p>
          <button type="button" disabled={busy !== null} onClick={() => void act("send", () => interviewService.get(unfinished.id))} className={PRIMARY}>Continue</button>
        </section>
      )}

      {track && busy === "start" && (
        <section role="status" className={`${PANEL} py-12 text-center`}>
          <Loader2 className="mx-auto h-7 w-7 animate-spin text-primary" />
          <h2 className="mt-4 text-lg font-bold text-on-surface">Preparing your questions</h2>
          <p className="mt-1 text-sm text-on-surface-variant">Reading the lessons you finished. This takes up to half a minute.</p>
        </section>
      )}

      {track && tracks && busy !== "start" && (
        <section className={`${PANEL} space-y-5`}>
          {pathLocked && <p className="text-sm text-amber-200">You haven&apos;t finished a lesson in that path yet, so it can&apos;t be asked. These are ready:</p>}
          <div>
            <h2 className="mb-2.5 font-bold text-on-surface">What should we ask about?</h2>
            {tracks.length > 1 && (
              <div className="mb-3 flex flex-wrap gap-2">
                {tracks.map((t) => (
                  <button key={t.technology_id} type="button" aria-pressed={t === track} className={chip(t === track)} onClick={() => { setTrackId(t.technology_id); setScope(null) }}>
                    {t === track && <Check className="h-4 w-4 text-primary" />} {t.name}
                  </button>
                ))}
              </div>
            )}
            <div className="space-y-2">
              {[{ framework_id: null, name: `Everything I finished in ${track.name}`, completed: track.completed, total: track.total }, ...track.paths].map((p) => (
                <button
                  key={p.framework_id ?? "all"}
                  type="button"
                  aria-pressed={scope === p.framework_id}
                  onClick={() => setScope(p.framework_id)}
                  className={`flex w-full flex-wrap items-center justify-between gap-x-4 gap-y-1 rounded-xl border px-4 py-3 text-left transition ${scope === p.framework_id ? "border-primary bg-primary/10" : "border-outline-variant/25 hover:border-primary/50"}`}
                >
                  <span className="text-sm font-medium text-on-surface">{p.name}</span>
                  <span className="text-xs text-on-surface-variant">{p.completed} of {lessons(p.total)} finished</span>
                </button>
              ))}
            </div>
          </div>
          <div className="flex flex-wrap items-center gap-4">
            <button type="button" className={PRIMARY} disabled={busy !== null} onClick={() => void act("start", () => interviewService.start(track.technology_id, scope))}>
              Start interview <ArrowRight className="h-4 w-4" />
            </button>
            <p className="text-sm text-on-surface-variant">
              Questions from {lessons((scoped ?? track).completed)} you finished.{unfinished ? " Your unfinished interview will be closed." : ""}
            </p>
          </div>
        </section>
      )}

      {results.length > 0 && (
        <section>
          <h2 className="mb-2.5 font-bold text-on-surface">Past interviews</h2>
          <ul className="space-y-2">
            {results.map((s) => (
              <li key={s.id}>
                <button type="button" disabled={busy !== null} onClick={() => void act("send", () => interviewService.get(s.id))} className="flex min-h-12 w-full items-center justify-between gap-4 rounded-xl border border-outline-variant/20 bg-surface-container-low px-4 py-3 text-left hover:border-primary/40">
                  <span className="min-w-0">
                    <span className="block truncate text-sm font-medium text-on-surface">{s.subject}</span>
                    <span className="text-xs text-on-surface-variant">{new Date(s.created_at).toLocaleDateString()}</span>
                  </span>
                  <span className="shrink-0 font-mono text-sm font-semibold text-on-surface">{s.score ?? "–"}/100</span>
                </button>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  )
}
