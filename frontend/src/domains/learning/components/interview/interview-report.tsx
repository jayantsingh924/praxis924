/*
 * Praxis924 — the result of a finished mock interview: score, weak lessons, every question reviewed.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import Link from "next/link"
import { ArrowRight, CheckCircle2, ChevronDown, CircleDashed, XCircle } from "lucide-react"
import type { InterviewReview, InterviewSession, RoundKey, Verdict } from "@/domains/learning/api/interview-service"
import { Markdown } from "@/shared/ui/markdown/markdown"
import { OptionText, QuestionText } from "@/shared/ui/markdown/question-text"

export const ROUND_LABELS: Record<RoundKey, string> = {
  quick: "Quick questions",
  fill: "Fill in the blank",
  explain: "Explain",
  coding: "Coding",
}

const VERDICTS: Record<Verdict, { title: string; body: string }> = {
  ready: { title: "Interview ready", body: "You know this material well. Finish more lessons to widen what you can be asked." },
  close: { title: "Nearly there", body: "A solid base with a few gaps. Go over the lessons below and try again." },
  practice: { title: "Needs more practice", body: "You know parts of this. Reread the lessons below before the next interview." },
  revise: { title: "Revise first", body: "Go back to the lessons below, then take the interview again. That is what practice is for." },
}

const PANEL = "rounded-2xl border border-outline-variant/20 bg-surface-container-low p-5 sm:p-6"
const barTone = (score: number) => (score >= 70 ? "bg-primary" : score >= 40 ? "bg-amber-400" : "bg-red-400")

function Bar({ label, score }: { label: string; score: number }) {
  return (
    <div>
      <div className="mb-1.5 flex justify-between gap-3 text-sm">
        <span className="min-w-0 text-on-surface">{label}</span>
        <span className="font-mono text-on-surface-variant">{score}%</span>
      </div>
      <div className="h-2 overflow-hidden rounded-full bg-surface-container-high">
        <div className={`h-full rounded-full ${barTone(score)}`} style={{ width: `${score}%` }} />
      </div>
    </div>
  )
}

function Review({ item, number }: { item: InterviewReview; number: number }) {
  const Icon = item.score >= 70 ? CheckCircle2 : item.score >= 35 ? CircleDashed : XCircle
  const tone = item.score >= 70 ? "text-primary" : item.score >= 35 ? "text-amber-300" : "text-red-300"
  const written = item.kind === "explain" || item.kind === "coding"
  return (
    <details className="group rounded-xl border border-outline-variant/20 bg-surface-container-high">
      <summary className="flex cursor-pointer list-none items-center gap-3 px-4 py-3.5 [&::-webkit-details-marker]:hidden">
        <Icon className={`h-5 w-5 shrink-0 ${tone}`} aria-label={item.score >= 70 ? "Right" : item.score >= 35 ? "Partly right" : "Wrong"} />
        <span className="min-w-0 flex-1 truncate text-sm font-medium text-on-surface">
          {number}. {item.prompt.replace(/```[\s\S]*?```/g, "").replace(/`/g, "").trim()}
        </span>
        {written && <span className="shrink-0 font-mono text-xs text-on-surface-variant">{item.score}%</span>}
        <ChevronDown className="h-4 w-4 shrink-0 text-on-surface-variant transition-transform group-open:rotate-180" />
      </summary>
      <div className="space-y-4 border-t border-outline-variant/15 px-4 py-4 text-sm leading-relaxed text-on-surface">
        <QuestionText>{item.prompt}</QuestionText>
        {item.claim !== null && <p><span className="text-on-surface-variant">The answer you judged: </span><OptionText>{item.claim}</OptionText></p>}
        <div>
          <p className="mb-1 text-xs font-semibold text-on-surface-variant">Your answer</p>
          {item.skipped
            ? <p className="text-on-surface-variant">You skipped this one.</p>
            : item.kind === "coding"
              ? <Markdown explainable={false}>{`\`\`\`${item.language ?? "text"}\n${item.response}\n\`\`\``}</Markdown>
              : <p className="whitespace-pre-wrap break-words"><OptionText>{item.response ?? ""}</OptionText></p>}
        </div>
        {item.feedback && <div><p className="mb-1 text-xs font-semibold text-on-surface-variant">Feedback</p><QuestionText>{item.feedback}</QuestionText></div>}
        {item.answer && <div><p className="mb-1 text-xs font-semibold text-on-surface-variant">Right answer</p><OptionText>{item.answer}</OptionText></div>}
        {item.explanation && <div><p className="mb-1 text-xs font-semibold text-on-surface-variant">Why</p><QuestionText>{item.explanation}</QuestionText></div>}
        {item.key_points.length > 0 && !item.follow_up && (
          <div>
            <p className="mb-1 text-xs font-semibold text-on-surface-variant">A full answer covers</p>
            <ul className="list-disc space-y-1 pl-5">{item.key_points.map((p) => <li key={p}><OptionText>{p}</OptionText></li>)}</ul>
          </div>
        )}
        <Link href={`/learn/lessons/${item.lesson_id}`} className="inline-flex items-center gap-1.5 font-semibold text-primary hover:underline">
          From the lesson: {item.lesson_title} <ArrowRight className="h-4 w-4 shrink-0" />
        </Link>
      </div>
    </details>
  )
}

export function InterviewReport({ session }: { session: InterviewSession }) {
  if (session.legacy) {
    return (
      <div className="space-y-5">
        <section className={PANEL}>
          <h2 className="text-xl font-bold text-on-surface">{session.subject}: {session.score ?? "–"}/100</h2>
          <p className="mt-2 whitespace-pre-wrap text-sm leading-relaxed text-on-surface-variant">{session.feedback}</p>
        </section>
        <section className={`${PANEL} space-y-3`}>
          {session.transcript.map((m, i) => (
            <p key={i} className="whitespace-pre-wrap text-sm text-on-surface">
              <span className="font-semibold text-on-surface-variant">{m.role === "user" ? "You: " : "Interviewer: "}</span>{m.content}
            </p>
          ))}
        </section>
      </div>
    )
  }

  const verdict = VERDICTS[session.verdict ?? "revise"]
  const weak = session.topics.filter((t) => t.score < 70)
  return (
    <div className="space-y-5">
      <section className={`${PANEL} flex flex-wrap items-center gap-x-8 gap-y-4`}>
        <p className="font-bold text-on-surface" aria-label={`Score ${session.score} out of 100`}>
          <span className="text-6xl tabular-nums text-primary">{session.score}</span>
          <span className="text-xl text-on-surface-variant">/100</span>
        </p>
        <div className="min-w-0 flex-1 basis-60">
          <p className="text-sm text-on-surface-variant">{session.subject}</p>
          <h2 className="text-2xl font-bold text-on-surface">{verdict.title}</h2>
          <p className="mt-1 text-sm leading-relaxed text-on-surface-variant">
            {weak.length ? verdict.body : "No weak lesson in this interview. Finish more lessons to widen what you can be asked."}
          </p>
        </div>
      </section>

      <div className="grid gap-5 md:grid-cols-2">
        <section className={`${PANEL} space-y-4`}>
          <h3 className="font-bold text-on-surface">Score by round</h3>
          {session.rounds.map((r) => <Bar key={r.key} label={ROUND_LABELS[r.key]} score={r.score ?? 0} />)}
        </section>
        <section className={PANEL}>
          <h3 className="mb-3 font-bold text-on-surface">{weak.length ? "Revise these lessons" : "Lessons you were asked about"}</h3>
          <ul className="space-y-1">
            {(weak.length ? weak : session.topics).map((t) => (
              <li key={t.lesson_id}>
                <Link href={`/learn/lessons/${t.lesson_id}`} className="flex min-h-11 items-center justify-between gap-3 rounded-lg px-3 py-2 text-sm text-on-surface hover:bg-surface-container-high">
                  <span className="min-w-0">{t.title}</span>
                  <span className="flex shrink-0 items-center gap-2 font-mono text-on-surface-variant">{t.score}% <ArrowRight className="h-4 w-4 text-primary" /></span>
                </Link>
              </li>
            ))}
          </ul>
        </section>
      </div>

      <section className="space-y-2.5">
        <h3 className="font-bold text-on-surface">Every question, with its answer</h3>
        {session.items.map((item, i) => <Review key={item.id} item={item} number={i + 1} />)}
      </section>
      <p className="text-xs text-on-surface-variant">Explanations and code are marked by AI, so a score can be a little off. This is practice, not a prediction of a real interview.</p>
    </div>
  )
}
