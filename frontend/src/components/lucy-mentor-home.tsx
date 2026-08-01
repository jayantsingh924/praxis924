/*
 * Praxis924 — Lucy's Mentor Dashboard section (Lucy Everywhere S3, ADR 0023).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 *
 * Renders `GET /mentor/home`: the weekly narrative (measured facts, never deltas),
 * the D-4 technology-readiness card ("based on N measured skills" — Article V: absent
 * below the evidence floor, never a fake number), and the deterministic weekly digest
 * (absent at zero attempts — a guilt-free absence, not a zero row). Silent-absent on
 * any fetch failure: the dashboard renders exactly as before. Copy from lib/lucy-voice.
 *
 * ADR 0024 Slice 2 — MENTOR NOTES SPEAK. The card that was an honest empty shell now
 * narrates the Observation Engine: one continuous Lucy narration over the learner's
 * active observations (opener → notes → joint next step), governed by the five stance
 * laws (Voice Guide §7). The engine decided (D1, deterministic, backend); this file
 * only renders and speaks. Every note is dismissable (C4 refusal) and can answer
 * "based on what?" (D8 — the server-authored statement_seed + evidence volume).
 */
"use client"

import Link from "next/link"
import { useEffect, useMemo, useState } from "react"
import { TrendingUp, Gauge, ChevronRight, X } from "lucide-react"

import { mentorService, MentorHome, MentorObservation, MentorRecommendation } from "../services/mentor-service"
import { useAuthStore } from "../store/use-auth-store"
import {
  MENTOR_HOME, MENTOR_NOTES, MENTOR_NOTES_CTA, narrativeAdvanced, narrativeNeeds,
  narrateMentorNotes, confidenceLabel,
} from "../lib/lucy-voice"
import { readSeen, markSeen } from "../lib/motion-experiment"
import { LucyMark } from "./lucy-mark"
// The weekly digest card ("Attempts 1 / Correct 1 / …") is GONE — owner: those are
// LMS stats, not the learner model; a number row answers no mentor question. The
// narrative (observations) and readiness (diagnosis) stay; raw counts do not.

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

/** The weekly narrative — reused on /progress so the story is consistent (Article VI).
 *  `omitSkillIds` (D6 role separation, owner review 2026-07-30): when Mentor Notes is
 *  already SPEAKING about a skill on the same page, this card must not repeat its
 *  needs-evidence line + CTA — each surface has its own responsibility. */
