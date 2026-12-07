/*
 * Praxis924 — Lucy's semantic state model, as executable rules.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * This file is the code projection of docs/product/lucy-semantic-state-model.md.
 * It exists so the Constitution is ENFORCED rather than merely documented: every
 * prohibited transition in the model is a guard here that refuses, with the law
 * that refuses it attached to the refusal.
 *
 * Two concurrent registers, composed and never merged (grammar §2, state model §1):
 *   BODY     — "is someone there, and what are they attending to?"   default: present
 *   LANGUAGE — "is something worth saying right now?"                default: silent
 *
 * A merged machine cannot express R3's only admissible configuration — presence
 * maintained, intervention withheld — because `silent` and `absent` collapse into
 * one state. That is the whole reason for the split.
 *
 * IMPORTANT: a state here is an ASSERTION, not a visual mode (grammar §6.3). Entering
 * a state whose truth condition does not hold is a false claim in the presence channel
 * (A4), so every guard that can check a truth condition does.
 */

// ---------------------------------------------------------------------------
// States
// ---------------------------------------------------------------------------

/** Body register. Never "off" — only dismissed (learner-chosen) or unavailable (shown). */
export type BodyState =
  /** Lucy exists here; nothing specific under attention. The floor, not an idle animation. (A5, A7, A1) */
  | "present"
  /** Attending to a specific object of the learner's work. Requires a real object. (A-1, §6.3) */
  | "attending"
  /** A language-register process is genuinely running. Requires real computation. (A5, T-1) */
  | "thinking"
  /** Oriented toward an addressable artefact under verbal reference. Carries provenance. (M-1, A9) */
  | "referring"
  /** The learner put her away. Exit ONLY by learner action. (A6, TR-4) */
  | "dismissed"
  /** Cannot be provided. Shown as a state, never as silence. (V-4, A1, A10) */
  | "unavailable"

/** Language register. `silent` dominates by design. */
export type LanguageState =
  /** Default and majority state. (B2, B3, B4, S-2, S-4) */
  | "silent"
  /** A question has been emitted. Must not contain its answer. (B3, §7.3) */
  | "asking"
  /** The protected interval after asking. Nothing may pre-empt it. (B4, S-1) */
  | "waiting"
  /** Lucy-initiated evidence: assessment, recall, capability marker. (§7.1, §7.5, C-1) */
  | "stating"
  /** Responding to a learner request. Carries B9's instrumental/expedient distinction. */
  | "answering"

/** Valence of a `stating` act — tracked only to forbid immediate oscillation (A1). */
export type StatingValence = "positive" | "negative" | "neutral"

/**
 * What caused a transition. This is the single most load-bearing field in the model:
 * `timer` is illegal as a cause for almost everything, because B5 has NO validated N
 * and T-4 forbids time-triggered initiation outright.
 */
export type Trigger = "learner" | "work" | "system" | "timer"

/** Where the learner is, which decides what the language register may do. */
export type Surface =
  /** Measurement in progress — the celebration channel is silent. (C-4, B6) */
  | "assessment"
  /** Mid-task: composing, attempting, working. No emission. (T-2, A6) */
  | "task"
  /** Between attempts / after submission — the only place Lucy may initiate. (T-2) */
  | "boundary"
  /** Nothing in progress. */
  | "idle"

export interface LucyContext {
  trigger: Trigger
  surface: Surface
  /** True when a specific object of work exists for `attending`. (§6.3) */
  hasObject: boolean
  /** True when the referenced artefact exists AND the learner can open it. (M-1, M-2) */
  hasOpenableReferent: boolean
  /** True when computation is actually running. Gates `thinking`. (A4, C7) */
  isComputing: boolean
  /** Milliseconds elapsed in `waiting`. */
  waitedMs: number
  /** The protected minimum before `waiting` may resolve to `stating`. (B4) */
  minWaitMs: number
  /** Valence of the previous `stating`, if the last language act was one. (A1) */
  lastStatingValence: StatingValence | null
  /** True when the unavailability is being SHOWN, not silently entered. (V-4) */
  unavailabilityShown: boolean
}

export const DEFAULT_CONTEXT: LucyContext = {
  trigger: "system",
  surface: "idle",
  hasObject: false,
  hasOpenableReferent: false,
  isComputing: false,
  waitedMs: 0,
  /**
   * B4: teachers intervene after ~0.9s; extending to 3–5s increased response length,
   * confidence, speculative reasoning, and participation by lower-confidence learners
   * SPECIFICALLY. 3000ms is the bottom of that documented band — deliberately the floor
   * and not a tuned value, because the finding is a band and not a curve.
   *
   * FREEZE LINE: this number is experiment layer (laws §5.2a) — change it freely.
   * That `waiting` cannot be pre-empted at all is constitutional — do not.
   */
  minWaitMs: 3000,
  lastStatingValence: null,
  unavailabilityShown: false,
}

