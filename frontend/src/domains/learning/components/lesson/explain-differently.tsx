/*
 * Praxis924 — "Explain in simpler words": one lesson block said another way, right under it.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect, useRef, useState } from "react"
import Link from "next/link"
import { Loader2, Sparkles } from "lucide-react"
import { useLanguage } from "@/shared/lib/i18n"
import { useAuthStore } from "@/shared/session/use-auth-store"
import { Markdown } from "@/shared/ui/markdown/markdown"
import {
  explainError, explainService, type Explanation, type ExplainStyle,
} from "../../api/explain-service"

// The server can also do "analogy" and "example", but their answers did not pass the review
// (REVIEWED_MODELS in explanation_service.py). When one does, give it a button here.
const STYLE: ExplainStyle = "simpler"

const SMALL = "inline-flex min-h-11 items-center px-2 text-xs font-semibold text-on-surface-variant transition-colors hover:text-primary sm:min-h-9"

type Shown = { style: ExplainStyle; answer?: Explanation; error?: { message: string; retry: boolean } }

export function ExplainDifferently({
  lessonId, blockId, onReport,
}: {
  lessonId: string
  blockId: string
  onReport?: (note: string) => void
}) {
  const language = useLanguage()
  const isAuthed = useAuthStore((s) => !!s.token)
  const isAdmin = useAuthStore((s) => s.user?.role === "admin")
  const [open, setOpen] = useState(false)
  const [shown, setShown] = useState<Shown | null>(null)
  // Styles already read are shown again at once.
  const answers = useRef<Partial<Record<ExplainStyle, Explanation>>>({})
  const running = useRef<AbortController | null>(null)
  const box = useRef<HTMLDivElement>(null)
  useEffect(() => () => running.current?.abort(), [])

  const target = (style: ExplainStyle) => ({ block_id: blockId, style, language })

  const ask = async (style: ExplainStyle) => {
    running.current?.abort()
    const saved = answers.current[style]
    if (saved) return setShown({ style, answer: saved })
    const ctrl = new AbortController()
    running.current = ctrl
    setShown({ style })
    try {
      const answer = await explainService.explain(lessonId, target(style), ctrl.signal)
      answers.current[style] = answer
      if (!ctrl.signal.aborted) setShown({ style, answer })
    } catch (err) {
      if (!ctrl.signal.aborted) setShown({ style, error: explainError(err) })
    }
  }

  const hide = () => {
    running.current?.abort()
    setOpen(false)
    setShown(null)
    // Closing a tall box must not leave the learner somewhere below their paragraph.
    requestAnimationFrame(() => box.current?.scrollIntoView({ block: "nearest" }))
  }

  /** Admin: forget the saved answer for everyone, and maybe ask for a new one. */
  const remove = async (style: ExplainStyle, again: boolean) => {
    try {
      await explainService.remove(lessonId, target(style))
    } catch (err) {
      return setShown({ style, error: explainError(err) })
    }
    delete answers.current[style]
    if (again) ask(style)
    else hide()
  }

  if (!open) {
    return (
      <div ref={box} id={`explain-${blockId}`}>
        <button type="button" onClick={() => { setOpen(true); if (isAuthed) ask(STYLE) }} className={`${SMALL} -ml-2 gap-1.5`}>
          <Sparkles className="h-3.5 w-3.5" /> Explain in simpler words
        </button>
      </div>
    )
  }

  if (!isAuthed) {
    return (
      <p className="py-2 text-sm text-on-surface-variant">
        <Link href="/register" className="font-semibold text-primary hover:underline">Create a free account</Link>
        {" "}to have this part explained another way.
      </p>
    )
  }

  return (
    <div ref={box} className="mt-3 rounded-xl border border-primary/25 bg-[#18221d] p-3 sm:p-4">
      <div aria-live="polite">
        {shown && !shown.answer && !shown.error && (
          <p className="flex items-center gap-2 text-sm text-on-surface-variant">
            <Loader2 className="h-4 w-4 animate-spin text-primary" /> Writing it in simpler words…
          </p>
        )}
        {shown?.error && (
          <p className="flex flex-wrap items-center gap-x-2 text-sm text-on-surface-variant">
            {shown.error.message}
            {shown.error.retry && (
              <button type="button" onClick={() => ask(shown.style)} className="min-h-11 font-semibold text-primary hover:underline">
                Try again
              </button>
            )}
          </p>
        )}
        {shown?.answer && (
          <div className="max-h-72 overflow-y-auto sm:max-h-none">
            <Markdown untrusted>{shown.answer.text}</Markdown>
          </div>
        )}
      </div>

      {shown?.answer && (
        <p className="mt-3 text-xs text-on-surface-variant">AI-generated. It may contain mistakes.</p>
      )}
      <div className="-ml-2 mt-1 flex flex-wrap items-center gap-x-2">
        <button type="button" onClick={hide} className={SMALL}>Hide</button>
        {shown?.answer && (
          <>
            {onReport && (
              <button
                type="button"
                onClick={() => onReport(`AI explanation "${shown.style}" (${language}), block ${blockId}: `)}
                className={SMALL}
              >
                Report
              </button>
            )}
            <a
              href={`/chat?lesson_id=${lessonId}&from=lesson&block=${blockId}&style=${shown.style}&lang=${language}`}
              className={`${SMALL} !text-primary`}
            >
              Ask Lucy
            </a>
          </>
        )}
      </div>

      {isAdmin && shown?.answer && (
        <div className="mt-2 flex flex-wrap items-center gap-x-2 border-t border-[#3a4a40]/30 pt-2 text-xs text-on-surface-variant">
          <span>
            Admin: {shown.answer.model ?? "unknown model"} · prompt {shown.answer.prompt_version}
            {shown.answer.created_at && ` · ${new Date(shown.answer.created_at).toLocaleString()}`}
          </span>
          <button type="button" onClick={() => remove(shown.style, false)} className={SMALL}>Remove for everyone</button>
          <button type="button" onClick={() => remove(shown.style, true)} className={SMALL}>Write again</button>
        </div>
      )}
    </div>
  )
}
