/*
 * Praxis924 — Lucy's Mentor Dashboard section (Lucy Everywhere S3, ADR 0023).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 *
 * Renders `GET /mentor/home`: the weekly narrative (measured facts, never deltas),
 * the D-4 technology-readiness card ("based on N measured skills" — Article V: absent
 * below the evidence floor, never a fake number), and the deterministic weekly digest
 * (absent at zero attempts — a guilt-free absence, not a zero row). Silent-absent on
 * any fetch failure: the dashboard renders exactly as before. Copy from lib/lucy-voice.
 */
"use client"

import Link from "next/link"
import { useEffect, useState } from "react"
import { TrendingUp, Gauge, CalendarDays, ChevronRight } from "lucide-react"

import { mentorService, MentorHome } from "../services/mentor-service"
import { useAuthStore } from "../store/use-auth-store"
import { MENTOR_HOME, MENTOR_NOTES, narrativeAdvanced, narrativeNeeds } from "../lib/lucy-voice"
import { LucyMark } from "./lucy-mark"

export function useMentorHome(): MentorHome | null {
  const token = useAuthStore((s) => s.token)
  const [home, setHome] = useState<MentorHome | null>(null)
  useEffect(() => {
    if (!token) return
    let alive = true
    mentorService
      .home()
      .then((h) => { if (alive) setHome(h) })
      .catch(() => { /* silent-absent: Lucy never breaks the dashboard */ })
    return () => { alive = false }
  }, [token])
  return home
}

/** The weekly narrative — reused on /progress so the story is consistent (Article VI). */
export function LucyNarrative({ home }: { home: MentorHome | null }) {
  if (!home) return null
  const { advanced, needs_evidence } = home.narrative
  if (advanced.length === 0 && needs_evidence.length === 0) return null
  return (
    <div className="rounded-2xl border border-[#3a4a40]/30 bg-[#18221d] p-4 sm:p-5">
      <div className="flex items-center gap-2 mb-2.5">
        <TrendingUp className="w-4 h-4 text-primary" />
        <h3 className="text-sm font-bold text-on-surface">{MENTOR_HOME.narrativeHeading}</h3>
      </div>
      <ul className="space-y-2">
        {advanced.map((a) => (
          <li key={a.skill_id} className="text-sm text-on-surface">
            {narrativeAdvanced(a.name, a.correct_attempts)}
          </li>
        ))}
        {needs_evidence.map((n) => (
          <li key={n.skill_id} className="text-sm text-on-surface-variant">
            {narrativeNeeds(n.name)}{" "}
            <Link
              href={`/practice/topics/${n.skill_id}`}
              className="inline-flex items-center gap-0.5 text-primary font-semibold hover:underline"
            >
              {MENTOR_HOME.practiceCta}
              <ChevronRight className="w-3.5 h-3.5" />
            </Link>
          </li>
        ))}
      </ul>
    </div>
  )
}

/** The full Mentor Dashboard section: narrative + readiness + digest. */
export function LucyMentorHome() {
  const home = useMentorHome()
  if (!home) return null
  const { readiness, digest } = home
  const empty =
    !readiness && !digest &&
    home.narrative.advanced.length === 0 && home.narrative.needs_evidence.length === 0
  // Mentor Notes (owner IA pass): a zero-evidence learner gets the honest empty
  // card, not silence — the place where patterns will appear is visible from day
  // one, and the line explains WHY it is empty (evidence, not neglect).
  if (empty)
    return (
      <section className="rounded-2xl border border-[#3a4a40]/30 bg-[#18221d] p-4 sm:p-5" data-testid="mentor-notes-empty">
        <div className="flex items-center gap-2 mb-1.5">
          <LucyMark size={18} />
          <h3 className="text-sm font-bold text-on-surface">{MENTOR_NOTES.heading}</h3>
        </div>
        <p className="text-sm text-on-surface-variant">{MENTOR_NOTES.empty}</p>
      </section>
    )

  return (
    <section className="space-y-4" data-testid="lucy-mentor-home">
      <LucyNarrative home={home} />

      {(readiness || digest) && (
        <div className="grid gap-4 sm:grid-cols-2">
          {readiness && (
            <div className="rounded-2xl border border-primary/20 bg-gradient-to-br from-[#18221d] to-[#132a22] p-4 sm:p-5">
              <div className="flex items-center gap-2">
                <Gauge className="w-4 h-4 text-primary" />
                <h3 className="text-sm font-bold text-on-surface">
                  {MENTOR_HOME.readinessTitle(readiness.technology)}
                </h3>
              </div>
              <p className="text-3xl font-extrabold text-on-surface mt-2 tabular-nums">
                {Math.round(readiness.value * 100)}%
              </p>
              <p className="text-xs text-on-surface-variant mt-1">
                {MENTOR_HOME.readinessBasis(readiness.skill_count)}
              </p>
            </div>
          )}

          {digest && (
            <div className="rounded-2xl border border-[#3a4a40]/30 bg-[#18221d] p-4 sm:p-5">
              <div className="flex items-center gap-2">
                <CalendarDays className="w-4 h-4 text-primary" />
                <h3 className="text-sm font-bold text-on-surface">{MENTOR_HOME.digestHeading}</h3>
              </div>
              <dl className="mt-2.5 grid grid-cols-2 gap-x-4 gap-y-1.5 text-sm">
                <DigestRow label="Attempts" value={digest.attempts} />
                <DigestRow label="Correct" value={digest.correct} />
                <DigestRow label="Challenges passed" value={digest.challenges_passed} />
                <DigestRow label="Skills practiced" value={digest.skills_practiced} />
                <DigestRow label="Active days" value={digest.active_days} />
              </dl>
            </div>
          )}
        </div>
      )}
    </section>
  )
}

function DigestRow({ label, value }: { label: string; value: number }) {
  return (
    <div className="flex items-baseline justify-between gap-2 min-w-0">
      <dt className="text-on-surface-variant truncate">{label}</dt>
      <dd className="font-bold text-on-surface tabular-nums">{value}</dd>
    </div>
  )
}
