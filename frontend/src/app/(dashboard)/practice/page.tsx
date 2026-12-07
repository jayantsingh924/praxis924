/*
 * Praxis924 — Topic Practice index: skill-first practice discovery (Practice Engine V2).
 * Read-only surface under the ratified Recommendation Policy: copy comes ONLY from
 * lib/practice-framing (TP-4); a zero-evidence learner sees the full catalogue in
 * exploratory framing, never a blank screen (TP-9/E3).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect, useState } from "react"
import Link from "next/link"
import { Loader2, Dumbbell, ChevronRight, HelpCircle, CheckCircle2 } from "lucide-react"
import { practiceService, PracticeSkill } from "@/domains/learning/api/practice-service"
import { EXPLORE_HEADER, framingLine, rungBadge, whyLines } from "@/domains/learning/lib/practice-framing"
import { useAuthStore } from "@/shared/session/use-auth-store"
import { GuestWall } from "@/domains/identity/components/guest-wall"
import { LucyCompactCard } from "@/domains/mentor/components/lucy-compact-card"

const TONE_CLASSES: Record<string, string> = {
  neutral: "bg-surface-container text-on-surface-variant",
  info: "bg-secondary-container text-on-secondary-container",
  good: "bg-primary-container text-on-primary-container",
  great: "bg-tertiary-container text-on-tertiary-container",
}

function SkillCard({ skill }: { skill: PracticeSkill }) {
  const [whyOpen, setWhyOpen] = useState(false)
  const badge = rungBadge(skill)
  return (
    <div className="rounded-2xl border border-outline-variant bg-surface p-4 sm:p-5 flex flex-col gap-3">
      <div className="flex items-start justify-between gap-3 flex-wrap">
        <div className="min-w-0">
          <h3 className="font-bold text-on-surface truncate">{skill.name}</h3>
          <p className="text-sm text-on-surface-variant mt-1">{framingLine(skill)}</p>
        </div>
        <span className={`shrink-0 px-2.5 py-1 rounded-full text-xs font-bold ${TONE_CLASSES[badge.tone]}`}>
          {badge.label}
        </span>
      </div>

      <div className="flex items-center gap-4 text-xs text-on-surface-variant flex-wrap">
        <span className="inline-flex items-center gap-1">
          <Dumbbell className="w-3.5 h-3.5" /> {skill.eligible_challenges} challenge{skill.eligible_challenges === 1 ? "" : "s"}
        </span>
        {skill.solved_challenges > 0 && (
          <span className="inline-flex items-center gap-1 text-primary">
            <CheckCircle2 className="w-3.5 h-3.5" /> {skill.solved_challenges} solved
          </span>
        )}
        <button
          type="button"
          onClick={() => setWhyOpen((v) => !v)}
          className="inline-flex items-center gap-1 hover:text-on-surface transition-colors"
        >
          <HelpCircle className="w-3.5 h-3.5" /> Why am I seeing this?
        </button>
      </div>

      {whyOpen && (
        <ul className="text-xs text-on-surface-variant bg-surface-container rounded-xl p-3 space-y-1">
          {whyLines(skill).map((line) => (
            <li key={line}>• {line}</li>
          ))}
        </ul>
      )}

      <Link
        href={`/practice/topics/${skill.skill_id}`}
        className="inline-flex items-center justify-center gap-1.5 mt-1 px-4 py-2 rounded-xl text-sm font-bold bg-primary-container text-on-primary-container hover:bg-primary transition-all active:scale-[0.99]"
      >
        Practice this topic <ChevronRight className="w-4 h-4" />
      </Link>
    </div>
  )
}

export default function PracticeIndexPage() {
  const token = useAuthStore((s) => s.token)
  const [skills, setSkills] = useState<PracticeSkill[] | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const [mounted, setMounted] = useState(false)
  useEffect(() => { setMounted(true) }, [])

  useEffect(() => {
    if (!token) { setLoading(false); return }
    practiceService.skillsIndex()
      .then((idx) => setSkills(idx.skills))
      .catch(() => setError("Couldn't load practice topics — please try again."))
      .finally(() => setLoading(false))
  }, [token])

  if (!mounted) {
    return <div className="flex justify-center py-16"><Loader2 className="w-6 h-6 animate-spin text-primary" /></div>
  }
  if (!token) {
    return (
      <GuestWall
        feature="Topic Practice"
        description="Practice coding challenges by competency — ordered around what your evidence says you need next."
        bullets={[
          "Pick a skill, not a lesson — challenges come to you",
          "Honest state: the system only claims what your evidence supports",
          "Every recommendation explains itself",
        ]}
      />
    )
  }
  if (loading) {
    return <div className="flex justify-center py-16"><Loader2 className="w-6 h-6 animate-spin text-primary" /></div>
  }

  const noEvidenceAnywhere = (skills ?? []).every((s) => s.attempts === 0)

  return (
    <div className="max-w-3xl mx-auto px-4 py-6 sm:py-8">
      {/* S4-2: the mentor's thread, framed for practice (evidence framing). */}
      <LucyCompactCard surface="practice" className="mb-5" />

      <h1 className="text-2xl font-black text-on-surface">Practice by topic</h1>
      <p className="text-sm text-on-surface-variant mt-1">
        {noEvidenceAnywhere
          ? EXPLORE_HEADER
          : "Pick a competency — challenges are ordered so the most useful one comes first."}
      </p>

      {error && <p className="mt-6 text-sm text-error">{error}</p>}

      {skills && skills.length === 0 && !error && (
        <p className="mt-6 text-sm text-on-surface-variant">
          No practice topics are available yet — new curricula light this page up automatically.
        </p>
      )}

      <div className="mt-6 grid grid-cols-1 sm:grid-cols-2 gap-4">
        {(skills ?? []).map((s) => <SkillCard key={s.skill_id} skill={s} />)}
      </div>
    </div>
  )
}