export function LucyNarrative({ home, omitSkillIds }: { home: MentorHome | null; omitSkillIds?: string[] }) {
  if (!home) return null
  const omit = new Set(omitSkillIds ?? [])
  const { advanced } = home.narrative
  const needs_evidence = home.narrative.needs_evidence.filter((n) => !omit.has(n.skill_id))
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

/* ── Mentor Notes — the Observation Engine, narrated (ADR 0024 Slice 2) ──
 *
 * SYNTHESIS PASS (owner review 2026-07-30): the first version enumerated one line per
 * observation and read as printed database rows. Now the card speaks ONE thought
 * (narrateMentorNotes: narrative → single-focus insight → joint next step), with ONE
 * action under it. The evidence — every underlying observation's canonical claim,
 * volume, confidence, and its dismiss control — lives behind a single "based on
 * what?" (law 4: effortless by default, accountable on demand; C4 refusal stays one
 * tap deep, never removed). */

function useMentorNotes() {
  const token = useAuthStore((s) => s.token)
  const [obs, setObs] = useState<MentorObservation[] | null>(null)
  const [recs, setRecs] = useState<MentorRecommendation[] | null>(null)
  useEffect(() => {
    if (!token) return
    let alive = true
    // Both endpoints refresh server-side first (idempotent), so the two calls agree
    // on the evidence as of now.
    mentorService.observations()
      .then((o) => { if (alive) setObs(o.observations) })
      .catch(() => { /* silent-absent */ })
    mentorService.recommendations()
      .then((r) => { if (alive) setRecs(r.recommendations) })
      .catch(() => { /* silent-absent */ })
    return () => { alive = false }
  }, [token])
  return { obs, setObs, recs }
}

function MentorNotesCard({
  obs, recs, fresh, onDismiss,
}: {
  obs: MentorObservation[]
  recs: MentorRecommendation[] | null
  fresh: boolean
  onDismiss: (id: string) => void
}) {
  const [basisOpen, setBasisOpen] = useState(false)

  const top = recs?.[0] ?? null
  const narration = useMemo(() => narrateMentorNotes(obs, top), [obs, top])
  if (narration.lines.length === 0) return null

  return (
    <div
      className={`rounded-2xl border border-[#3a4a40]/30 bg-[#18221d] p-4 sm:p-5${fresh ? " motion-soft" : ""}`}
      data-testid="mentor-notes"
    >
      <div className="flex items-center gap-2 mb-2.5">
        <LucyMark size={18} />
        <h3 className="text-sm font-bold text-on-surface">{MENTOR_NOTES.heading}</h3>
      </div>

      {/* One thought, a few short lines — never a list of observations. */}
      <div className="space-y-1.5">
        {narration.lines.map((line, i) => (
          <p key={i} className="text-sm text-on-surface">{line}</p>
        ))}
      </div>

      <div className="mt-3 flex flex-wrap items-center gap-3">
        {narration.focusSkillId && (
          <Link
            href={`/practice/topics/${narration.focusSkillId}`}
            className="px-3.5 py-2 rounded-lg bg-primary-container text-on-primary-container font-bold text-xs hover:bg-primary transition-colors"
          >
            {MENTOR_NOTES_CTA}
          </Link>
        )}
        <button
          type="button"
          onClick={() => setBasisOpen((v) => !v)}
          className="text-[11px] font-semibold text-on-surface-variant/60 hover:text-primary transition-colors"
        >
          {basisOpen ? MENTOR_NOTES.basisClose : MENTOR_NOTES.basis}
        </button>
      </div>

      {/* D8, on request: every active observation behind the narration — the engine's
          canonical claims (server-authored seeds, never re-generated here), evidence
          volume, carried confidence (C8), and per-observation dismissal (C4). */}
      {basisOpen && (
        <ul className="mt-2.5 space-y-1.5 border-l-2 border-[#3a4a40]/40 pl-3">
          {obs.map((o) => (
            <li key={o.id} className="flex items-start justify-between gap-2 text-[11px] text-on-surface-variant/80">
              <span className="min-w-0">
                {o.statement_seed} — {o.evidence_count}{" "}
                {o.evidence_count === 1 ? "attempt" : "attempts"} of evidence · {confidenceLabel(o.confidence)}
              </span>
              <button
                type="button"
                onClick={() => onDismiss(o.id)}
                title={MENTOR_NOTES.dismissTitle}
                aria-label={MENTOR_NOTES.dismissTitle}
                className="shrink-0 mt-0.5 text-on-surface-variant/50 hover:text-red-300 transition-colors"
              >
                <X className="w-3 h-3" />
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

/** The full Mentor Dashboard section: mentor notes + narrative + readiness. */
export function LucyMentorHome() {
  const home = useMentorHome()
  const { obs, setObs, recs } = useMentorNotes()
  const userId = useAuthStore((s) => s.user?.id)

  // Motion experiment (owner, 2026-07-30): the section fades in ONLY when Lucy
  // has something to say that this learner hasn't seen yet — new narrative
  // content or a moved readiness figure. An unchanged dashboard renders
  // statically: motion here MEANS "new", so it must never fire on a mere reload.
  // The signature is everything the copy is derived from; read is render-time
  // (client-only — `home` arrives post-mount), the seen-mark is an effect so
  // StrictMode's double render can't swallow the flag.
  const signature = useMemo(() => {
    if (!home) return null
    return JSON.stringify([
      home.narrative.advanced.map((a) => [a.skill_id, a.correct_attempts]),
      home.narrative.needs_evidence.map((n) => n.skill_id),
      home.readiness
        ? [home.readiness.technology, Math.round(home.readiness.value * 100), home.readiness.skill_count]
        : null,
    ])
  }, [home])
  const seenKey = userId ? `praxis924:motion:notes:${userId}` : null
  // First-ever content counts as new — it IS Lucy's first note to this learner.
  const fresh = useMemo(
    () => !!seenKey && !!signature && readSeen(seenKey) !== signature,
    [seenKey, signature],
  )
  useEffect(() => {
    if (seenKey && signature) markSeen(seenKey, signature)
  }, [seenKey, signature])

  // The notes card has its own freshness: it softly appears only when the SET of
  // active observations changed since this learner last looked.
  const notesSig = useMemo(() => (obs ? JSON.stringify(obs.map((o) => o.id).sort()) : null), [obs])
  const notesKey = userId ? `praxis924:motion:notes-card:${userId}` : null
  const notesFresh = useMemo(
    () => !!notesKey && !!notesSig && readSeen(notesKey) !== notesSig,
    [notesKey, notesSig],
  )
  useEffect(() => {
    if (notesKey && notesSig) markSeen(notesKey, notesSig)
  }, [notesKey, notesSig])

  // C4 refusal, optimistic: the note leaves the narration immediately; the server
  // write makes it permanent. Best-effort — a failed dismiss resurfaces next load.
  const dismiss = (id: string) => {
    setObs((prev) => (prev ? prev.filter((o) => o.id !== id) : prev))
    mentorService.dismissObservation(id).catch(() => { /* resurfaces next load */ })
  }

  const hasNotes = (obs?.length ?? 0) > 0

  // D6 role separation: the skill the notes narration SPEAKS about must not also get
  // the narrative card's needs-evidence line + CTA on the same page. narrateMentorNotes
  // is pure — recomputing it here for the focus id costs nothing and adds no state.
  const spokenFocusId = useMemo(
    () => (obs && obs.length > 0 ? narrateMentorNotes(obs, recs?.[0] ?? null).focusSkillId : null),
    [obs, recs],
  )

  if (!home && !hasNotes) return null

  const readiness = home?.readiness ?? null
  const homeEmpty =
    !home ||
    (!home.readiness &&
      home.narrative.advanced.length === 0 && home.narrative.needs_evidence.length === 0)

  // Mentor Notes (owner IA pass): a zero-evidence learner gets the honest empty
  // card, not silence — the place where patterns will appear is visible from day
  // one, and the line explains WHY it is empty (evidence, not neglect).
  if (homeEmpty && !hasNotes)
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
    <section className={`space-y-4${fresh ? " motion-soft" : ""}`} data-testid="lucy-mentor-home">
      {hasNotes && obs && (
        <MentorNotesCard obs={obs} recs={recs} fresh={notesFresh} onDismiss={dismiss} />
      )}

      <LucyNarrative home={home} omitSkillIds={spokenFocusId ? [spokenFocusId] : undefined} />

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
    </section>
  )
}
