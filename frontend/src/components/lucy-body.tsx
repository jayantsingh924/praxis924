/*
 * Praxis924 — Lucy's body register: the persistent presence.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 *
 * Mounted ONCE at shell level. TR-1: Lucy does not enter and does not exit — the
 * learner moves and she persists. Never mount this per-route.
 *
 * Deliberately low fidelity (V-2): A5's evidence is that presence comes from
 * continuity and correspondence, not from realism — stills on a multi-minute cycle,
 * a motor twitch, and 10–12 moving dots all produced it, while added realism plateaus
 * and can backfire. Investment stops at the presence threshold, and polishing before
 * Q1–Q3 return would confound presence with production value.
 *
 * What this component does NOT do, and why:
 *   - never reacts to learner presence, absence, or session length   (A-4, C9, C1)
 *   - never mirrors the language register's valence                  (A3, C2, C-3)
 *   - never displays guilt, sadness, need, or excitement             (C2, C1, §7)
 *   - never occludes the work                                        (SP-5)
 *   - never sits beside progress/score surfaces                      (SP-3)
 */
"use client"

import { useEffect, useState } from "react"

import { useLucyStore, type AttentionIntent } from "../store/use-lucy-store"
import { useUIStore } from "../store/use-ui-store"
import { motionFor } from "../lib/lucy-motion"
import { LucyHead, LUCY_COAT, LUCY_COAT_EDGE, LUCY_TAN, LUCY_EYE } from "./lucy-mark"
import type { BodyState } from "../lib/lucy-state"

/** Where Lucy's gaze points. Orientation is a CLAIM about what she is attending to
 *  (§6.3), so it is only ever set from real state — never randomised, never looped. */
type Gaze = "ahead" | "work" | "learner"

export function LucyBody() {
  const body = useLucyStore((s) => s.body)
  const intent = useLucyStore((s) => s.intent)
  const restore = useLucyStore((s) => s.restore)
  const dismiss = useLucyStore((s) => s.dismiss)
  const focusMode = useUIStore((s) => s.focusMode)

  // Auth/localStorage-driven UI must gate its first render or it hydration-mismatches
  // (the shell renders as guest on the server, real state on the client's first paint).
  const [mounted, setMounted] = useState(false)
  useEffect(() => setMounted(true), [])
  if (!mounted) return null

  // Focus mode drops the whole shell for distraction-free reading. Lucy going with it
  // is not an absence signal (A7) — the learner chose the mode, so this is A6's
  // recentering in the learner's hands, same class as dismissal.
  if (focusMode) return null

  // TR-4: dismissal persists. There is no timer, no session boundary and no next-login
  // reset that brings her back — only a learner action. The restore affordance is
  // deliberately quiet and carries no count, no pulse and no "Lucy is waiting" copy,
  // because a waiting indicator is a presence-shaped guilt cue (C2).
  if (body === "dismissed") {
    return (
      <button
        onClick={restore}
        aria-label="Show Lucy"
        title="Show Lucy"
        className="lucy-anchor fixed bottom-[calc(5.5rem+env(safe-area-inset-bottom))] md:bottom-8 z-40 w-8 h-8 rounded-full border border-[#3a4a40]/40 bg-[#18221d]/70 backdrop-blur flex items-center justify-center text-on-surface-variant/50 hover:text-on-surface-variant transition-colors"
      >
        <span className="w-1.5 h-1.5 rounded-full bg-current" />
      </button>
    )
  }

  return (
    <div
      // SP-1: one consistent peripheral location. SP-5: never over the work — bottom-LEFT
      // deliberately, because the bottom-right corner is where every composer's send
      // button, the messaging dock and the Ask-Lucy launcher already live.
      // SP-3: never adjacent to progress/score surfaces — a mentor beside the scoreboard
      // is received as the scorekeeper (P5), regardless of intent.
      className="lucy-anchor fixed bottom-[calc(5.5rem+env(safe-area-inset-bottom))] md:bottom-8 z-40 select-none"
      data-lucy-body={body}
      data-lucy-intent={intent ?? "none"}
    >
      <div className="group relative">
        <LucyFigure body={body} intent={intent} />

        {/* A6: recentering belongs to the learner, in both directions. Dismissal is
            always available and is never argued with. */}
        <button
          onClick={dismiss}
          aria-label="Hide Lucy"
          title="Hide Lucy"
          className="absolute -top-1 -right-1 w-5 h-5 rounded-full bg-[#18221d] border border-[#3a4a40]/40 text-on-surface-variant/60 text-[10px] leading-none flex items-center justify-center opacity-0 group-hover:opacity-100 focus-visible:opacity-100 transition-opacity"
        >
          ×
        </button>

        {/* V-4: unavailability is SHOWN as a state, never entered silently — an
            unexplained absence is read as a signal and makes responsiveness look
            contingent (A1). */}
        {body === "unavailable" && (
          <p className="absolute left-0 top-full mt-1.5 w-32 text-[10px] leading-tight text-on-surface-variant/60">
            Lucy is unavailable right now.
          </p>
        )}
      </div>
    </div>
  )
}

