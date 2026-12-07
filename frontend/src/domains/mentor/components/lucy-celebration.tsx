/*
 * Praxis924 — Lucy's celebration, both experimental arms.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Grammar §8. Two arms exist because Q1 is open (see domains/mentor/lib/lucy-experiment.ts).
 *
 * THE CONSTITUTIONAL ARM (`evidence`, default):
 *   C-1  marks demonstrated CAPABILITY change, never activity — never sessions,
 *        streaks, time spent, or "you finished a thing"
 *   C-2  scarce and graded, not flat per-answer acknowledgement
 *   C-3  evidence-shaped, not affect-shaped: states what changed, never how Lucy
 *        feels, and never characterises the learner
 *   C-4  silent during assessment — enforced upstream by the language guard
 *   §7.1 evidence sentences, never declaration sentences
 *   C8   claims only what is actually known from the data in hand
 *
 * THE COMPARISON ARM (`affect`): deliberately violates C-3/§7.1. It exists ONLY as
 * Q1's other condition and is labelled in-place so it can never be mistaken for the
 * shipped behaviour.
 */
"use client"

import { useEffect } from "react"

import { useLucyStore } from "../store/use-lucy-store"
import { celebrationArm, isComparisonArm } from "../lib/lucy-experiment"

export interface CelebrationFacts {
  /** 1-based attempt number on which it passed, when known. */
  attemptNumber?: number
  /** Whether the learner reached it without opening a hint, when known. */
  withoutHint?: boolean
  /** Previous best correctness score for this challenge, when a prior attempt exists. */
  previousCorrectness?: number
  /** Correctness score just achieved. */
  correctness?: number
  /** Name of the skill demonstrated, when the content is skill-tagged. */
  skillName?: string
}

/**
 * Build the evidence sentence from facts actually in hand.
 *
 * Every branch below is a claim that can be checked against data. When nothing
 * specific is known, it says the plainest true thing rather than reaching for warmth —
 * C8 forbids manufacturing certainty, and B6 makes confident-sounding claims
 * disproportionately persuasive exactly where they are least warranted.
 *
 * Returns null when there is nothing true and non-trivial to say. Saying nothing is a
 * valid outcome: C-2 makes celebration scarce by design.
 */
export function evidenceSentence(f: CelebrationFacts): string | null {
  const improved =
    typeof f.correctness === "number" &&
    typeof f.previousCorrectness === "number" &&
    f.correctness > f.previousCorrectness

  // Strongest available evidence: a capability that measurably was not there before.
  if (improved) {
    return `Correctness moved from ${f.previousCorrectness} to ${f.correctness} on this challenge.`
  }

  // Unaided solve after earlier attempts — a capability claim, stated as what happened.
  if (f.withoutHint && f.attemptNumber && f.attemptNumber > 1) {
    return `Passed on attempt ${f.attemptNumber}, without opening a hint.`
  }

  if (f.withoutHint) {
    return `Passed without opening a hint.`
  }

  if (f.attemptNumber && f.attemptNumber > 1) {
    return `Passed on attempt ${f.attemptNumber}.`
  }

  // A first-attempt pass with no comparison data is activity, not demonstrated change —
  // C-1 says that is not a celebration. Acknowledgement happens elsewhere in the UI.
  return null
}

export function LucyCelebration({ facts }: { facts: CelebrationFacts }) {
  const setReferent = useLucyStore((s) => s.setReferent)
  const toReferring = useLucyStore((s) => s.toReferring)
  const stateAct = useLucyStore((s) => s.state)
  const quiet = useLucyStore((s) => s.quiet)
  const toAttending = useLucyStore((s) => s.toAttending)

  const arm = celebrationArm()
  const sentence = evidenceSentence(facts)

  // Celebration decomposes across the registers (state model §8): language `stating`
  // carries the evidence, body `referring` points at the artefact that demonstrates it.
  // There is no `celebrating` state and no elated posture — the body never mirrors the
  // language register's valence (composition rule 4).
  useEffect(() => {
    if (!sentence) return
    setReferent(true)
    toReferring()
    stateAct("positive")
    return () => {
      quiet()
      setReferent(false)
      toAttending("following")
    }
  }, [sentence, setReferent, toReferring, stateAct, quiet, toAttending])

  if (!sentence) return null

  if (arm === "affect") return <AffectArm sentence={sentence} />

  return (
    <div
      data-lucy-celebration="evidence"
      className="mt-3 flex items-start gap-2.5 rounded-lg border border-primary/20 bg-primary/5 px-3 py-2.5"
    >
      <span className="mt-0.5 w-1.5 h-1.5 rounded-full bg-primary shrink-0" aria-hidden />
      <p className="text-sm text-on-surface">
        {sentence}
        {facts.skillName && (
          <span className="text-on-surface-variant"> — {facts.skillName}.</span>
        )}
      </p>
    </div>
  )
}

/**
 * Q1's comparison arm. This copy intentionally breaks C-3 and §7.1: it states how
 * Lucy feels and characterises the learner rather than the work. It is here to be
 * measured against, never to be shipped as the default.
 */
function AffectArm({ sentence }: { sentence: string }) {
  return (
    <div
      data-lucy-celebration="affect"
      className="mt-3 rounded-lg border border-amber-400/30 bg-amber-400/5 px-3 py-2.5"
    >
      <p className="text-sm text-on-surface">
        <span aria-hidden>🎉 </span>
        Brilliant work — you&apos;re really getting good at this!
      </p>
      <p className="text-xs text-on-surface-variant mt-1">{sentence}</p>
      {isComparisonArm() && (
        <p className="mt-2 text-[10px] uppercase tracking-wider text-amber-300/70">
          Q1 comparison arm — not shipped behaviour
        </p>
      )}
    </div>
  )
}
