/*
 * Praxis924 — the Learning Map: the learner model, made visible.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * THE GATE THIS COMPONENT PASSES (owner, 2026-07-30 — binding for every new
 * component): it must answer at least one of —
 *   1. What did the system observe?     -> attempts & solved challenges per skill
 *   2. What does it now believe?        -> state + rung, verbatim from Mentor OS
 *   3. What should the learner do next? -> each row opens its practice topic
 *
 * This is the product's moat rendered as UI: not Lucy, not the LLM, not the
 * lessons — the LEARNER MODEL. Every value here is the frozen /practice/skills
 * contract verbatim (Article I: this component renders; the engine decided).
 *
 * HONESTY RULES:
 *  - No "LOCKED" rows: skill-dependency edges do not exist in the engine yet, so
 *    pretending some skills are locked would be a fabricated model claim. A skill
 *    with no evidence shows an empty bar and says so.
 *  - `provisional` is shown, never hidden — a claim below the assertion floor is
 *    labelled as one (C8: confidence is carried, not manufactured).
 *  - Silent-absent on fetch failure; renders nothing when no skills are tagged.
 */
"use client"

import Link from "next/link"
import { useEffect, useMemo, useState } from "react"
import { ChevronRight, Map as MapIcon } from "lucide-react"

import { practiceService, PracticeSkill } from "@/domains/learning/api/practice-service"
import { useAuthStore } from "@/shared/session/use-auth-store"
import { EVIDENCE_STRIP, LEARNING_MAP } from "../lib/lucy-voice"
import { readSeen, markSeen } from "../lib/motion-experiment"

/** The mastery ladder, rendered: silent=0, soft=1, firm=2, mastery=3 (of 3). */
const RUNG_FILL: Record<PracticeSkill["rung"], number> = {
  silent: 0,
  soft: 1,
  firm: 2,
  mastery: 3,
}

const STATE_COLOR: Record<PracticeSkill["state"], string> = {
  strong: "text-emerald-300",
  developing: "text-primary",
  weak: "text-amber-300",
  unknown: "text-on-surface-variant",
}

const MAX_ROWS = 10

export function LucyLearningMap() {
  const token = useAuthStore((s) => s.token)
  const userId = useAuthStore((s) => s.user?.id)
  const [skills, setSkills] = useState<PracticeSkill[] | null>(null)

  useEffect(() => {
    if (!token) return
    let alive = true
    practiceService.skillsIndex()
      .then((idx) => { if (alive) setSkills(idx.skills) })
      .catch(() => { /* silent-absent: the map never breaks the page */ })
    return () => { alive = false }
  }, [token])

  // Motion experiment (owner, 2026-07-30): a rung segment animates ONLY when it
  // became filled since this learner last looked at the map — evidence changed,
  // the model moved, the map registers it. A plain page load animates nothing:
  // no snapshot yet (first visit) or an unchanged one both render statically, so
  // motion on this surface is never decoration, always information. Rungs that
  // DROP render statically too — losing ground is not an event to perform.
  const prevFills = useMemo<Record<string, number> | null>(() => {
    if (!userId || !skills) return null
    const raw = readSeen(`praxis924:motion:map:${userId}`)
    if (!raw) return null
    try {
      return JSON.parse(raw) as Record<string, number>
    } catch {
      return null
    }
  }, [userId, skills])
  useEffect(() => {
    if (!userId || !skills || skills.length === 0) return
    markSeen(
      `praxis924:motion:map:${userId}`,
      JSON.stringify(Object.fromEntries(skills.map((s) => [s.skill_id, RUNG_FILL[s.rung]]))),
    )
  }, [userId, skills])

  if (!skills || skills.length === 0) return null

  const shown = skills.slice(0, MAX_ROWS)
  const measured = skills.filter((s) => s.attempts > 0).length

  return (
    <section
      className="rounded-2xl border border-[#3a4a40]/30 bg-[#18221d] p-4 sm:p-5"
      data-testid="lucy-learning-map"
    >
      <div className="flex items-center justify-between gap-2 mb-1">
        <div className="flex items-center gap-2">
          <MapIcon className="w-4 h-4 text-primary" />
          <h3 className="text-sm font-bold text-on-surface">{LEARNING_MAP.heading}</h3>
        </div>
        <span className="text-[11px] text-on-surface-variant/70">
          {LEARNING_MAP.basis(measured, skills.length)}
        </span>
      </div>
      <p className="text-xs text-on-surface-variant mb-3">{LEARNING_MAP.sub}</p>

      <ul className="space-y-1.5">
        {shown.map((s) => {
          const fill = RUNG_FILL[s.rung]
          // Known previous fill for this skill; undefined = no baseline, no motion.
          const prevFill = prevFills?.[s.skill_id]
          // The engine's own reason — the row's intelligence, not just its status.
          const reason = LEARNING_MAP.reason[s.reason_codes[0]] ?? null
          // Slice 3B (D6): the row's next ACTION, one word from the same reason code.
          // Empty for codes with no urgent move — the row link is the action then.
          const action = LEARNING_MAP.nextAction[s.reason_codes[0]] ?? ""
          return (
            <li key={s.skill_id}>
              <Link
                href={`/practice/topics/${s.skill_id}`}
                className="group flex items-center gap-3 rounded-lg -mx-1.5 px-1.5 py-1.5 hover:bg-[#233029]/60 transition-colors"
              >
                <span className="min-w-0 flex-1">
                  <span className="block truncate text-sm font-semibold text-on-surface">{s.name}</span>
                  {reason && (
                    <span className="block truncate text-[11px] text-on-surface-variant/80">{reason}</span>
                  )}
                </span>
                {/* The rung ladder — three segments, filled to the engine's claim. */}
                <span className="flex gap-1 shrink-0" aria-label={`rung: ${s.rung}`}>
                  {[1, 2, 3].map((seg) => (
                    <span
                      key={seg}
                      className={`h-1.5 w-6 rounded-full ${
                        seg <= fill
                          ? s.state === "strong" ? "bg-emerald-400" : "bg-primary"
                          : "bg-[#0f1714] border border-[#3a4a40]/40"
                      }${prevFill !== undefined && seg > prevFill && seg <= fill ? " motion-fill" : ""}`}
                    />
                  ))}
                </span>
                <span className={`shrink-0 w-28 text-right text-xs ${STATE_COLOR[s.state]}`}>
                  {EVIDENCE_STRIP.state[s.state] ?? s.state}
                  {s.provisional ? "*" : ""}
                </span>
                {/* Next-action word — hidden below sm (the state column already tells the
                    story on a phone; a fifth column overflows 375px rows). Rendered even
                    when empty so every row's chevron stays column-aligned. */}
                <span className="hidden sm:inline-block shrink-0 w-14 text-right text-[10px] font-bold uppercase tracking-wider text-primary/80 group-hover:text-primary transition-colors">
                  {action}
                </span>
                <ChevronRight className="w-4 h-4 text-on-surface-variant/40 group-hover:text-primary shrink-0 transition-colors" />
              </Link>
            </li>
          )
        })}
      </ul>

      <div className="flex items-center justify-between mt-3 pt-2 border-t border-[#3a4a40]/20">
        <span className="text-[10px] text-on-surface-variant/60">{LEARNING_MAP.provisionalNote}</span>
        {skills.length > MAX_ROWS && (
          <Link href="/practice" className="text-xs font-bold text-primary hover:underline">
            {LEARNING_MAP.viewAll(skills.length)}
          </Link>
        )}
      </div>
    </section>
  )
}