/**
 * The figure. A dog, rendered geometrically and honestly.
 *
 * Gestures admitted here are only those with a documented meaning (grammar §6.1):
 * orientation, gaze, head tilt (attention to something being parsed — the ethology
 * ties it to word processing, NOT to confusion or cuteness), settled stillness, and
 * idle breathing.
 *
 * Deliberately absent (grammar §6.2): guilty look, appeasement signals, neediness
 * postures, deterioration, emotional tail-wagging — and directional wag asymmetry,
 * which is real ethology but which humans cannot consciously perceive, so it carries
 * no information to the receiver.
 */
function LucyFigure({ body, intent }: { body: BodyState; intent: AttentionIntent | null }) {
  const m = motionFor(body, intent)
  const alive = body !== "unavailable" && body !== "dismissed"

  // Gaze alternation — the documented canine referential act (object → learner →
  // object), admitted ONLY while `referring` because that state's meaning literally is
  // "this thing, with you". It is a loop INSIDE a state; it never changes state, so it
  // is presentation and not a prohibited timer transition (T-4).
  const [alt, setAlt] = useState<Gaze | null>(null)
  useEffect(() => {
    if (!m.gazeAlternates) {
      setAlt(null)
      return
    }
    let live = true
    const cycle = () => {
      if (!live) return
      setAlt("learner")
      window.setTimeout(() => live && setAlt("work"), 520)
    }
    cycle()
    const id = window.setInterval(cycle, 2600)
    return () => {
      live = false
      window.clearInterval(id)
      setAlt(null)
    }
  }, [m.gazeAlternates])

  const gaze: Gaze = alt ?? m.gaze
  const tilt = m.tilt

  // Pupils track gaze. This is the cheapest true signal in the register: it says
  // what she is attending to, and A12 says that claim is being read whether or not
  // it was designed.
  const pupilX = gaze === "work" ? 2.6 : gaze === "learner" ? -2.2 : 0
  const pupilY = gaze === "work" ? 1.8 : 0

  // Posture: settled-low (guarding) through upright-alert (preparing/referring).
  // Static, so it survives reduced motion intact and keeps carrying its claim (V-3).
  //
  // The first readability pass failed because the whole range was 3.5px on a 56px
  // figure — invisible. Posture now moves the head AND reshapes the body (a settled dog
  // is lower and wider; an alert one is taller and narrower), which is a silhouette
  // change rather than a nudge, and silhouette is what survives peripheral vision.
  const lift = (1 - m.posture) * 9
  const bodyRy = 11 - m.posture * 2.5
  const bodyRx = 17 + (1 - m.posture) * 2

  return (
    <svg
      width="72"
      height="72"
      viewBox="0 0 64 64"
      role="img"
      aria-label={`Lucy — ${m.reads}`}
      className={`overflow-visible ${alive && m.breatheMs > 0 ? "lucy-breathe" : "opacity-40"}`}
      style={{ ["--lucy-breathe-ms" as string]: `${m.breatheMs}ms` }}
    >
      {/* Settled body, in the reference's coat colours. Posture reshapes it: a settled
          dog is lower and wider, an alert one taller and narrower — a silhouette change,
          which is what survives peripheral vision (the first readability pass failed
          because the whole range was 3.5px). */}
      <ellipse
        cx="32"
        cy={47 - bodyRy * 0.1}
        rx={bodyRx}
        ry={bodyRy}
        fill={LUCY_COAT}
        stroke={LUCY_COAT_EDGE}
        strokeWidth="1.5"
        style={{ transition: "all 520ms ease-out" }}
      />

      {/* Tan chest patch — the reference's tan points carried onto the body. */}
      <ellipse cx="32" cy={49 - bodyRy * 0.1} rx="5" ry={bodyRy * 0.45} fill={LUCY_TAN} opacity="0.75" />

      {/* Tail — present, still. Never an emotional channel. */}
      <path
        d="M48 44 C 55 42, 57 36, 54 32"
        fill="none"
        stroke={LUCY_COAT_EDGE}
        strokeWidth="3"
        strokeLinecap="round"
      />

      <g
        style={{
          transform: `translate(${m.turn}px, ${lift}px) rotate(${tilt}deg)`,
          transformOrigin: "32px 30px",
          transition: "transform 520ms ease-out",
        }}
      >
        {/* One character: the head geometry is shared with the inline mark so the two
            representations can never drift (UX Experience Pass, Move 1). */}
        <LucyHead />

        {/* Pupils track gaze — the cheapest true signal in the register. Drawn over the
            shared head so gaze stays live while the geometry stays single-sourced. */}
        <circle
          cx={25.5 + pupilX}
          cy={27.5 + pupilY}
          r="1.5"
          fill={LUCY_EYE}
          style={{ transition: "cx 380ms ease-out, cy 380ms ease-out" }}
        />
        <circle
          cx={38.5 + pupilX}
          cy={27.5 + pupilY}
          r="1.5"
          fill={LUCY_EYE}
          style={{ transition: "cx 380ms ease-out, cy 380ms ease-out" }}
        />
      </g>

      {/* `thinking` asserts real computation (A4) — the store refuses the state when
          none is running, so this mark only ever appears over genuine work. It is a
          process indicator, never a stall dressed up as deliberation (C7). */}
      {body === "thinking" && (
        <g className="lucy-think">
          <circle cx="52" cy="14" r="2" fill="#5eead4" opacity="0.5" />
          <circle cx="57" cy="9" r="1.4" fill="#5eead4" opacity="0.35" />
        </g>
      )}
    </svg>
  )
}