// ---------------------------------------------------------------------------
// Verdicts
// ---------------------------------------------------------------------------

export interface Verdict {
  ok: boolean
  /** Human-readable reason, present only when refused. */
  reason?: string
  /** The law / pattern ID that refused it. Never omitted on a refusal. */
  law?: string
}

const ALLOW: Verdict = { ok: true }
const deny = (law: string, reason: string): Verdict => ({ ok: false, law, reason })

// ---------------------------------------------------------------------------
// Body register
// ---------------------------------------------------------------------------

/** Free movement among the working four; the last two are terminal until their exit. */
const BODY_ADJACENCY: Record<BodyState, BodyState[]> = {
  present: ["attending", "thinking", "dismissed", "unavailable"],
  attending: ["present", "thinking", "referring", "dismissed", "unavailable"],
  thinking: ["present", "attending", "referring", "dismissed", "unavailable"],
  referring: ["attending", "present", "dismissed", "unavailable"],
  // TR-4: exit ONLY by learner action. No timer, no session boundary, no login reset.
  dismissed: ["present"],
  unavailable: ["present"],
}

export function canBody(from: BodyState, to: BodyState, ctx: LucyContext): Verdict {
  if (from === to) return ALLOW

  if (!BODY_ADJACENCY[from].includes(to)) {
    return deny("state-model §5", `body: ${from} → ${to} is not in the allowed graph`)
  }

  // TR-4 / A6 / C9 / C2 — the hardest exit condition in the model. Re-emergence is a
  // return mechanic; a "Lucy is waiting" indicator is a presence-shaped guilt cue.
  if (from === "dismissed" && ctx.trigger !== "learner") {
    return deny(
      "TR-4",
      "dismissed may only be exited by a learner action — no timer, session boundary, or login reset"
    )
  }

  // §6.3 + A12 — an attentive-looking body attending to nothing makes A12's
  // interpretation of orientation false.
  if (to === "attending" && !ctx.hasObject) {
    return deny("§6.3", "attending asserts a specific object of work; none exists")
  }

  // A4 + C7 — a thinking display over an instant result, or held to seem deliberate,
  // is a false claim AND manufactured authority.
  if (to === "thinking" && !ctx.isComputing) {
    return deny("A4", "thinking asserts real computation; none is running")
  }

  // M-1 / M-2 — provenance is only carried if the learner can actually open the thing.
  // Otherwise the body stays put; no recollection pantomime.
  if (to === "referring" && !ctx.hasOpenableReferent) {
    return deny("M-2", "referring requires an openable referent; body must hold its prior state")
  }

  // V-4 / A1 — unexplained absence is read as a signal, and makes responsiveness
  // look contingent.
  if (to === "unavailable" && !ctx.unavailabilityShown) {
    return deny("V-4", "unavailable must be shown as a state, never entered silently")
  }

  // A-4 / C9 / C1 — reacting to the learner's presence-as-presence, or to their
  // absence, is an engagement act. Lucy attends to WORK.
  if (ctx.trigger === "timer" && to !== "unavailable") {
    return deny("T-4", "no body state may be entered on elapsed time alone")
  }

  return ALLOW
}

// ---------------------------------------------------------------------------
// Language register
// ---------------------------------------------------------------------------

const LANGUAGE_ADJACENCY: Record<LanguageState, LanguageState[]> = {
  silent: ["asking", "stating", "answering"],
  asking: ["waiting"],
  waiting: ["silent", "stating", "answering"],
  stating: ["silent"],
  answering: ["silent"],
}

export function canLanguage(from: LanguageState, to: LanguageState, ctx: LucyContext): Verdict {
  if (from === to) return ALLOW

  if (!LANGUAGE_ADJACENCY[from].includes(to)) {
    // S-1 specifically: waiting → asking is a rephrase, which restarts the very
    // interval it was meant to protect.
    if (from === "waiting" && to === "asking") {
      return deny("S-1", "no rephrase during waiting — it restarts the protected interval")
    }
    return deny("state-model §5", `language: ${from} → ${to} is not in the allowed graph`)
  }

  // B4 / S-1 — the most protected transition in the model. Pre-empting the wait
  // removes the instrument, and harms lowest-confidence learners most.
  if (from === "waiting" && to === "stating" && ctx.waitedMs < ctx.minWaitMs) {
    return deny(
      "B4",
      `waiting is protected for ${ctx.minWaitMs}ms; only ${Math.round(ctx.waitedMs)}ms elapsed`
    )
  }

  // T-4 / S-3 / B5 — B5 has no validated N. A timer converts productive struggle into
  // interruption for fast workers and neglect for stuck ones.
  if (to === "stating" && ctx.trigger === "timer") {
    return deny("S-3", "stating may not be triggered by elapsed time; B5 has no validated interval")
  }

  // C-4 / B6 — celebration contaminates measurement. This is the finding that removed
  // sound from a children's assessment.
  if (to === "stating" && ctx.surface === "assessment") {
    return deny("C-4", "the language register is silent during assessment")
  }

  // T-2 / A6 — interruption is priced: a resumed interrupted task took over 25 minutes.
  if (to === "stating" && ctx.surface === "task") {
    return deny("T-2", "Lucy initiates at task boundaries only, never mid-task")
  }

  // B2 / T-2 — consecutive statements are high-frequency feedback: the configuration
  // with the best practice performance and the worst retention.
  if (from === "stating" && to === "stating") {
    return deny("B2", "statements may not be chained; return to silent first")
  }

  // B9 — a learner-initiated request is `answering`, not `stating`. Keeping them
  // distinct is what preserves the instrumental/expedient cost distinction.
  if (to === "answering" && ctx.trigger !== "learner") {
    return deny("B9", "answering is learner-initiated by definition")
  }

  return ALLOW
}

