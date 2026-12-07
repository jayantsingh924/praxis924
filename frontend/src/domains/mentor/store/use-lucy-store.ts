/*
 * Praxis924 — Lucy's two-register state store.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Holds the semantic state (domains/mentor/lib/lucy-state.ts) for the whole app. Mounted once at
 * shell level, never per-route — TR-1: Lucy does not enter and does not exit; the
 * learner moves and Lucy persists. A per-route store would recreate her on every
 * navigation, which is precisely the "new Lucy on every screen" failure TR-1 forbids,
 * and it would silently break every A1/A10 property built on continuity.
 *
 * Every mutation goes through a guard. A refused transition is a NO-OP (loud in dev,
 * silent in prod) — the Constitution is enforced here, not merely cited.
 */
import { create } from "zustand"

import {
  BodyState,
  LanguageState,
  LucyContext,
  StatingValence,
  Surface,
  Trigger,
  DEFAULT_CONTEXT,
  canBody,
  canLanguage,
  canState,
  languageSuspended,
  reportRefusal,
} from "../lib/lucy-state"

/** Why Lucy is attending to something — the anchor for the future Intent layer.
 *  Named now so Phase 6 recognises intent as a required layer rather than
 *  discovering it missing; deliberately NOT used to drive motion yet. */
export type AttentionIntent =
  | "observing"
  /** Tracking the specific thing the learner is on (an open lesson). */
  | "following"
  /** Looking at the artefact a statement is about (M-1). */
  | "referring"
  /** Holding the protected silence while the learner works (S-2). */
  | "guarding"
  /** With the learner on a learning surface before a specific object exists —
   *  e.g. the practice workspace before a challenge is chosen. She is attending the
   *  activity, not yet a particular problem. */
  | "preparing"

interface LucyState {
  body: BodyState
  language: LanguageState
  ctx: LucyContext
  /** Set when `stating`, so A1's valence-oscillation guard has something to check. */
  intent: AttentionIntent | null
  /** Wall-clock ms at which `waiting` began. Null unless waiting. */
  waitingSince: number | null

  // --- context setters (facts about the world, not transitions) ---
  setSurface: (surface: Surface) => void
  setObject: (hasObject: boolean, intent?: AttentionIntent) => void
  setReferent: (hasOpenableReferent: boolean) => void
  setComputing: (isComputing: boolean) => void

  // --- body transitions ---
  toPresent: (trigger?: Trigger) => boolean
  toAttending: (intent?: AttentionIntent, trigger?: Trigger) => boolean
  toThinking: (trigger?: Trigger) => boolean
  toReferring: (trigger?: Trigger) => boolean
  /** Learner-initiated only, by construction — TR-4. */
  dismiss: () => boolean
  /** Learner-initiated only, by construction — TR-4. */
  restore: () => boolean
  setUnavailable: (shown: boolean) => boolean

  // --- language transitions ---
  ask: (trigger?: Trigger) => boolean
  /** Resolve `waiting` without speaking — the learner answered or moved on. */
  settle: () => boolean
  state: (valence: StatingValence, trigger?: Trigger) => boolean
  answer: () => boolean
  quiet: () => boolean
}

/** Freshly-derived context for a guard call, with per-call overrides. */
function ctxFor(s: LucyState, over: Partial<LucyContext>): LucyContext {
  return {
    ...s.ctx,
    waitedMs: s.waitingSince ? Date.now() - s.waitingSince : 0,
    ...over,
  }
}

