/*
 * Praxis924 — Topic Practice detail: one skill's challenges in the ratified S4 order
 * (unsolved-first → difficulty → deterministic). Launches into the existing full-screen
 * practice workspace with the challenge preselected. Read-only; copy from lib/practice-framing.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect, useState } from "react"
import Link from "next/link"
import { useParams } from "next/navigation"
import { ArrowLeft, CheckCircle2, ChevronRight, Circle, HelpCircle, Loader2 } from "lucide-react"
import { practiceService, PracticeTopic } from "@/domains/learning/api/practice-service"
import { framingLine, rungBadge, whyLines } from "@/domains/learning/lib/practice-framing"
import { useAuthStore } from "@/shared/session/use-auth-store"
import { GuestWall } from "@/domains/identity/components/guest-wall"

const DIFF_CLASSES: Record<string, string> = {
  Easy: "text-primary",
  Medium: "text-tertiary",
  Hard: "text-error",
}

export default function PracticeTopicPage() {
  const params = useParams()
  const skillId = params.skillId as string
  const token = useAuthStore((s) => s.token)

  const [topic, setTopic] = useState<PracticeTopic | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [whyOpen, setWhyOpen] = useState(false)

  const [mounted, setMounted] = useState(false)
  useEffect(() => { setMounted(true) }, [])

  useEffect(() => {
    if (!token || !skillId) { setLoading(false); return }
    practiceService.topic(skillId)
      .then(setTopic)
      .catch(() => setError("Couldn't load this topic — it may not exist."))
      .finally(() => setLoading(false))
  }, [token, skillId])

  if (!mounted) {
    return <div className="flex justify-center py-16"><Loader2 className="w-6 h-6 animate-spin text-primary" /></div>
  }
  if (!token) {
    return (
      <GuestWall
        feature="Topic Practice"
        description="Practice coding challenges by competency — ordered around what your evidence says you need next."
      />
    )
  }
  if (loading) {
    return <div className="flex justify-center py-16"><Loader2 className="w-6 h-6 animate-spin text-primary" /></div>
  }
  if (error || !topic) {
    return (
      <div className="max-w-3xl mx-auto px-4 py-10 text-center">
        <p className="text-sm text-error">{error ?? "Topic not found."}</p>
        <Link href="/practice" className="inline-flex items-center gap-1.5 mt-4 text-sm font-bold text-primary">
          <ArrowLeft className="w-4 h-4" /> All practice topics
        </Link>
      </div>
    )
  }

  const badge = rungBadge(topic.skill)

  return (
    <div className="max-w-3xl mx-auto px-4 py-6 sm:py-8">
      <Link href="/practice" className="inline-flex items-center gap-1.5 text-sm text-on-surface-variant hover:text-on-surface transition-colors">
        <ArrowLeft className="w-4 h-4" /> All topics
      </Link>

      <div className="mt-4 flex items-start justify-between gap-3 flex-wrap">
        <div className="min-w-0">
          <h1 className="text-2xl font-black text-on-surface">{topic.skill.name}</h1>
          <p className="text-sm text-on-surface-variant mt-1">{framingLine(topic.skill)}</p>
        </div>
        <span className="shrink-0 px-2.5 py-1 rounded-full text-xs font-bold bg-surface-container text-on-surface-variant">
          {badge.label}
        </span>
      </div>

      <button
        type="button"
        onClick={() => setWhyOpen((v) => !v)}
        className="mt-2 inline-flex items-center gap-1 text-xs text-on-surface-variant hover:text-on-surface transition-colors"
      >
        <HelpCircle className="w-3.5 h-3.5" /> Why this framing?
      </button>
      {whyOpen && (
        <ul className="mt-2 text-xs text-on-surface-variant bg-surface-container rounded-xl p-3 space-y-1">
          {whyLines(topic.skill).map((line) => <li key={line}>• {line}</li>)}
        </ul>
      )}

      <div className="mt-6 space-y-3">
        {topic.challenges.map((c) => (
          <Link
            key={c.challenge_id}
            href={`/practice/${c.lesson_id}?challenge=${c.challenge_id}`}
            className={`flex items-center gap-3 rounded-2xl border border-outline-variant bg-surface p-4 hover:border-primary transition-colors ${c.solved ? "opacity-70" : ""}`}
          >
            {c.solved
              ? <CheckCircle2 className="w-5 h-5 shrink-0 text-primary" />
              : <Circle className="w-5 h-5 shrink-0 text-outline" />}
            <div className="min-w-0 flex-1">
              <p className="font-bold text-on-surface truncate">{c.title}</p>
              <p className="text-xs text-on-surface-variant mt-0.5 truncate">
                <span className={`font-bold ${DIFF_CLASSES[c.difficulty] ?? ""}`}>{c.difficulty}</span>
                {" · "}{c.lesson_title}
                {c.attempts > 0 && <> {" · "}{c.attempts} attempt{c.attempts === 1 ? "" : "s"}</>}
              </p>
            </div>
            <ChevronRight className="w-4 h-4 shrink-0 text-on-surface-variant" />
          </Link>
        ))}
        {topic.challenges.length === 0 && (
          <p className="text-sm text-on-surface-variant">No challenges available for this topic yet.</p>
        )}
      </div>
    </div>
  )
}