/**
 * A1 — oscillating valence makes the CARE SIGNAL unpredictable, which is the one
 * thing A1 requires be constant. This is the owner's "Celebrate → Scold" case, and
 * it is forbidden by the care signal, not by tone.
 *
 * Checked separately from `canLanguage` because it depends on the *content* of the
 * next act, which the caller knows and the state graph does not.
 */
export function canState(valence: StatingValence, ctx: LucyContext): Verdict {
  const prev = ctx.lastStatingValence
  if (!prev || prev === "neutral" || valence === "neutral") return ALLOW
  if (prev !== valence) {
    return deny(
      "A1",
      `valence may not flip ${prev} → ${valence} without an intervening silence — it makes the care signal unpredictable`
    )
  }
  return ALLOW
}

// ---------------------------------------------------------------------------
// Composition
// ---------------------------------------------------------------------------

/**
 * Composition rule 1 (state model §4), and the one that makes S-2 buildable:
 * LANGUAGE STATE CHANGES NEVER RESET BODY STATE. Lucy going silent does not return
 * the body to `present` — she stays `attending`. That is "I'm here, and I'm letting
 * you think", which a merged machine cannot say.
 *
 * Exported as a named predicate so callers can't quietly reimplement it wrongly.
 */
export function bodyAfterLanguageChange(body: BodyState): BodyState {
  return body
}

/** Rule 3 — a body state that asserts Lucy is not there suspends the language register. */
export function languageSuspended(body: BodyState): boolean {
  return body === "dismissed" || body === "unavailable"
}

/**
 * Rule 4 — the body NEVER mirrors the language's valence. A negative assessment does
 * not produce a subdued body; a capability marker does not produce an elated one.
 * (A3, C2, C-3.)
 *
 * There is deliberately no `celebrating` body state: celebration decomposes into
 * language `stating` (the evidence) + body `referring` (the artefact showing it).
 * See state-model §8 — this is Q1's hypothesis and is the first thing validation tests.
 */
export function bodyForValence(): never | void {
  // Intentionally unimplementable. If you are here looking for a way to make the body
  // react to valence, the answer is §8: it doesn't, and Q1 is the experiment that
  // would license changing that.
}

// ---------------------------------------------------------------------------
// Dev-time enforcement
// ---------------------------------------------------------------------------

export interface Refusal {
  scope: string
  law: string
  reason: string
  at: number
}

const refusals: Refusal[] = []
const listeners = new Set<() => void>()

/** Most recent refusals, newest first. Dev-only surface for the inspector. */
export function recentRefusals(): readonly Refusal[] {
  return refusals
}

/** Subscribe to refusals (useSyncExternalStore-compatible). */
export function subscribeRefusals(fn: () => void): () => void {
  listeners.add(fn)
  return () => listeners.delete(fn)
}

/**
 * In development, a refused transition is loud — it is a constitutional violation in
 * code, and silent failure is exactly how a grammar erodes. In production it is a
 * no-op refusal: the transition simply does not happen.
 *
 * Refusals are also recorded so the dev inspector can show WHICH LAW refused WHAT.
 * That record is the difference between a Constitution that is cited and one that is
 * enforced — you can watch it working.
 */
export function reportRefusal(scope: string, v: Verdict): void {
  if (v.ok || process.env.NODE_ENV === "production") return
  refusals.unshift({ scope, law: v.law || "?", reason: v.reason || "", at: Date.now() })
  if (refusals.length > 20) refusals.length = 20
  listeners.forEach((fn) => fn())
  // eslint-disable-next-line no-console
  console.error(`[Lucy/${scope}] refused by ${v.law}: ${v.reason}`)
}