export const useLucyStore = create<LucyState>((set, get) => ({
  body: "present",
  language: "silent",
  ctx: { ...DEFAULT_CONTEXT },
  intent: null,
  waitingSince: null,

  // -------------------------------------------------------------------------
  // Context — plain facts. These never move a state on their own; a fact
  // becoming false does not yank Lucy out of a state, because that would make
  // transitions happen for reasons the caller never asked for.
  // -------------------------------------------------------------------------
  setSurface: (surface) => set((s) => ({ ctx: { ...s.ctx, surface } })),
  setObject: (hasObject, intent) =>
    set((s) => ({ ctx: { ...s.ctx, hasObject }, intent: intent ?? s.intent })),
  setReferent: (hasOpenableReferent) => set((s) => ({ ctx: { ...s.ctx, hasOpenableReferent } })),
  setComputing: (isComputing) => set((s) => ({ ctx: { ...s.ctx, isComputing } })),

  // -------------------------------------------------------------------------
  // Body
  // -------------------------------------------------------------------------
  toPresent: (trigger = "work") => {
    const s = get()
    const ctx = ctxFor(s, { trigger })
    const v = canBody(s.body, "present", ctx)
    reportRefusal("body", v)
    if (!v.ok) return false
    set({ body: "present", intent: null })
    return true
  },

  toAttending: (intent = "observing", trigger = "work") => {
    const s = get()
    const ctx = ctxFor(s, { trigger })
    const v = canBody(s.body, "attending", ctx)
    reportRefusal("body", v)
    if (!v.ok) return false
    set({ body: "attending", intent })
    return true
  },

  toThinking: (trigger = "system") => {
    const s = get()
    const ctx = ctxFor(s, { trigger })
    const v = canBody(s.body, "thinking", ctx)
    reportRefusal("body", v)
    if (!v.ok) return false
    set({ body: "thinking" })
    return true
  },

  toReferring: (trigger = "system") => {
    const s = get()
    const ctx = ctxFor(s, { trigger })
    const v = canBody(s.body, "referring", ctx)
    reportRefusal("body", v)
    if (!v.ok) return false
    set({ body: "referring", intent: "referring" })
    return true
  },

  // TR-4 — the trigger is hardcoded to "learner" because these two are the only
  // learner-owned transitions in the model. A caller cannot fake a system dismissal.
  dismiss: () => {
    const s = get()
    const v = canBody(s.body, "dismissed", ctxFor(s, { trigger: "learner" }))
    reportRefusal("body", v)
    if (!v.ok) return false
    // Rule 3: a body that asserts Lucy is not there suspends the language register.
    set({ body: "dismissed", language: "silent", waitingSince: null, intent: null })
    return true
  },

  restore: () => {
    const s = get()
    const v = canBody(s.body, "present", ctxFor(s, { trigger: "learner" }))
    reportRefusal("body", v)
    if (!v.ok) return false
    set({ body: "present" })
    return true
  },

  setUnavailable: (shown) => {
    const s = get()
    const v = canBody(s.body, "unavailable", ctxFor(s, { trigger: "system", unavailabilityShown: shown }))
    reportRefusal("body", v)
    if (!v.ok) return false
    set({
      body: "unavailable",
      language: "silent",
      waitingSince: null,
      ctx: { ...s.ctx, unavailabilityShown: shown },
    })
    return true
  },

  // -------------------------------------------------------------------------
  // Language
  // -------------------------------------------------------------------------
  ask: (trigger = "system") => {
    const s = get()
    if (languageSuspended(s.body)) return false
    const v = canLanguage(s.language, "asking", ctxFor(s, { trigger }))
    reportRefusal("language", v)
    if (!v.ok) return false
    // asking → waiting is immediate and automatic: the question is emitted and the
    // protected interval starts in the same beat. There is no state in which a
    // question has been asked and the wait has not begun.
    set({ language: "waiting", waitingSince: Date.now() })
    return true
  },

  settle: () => {
    const s = get()
    const v = canLanguage(s.language, "silent", ctxFor(s, { trigger: "learner" }))
    reportRefusal("language", v)
    if (!v.ok) return false
    set({ language: "silent", waitingSince: null })
    return true
  },

  state: (valence, trigger = "work") => {
    const s = get()
    if (languageSuspended(s.body)) return false
    const ctx = ctxFor(s, { trigger })

    const move = canLanguage(s.language, "stating", ctx)
    reportRefusal("language", move)
    if (!move.ok) return false

    // A1 — checked separately because it depends on the CONTENT of the next act,
    // which the state graph cannot see.
    const valenceOk = canState(valence, ctx)
    reportRefusal("valence", valenceOk)
    if (!valenceOk.ok) return false

    set({
      language: "stating",
      waitingSince: null,
      ctx: { ...s.ctx, lastStatingValence: valence },
    })
    return true
  },

  answer: () => {
    const s = get()
    if (languageSuspended(s.body)) return false
    const v = canLanguage(s.language, "answering", ctxFor(s, { trigger: "learner" }))
    reportRefusal("language", v)
    if (!v.ok) return false
    set({ language: "answering", waitingSince: null })
    return true
  },

  quiet: () => {
    const s = get()
    const v = canLanguage(s.language, "silent", ctxFor(s, { trigger: "system" }))
    reportRefusal("language", v)
    if (!v.ok) return false
    // Composition rule 1: body is NOT reset. Lucy going quiet leaves her attending.
    // This single line is what makes S-2 ("present, not intervening") buildable.
    set({ language: "silent", waitingSince: null })
    return true
  },
}))
