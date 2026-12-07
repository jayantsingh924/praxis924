/*
 * Praxis924 — Lucy's voice for the ENTRY JOURNEY (ADR 0023 Article VI.4: one testable
 * home per surface family; no sentence lives in a component). Sprint 1 of Lucy
 * Everywhere. Everything here is DETERMINISTIC (Article VI.1) — never an LLM call.
 *
 * Copy rules enforced by construction:
 *  - Zero mastery language: the entry journey belongs to learners with zero evidence,
 *    so no sentence may claim to know the learner (prime directive: Lucy never invents).
 *  - Article V honesty lines appear verbatim where Lucy admits what she doesn't know.
 *  - Record<> maps over the wizard's value unions make missing acknowledgments a
 *    TypeScript error — the compiler is the coverage test.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */

/**
 * Voice-guide rewrite (owner sign-off 2026-07-30, resolving audit item 1): she may say
 * her NAME at first contact — identification — but never her ROLE. "I'm your mentor.
 * Not a chatbot with a syllabus" was a positioning statement in the character's mouth
 * (Experience Pass, Exhibit B); the role is demonstrated by the first exchange instead.
 * Article V honesty survives in three words: "I don't know you yet."
 */
import type { JourneyAct } from "@/domains/learning/api/journey-service"

export const LUCY_WELCOME = {
  title: "Hi — I'm Lucy.",
  lines: [
    "I know this curriculum. I don't know you yet.",
    "Let's change that.",
  ],
  // "Let's set up together" read as product copy; two words in her register instead.
  cta: "Let's begin.",
  // R1: the label now matches what the control does. "Skip the intro" described a step
  // forward while carrying the connotation of leaving entirely — which is how it was read.
  skip: "Explore first",
} as const

/**
 * Onboarding architecture pass (owner, 2026-07-30): three questions, not six.
 * Mentor OS learns from EVIDENCE — an interrogation up front contradicts the
 * philosophy the product opens with. Only what the first lesson genuinely needs
 * is asked (goal, track, experience); focus/timeline/known-tech are learnable
 * later from behaviour. Lucy asks on the beats she is present for; the
 * experience step is a plain question with no second speaker.
 */
export const LUCY_ONBOARDING = {
  // Per-answer writes have N failure points where the old terminal PATCH had one. This
  // line exists so none of them can be silent — the answer stays selected and retryable.
  saveFailed: "That didn't save — check your connection and tap it again.",
  goal: { prompt: "So — what brings you here?", sub: "This shapes what I watch for. There's no wrong answer." },
  track: { prompt: "Which track should we build around?", sub: "Everything else can change later." },
  experience: { prompt: "How much experience do you have?", sub: "So the first lesson lands at the right depth." },
} as const

/** Acknowledgments keyed on the wizard's goal ids. */
export const LUCY_ACK_GOAL: Record<string, string> = {
  interview_prep: "Interview prep — good. Then evidence matters double: I'll push you to confirm things in code, not just recognize answers.",
  // Voice guide rule 5 (A3): the sentence's object is the act, never the learner —
  // "my favorite kind of learner" was person-directed affect.
  skill_enhancement: "Going deeper in something you already use. I'll watch for the gaps experience papers over.",
  job_switch: "A switch takes courage. We'll build from fundamentals so the new stack stands on something solid.",
  certification: "Syllabus-first it is. I'll keep us honest about coverage, not just confidence.",
}

export function lucyAckTrack(trackName: string): string {
  return `${trackName}, locked in. I know this curriculum well — and from your first lesson, I'll start learning how YOU learn it.`
}

/** The completion beat — Lucy's celebration moment, and the shortest copy she has. */
export const LUCY_COMPLETION = {
  title: "Good.",
  body: "Now I know where to start. The rest I'll learn from your work.",
  cta: "Start learning",
} as const

/**
 * The honest completion states (contract R3: never celebrate unverified work).
 *
 * LUCY_COMPLETION above is the celebration, and it may ONLY be shown at `ready` — when a
 * roadmap actually exists. Onboarding promises a personalised journey; until that journey
 * is built, "Good. Now I know where to start." is a claim the product has not earned. The
 * two states below are what it says instead, and neither pretends.
 */
export const ONBOARDING_PENDING = {
  buildingTitle: "Setting things up…",
  buildingBody: "I'm putting your plan together. This takes a few seconds.",
  failedTitle: "Your answers are saved.",
  // Names exactly what did and did not happen — a learner who is told "something went
  // wrong" cannot tell whether they have to answer everything again.
  failedBody: "I couldn't finish building your plan yet. Nothing you told me was lost.",
  retry: "Try building it again",
  // The escape: a failed roadmap must not trap them in onboarding.
  skip: "Go to dashboard",
} as const

/** Q4 — weekly commitment (R5). Bands, not hours: a learner knows the shape of their
 *  week, not a number, and the Roadmap Service derives an estimate from the band. */
export const LUCY_COMMITMENT = {
  prompt: "How much time do you realistically have each week?",
  sub: "Be honest rather than ambitious — I'll pace everything around this.",
} as const

/**
 * The dashboard starting frame for a zero-evidence learner (S1-4): navigation voiced by
 * Lucy — curriculum is something Mentor OS knows; the learner is not, yet. The knowledge
 * kinds are separated EXPLICITLY, per the prime directive.
 */
export const LUCY_STARTING_FRAME = {
  known: (trackLabel: string) =>
    `I know the ${trackLabel} curriculum inside out. What I don't know yet is you.`,
  promise:
    "Start anywhere below — from your first answer on, I'm learning. And I'll never tell you more about yourself than your evidence can back up.",
  cta: (trackLabel: string) => `Start learning ${trackLabel}`,
  ctaGeneric: "Browse the curriculum",
} as const

/* ───────────────────────── Lesson surface (Lucy Everywhere S2) ─────────────────────────
   S2-6 intro arc (past → current → next), S2-7 explained outro choices, S2-8 verdict
   skeleton (what → why → next). All deterministic; framing tiers mirror practice-framing
   so Lucy can never say something on a lesson she wouldn't say on /practice. */

import type { PracticeSkill, ReasonCode } from "@/domains/learning/api/practice-service"

type LessonSkill = Pick<PracticeSkill, "name" | "state" | "rung" | "provisional" | "attempts"> & {
  reason_codes: ReasonCode[]
}

/** S2-6 — the past beat, honest about what actually happened. */
export function lessonIntroPast(prevTitle: string | null, prevCompleted: boolean): string | null {
  if (!prevTitle) return null
  return prevCompleted
    ? `You've completed “${prevTitle}” — that's the ground we're standing on.`
    : `This builds on “${prevTitle}” — if it feels shaky later, that's the place to look back.`
}

/** S2-6 — the current beat: taught skills + the learner's evidence position. */
export function lessonIntroCurrent(skills: LessonSkill[]): string {
  if (skills.length === 0)
    return "This lesson isn't wired into my skill map yet — I can't track evidence here, but the learning still counts."
  const names = skills.map((s) => s.name).join(" and ")
  const s = skills[0]
  if (s.reason_codes.includes("NO_EVIDENCE"))
    return `Today: ${names}. New ground for you — I have no evidence here yet, so let's make some.`
  if (s.reason_codes.includes("DECAY_REVIEW"))
    return `Today: ${names}. You learned this before and it's fading — this pass will restore it.`
  if (s.reason_codes.includes("WEAK_SKILL"))
    return `Today: ${names}. Your evidence says this needs work — good, that's exactly why we're here.`
  if (s.reason_codes.includes("NO_CHALLENGE_EVIDENCE"))
    return `Today: ${names}. Your quiz evidence looks strong — this is a chance to push toward confirming it in code.`
  if (s.reason_codes.includes("BUILDING_EVIDENCE"))
    return `Today: ${names}. You've started here — every answer sharpens what I know about you.`
  return `Today: ${names}. Your evidence here is solid — this pass keeps it that way.`
}

/** S2-6 — the future beat. */
export function lessonIntroFuture(nextTitle: string | null): string {
  return nextTitle
    ? `After this, “${nextTitle}” is one step closer.`
    : "This is the last lesson of the path — finishing it closes the loop."
}

/** Quiz feedback in her register (Lesson v2): the object is the mistake, never the
 * learner. The explanation that follows carries the actual content. */
export const LUCY_QUIZ = {
  wrongLead: "Let's look at what tripped you:",
  /* Step 2 — the platform remembering, in the learner's own terms. Evidence as
   * lived detail (ADR 0026 §4): what they did and when, never "record retrieved". */
  priorAnswer: (correct: boolean, when: string) =>
    correct ? `You got this ${when}.` : `You missed this ${when}.`,
  priorAttemptCount: (n: number) => ` ${n} attempts so far.`,
  answerAgain: "Answer again",
  /** The exercise was regenerated since — the old answer belongs to a question
   *  the learner can no longer see, so we say that instead of restoring it. */
  priorStale: "You answered an earlier version of this question — it's changed since.",

  /* D24 — Lucy stays reachable DURING the quiz, not only after a miss.
   *
   * Before this, her only entry point in practice appeared after a wrong recorded attempt.
   * A learner stuck BEFORE answering had nowhere to go, which is the moment help is worth
   * most — and the moment they are most likely to guess, poisoning the evidence the quiz
   * exists to collect.
   *
   * Phrased as the learner's own words, not an offer of service ("How can I help you?" is
   * the support-widget register the voice guide bans). It is a quiet link, never a button:
   * the primary action on this screen is answering the question. */
  stuck: "I'm stuck",
  stuckHint: "Ask Lucy — your attempt is saved.",
} as const

/**
 * THE MENTOR LOOP (owner, 2026-07-30 — the interaction model, not a polish pass):
 * Mission → Learn → Check → Practice → Evidence → Reflection → Next Mission.
 * Lucy is present at every BOUNDARY (T-2), never mid-reading; every beat carries
 * information (a real question, a real result) — presence, never filler (B4/S-4).
 */
export const MENTOR_LOOP = {
  /** Intro label — the lesson opens as a mission, not a document. */
  missionTag: "today's mission",
  /** Checkpoint lead — a real retrieval question (B7), mid-lesson, evidence-recording. */
  checkpointLead: "Quick check.",
  /** Post-reading reflection, derived ONLY from what actually happened this session. */
  reflection: (taken: number, solid: number): string =>
    solid === taken
      ? `${taken === 1 ? "One check, solid" : `${taken} checks, all solid`}. The quiz will tell us more.`
      : `${taken} check${taken === 1 ? "" : "s"} — ${solid} solid. The miss is exactly where to look.`,
} as const

/** The Learning Map (owner Phase B — the learner model made visible; the moat).
 * Copy states what the ENGINE believes, at its real confidence, nothing more. */
export const LEARNING_MAP = {
  heading: "Learning map",
  sub: "What I believe about each skill — built only from your evidence.",
  basis: (measured: number, total: number) =>
    measured === 0 ? `${total} skills, none measured yet` : `${measured} of ${total} skills measured`,
  provisionalNote: "* provisional — below the evidence floor",
  viewAll: (n: number) => `All ${n} skills`,
  /** The WHY per row — the engine's own reason codes, spoken. Status alone is a
   * widget; the reason is the intelligence (owner: "status nahi, insight"). */
  reason: {
    NO_EVIDENCE: "unmeasured — your first attempt opens it",
    BUILDING_EVIDENCE: "evidence building — keep going",
    WEAK_SKILL: "needs reinforcement — practice moves it",
    NO_CHALLENGE_EVIDENCE: "quiz-strong — confirm it in code",
    DECAY_REVIEW: "fading — a short review restores it",
    ON_TRACK: "on track",
  } as Record<string, string>,
  /** Slice 3B — the row's next ACTION, one word, from the engine's own reason code
   * (D6: the map's register is per-skill status + its move; the notes card owns the
   * narrative). Codes with no urgent move get no tag — an empty string means the
   * row link itself is the action, and silence beats a filler verb (§3 rule 6). */
  nextAction: {
    WEAK_SKILL: "Practice",
    DECAY_REVIEW: "Review",
    NO_CHALLENGE_EVIDENCE: "Code it",
    NO_EVIDENCE: "Start",
  } as Record<string, string>,
} as const

/** The editor's loop beats (Mentor Loop in the challenge workspace). Fired only by
 * REAL run results — a failed run is a boundary (T-2), and her line points at the
 * work, never the learner. Hints stay costlier than nothing and cheaper than the
 * solution (B9); she nudges toward them only after a repeated wall. */
export const LUCY_EDITOR = {
  runFailedFirst: "Read the error's last line first — it names the spot.",
  runFailedAgain: "Same wall twice. A hint costs less than the solution — take one.",
} as const

/** The outro's evidence strip (Lesson v2 — "I am getting better", made visible):
 * per-skill state straight from the learner model, no XP, no coins. */
export const EVIDENCE_STRIP = {
  heading: "Your evidence here",
  state: {
    unknown: "no evidence yet",
    weak: "needs work",
    developing: "building",
    strong: "solid",
  } as Record<string, string>,
} as const

/** S2-7 — outro choices, each explained, none forced. */
export const LESSON_OUTRO = {
  // Voice guide: "nicely" evaluated with no evidence object — completion is a fact, not a verdict.
  heading: "Done. Where next is your call:",
  challenge: (title: string) =>
    `Try “${title}” — solving it in code is the strongest evidence you can give me.`,
  nextLesson: (title: string) => `Continue to “${title}” — keep the path's momentum.`,
  reviewWeak: (skillName: string) =>
    `Or shore up ${skillName} first — your evidence says it needs attention.`,
  fallback: "Head back to the path and pick your next step.",
} as const

/** S2-8 — the verdict skeleton: WHY beat (WHAT is the judge's card; NEXT is composed). */
export function verdictWhy(passed: boolean, skillName: string | null): string {
  if (passed) {
    return skillName
      ? `This counts as code evidence toward ${skillName} — the strongest kind there is.`
      : "This lesson isn't wired into my skill map yet, so no evidence moves — but the practice is real."
  }
  return "No evidence moves on a miss — a failed attempt is information, not a verdict on you. The judge's notes below are the useful part."
}

export function verdictNext(passed: boolean, hasNextLesson: boolean): string {
  if (passed)
    return hasNextLesson
      ? "Next: carry this into the following lesson while it's fresh."
      : "Next: this path is nearly done — finish it out."
  return "Next: read the notes, adjust, and submit again — evidence comes from the retry."
}

/* ──────────────────────── Mentor Dashboard (Lucy Everywhere S3) ────────────────────────
   S3-1 daily-plan home greeting, S3-2 narrative phrasing (measured activity + current
   standing, NEVER a delta the engine didn't measure), S3-3 readiness basis line, S3-4
   digest copy. All deterministic (F1/F5). */

/** S3-1 — time-of-day greeting. Hour is the CLIENT's local hour. Just the greeting —
 * the plan carries its own heading now (dashboard is action-first, owner 2026-07-30). */
export function lucyDailyGreeting(hour: number, firstName?: string): string {
  const who = firstName ? `, ${firstName}` : ""
  if (hour < 5) return `Late night${who}.`
  if (hour < 12) return `Good morning${who}.`
  if (hour < 17) return `Good afternoon${who}.`
  return `Good evening${who}.`
}

/** Dashboard host copy — short, action-first; never re-introduces her (that was
 * onboarding's job, and repeating it reads as a widget that forgot it met you). */
export const LUCY_HOST = {
  planHeading: "Today's plan",
  /** Warming up: the philosophy in five words, pointed at an action. */
  warmingLine: "Let's gather some evidence.",
  ask: "Ask Lucy",
} as const

/** Zero-evidence dashboard (Sprint 2 R2, owner 2026-08-05): ONE quiet line, never a
 * stat strip of nothing. The three-tile zero block ("Evidence collected 0 / First
 * insight / Consistency: Starting") was three claims of absence dressed as numbers —
 * and the birthplace of two contradictory-copy bugs. Never blank either: an empty
 * dashboard reads as broken; one line gives direction.
 *
 * (The credo line — "Nothing here is guessed…" — was deleted in the same ruling, R4:
 * the product demonstrates its philosophy through the UI; it does not recite it.) */
export const DASHBOARD_ZERO = {
  line: "No evidence yet. It starts with your first lesson.",
  // The learner has an account but no track yet. Deliberately an INVITATION, not a
  // warning: onboarding rulings R1/R2 make this a supported state, so the copy must not
  // treat it as something the learner got wrong. It also promises nothing about a
  // roadmap — that promise is only honest once one exists (R3).
  startTrackTitle: "Let's pick where you're starting",
  startTrackWhy: "A few quick answers and I can shape this around what you're actually after.",
} as const

/** Mentor notes — the honest empty card where patterns will appear (owner IA pass;
 * replaces the social activity feed as the dashboard's default reflective panel).
 *
 * TWO empty states, because they are different truths (owner ruling 2026-08-05, prod
 * finding: a learner with 2 completed lessons, 525 XP and a 2-day streak was told "No
 * evidence yet" ON THE SAME SCREEN as those numbers). Mentor Notes derives from
 * SKILL-ATTRIBUTED evidence, and most curriculum exercises aren't skill-tagged yet
 * (the Skill Tagging Expansion gap) — so "the engine has nothing to pattern-match"
 * and "the learner has done nothing" routinely diverge. `empty` is ONLY for a learner
 * with no activity at all; `emptyActive` acknowledges the visible work and names what
 * is actually missing. "No evidence" ≠ "not enough evidence for insights" — the card's
 * own freeze reopens for exactly one reason: it states something untrue. This did. */
export const MENTOR_NOTES = {
  heading: "Mentor notes",
  empty: "No evidence yet. I'll begin finding patterns after your first lesson.",
  // Owner's wording (2026-08-05) — more conversational than the first draft, same truth.
  emptyActive:
    "I can already see your progress. I'll start pointing out patterns as I gather more evidence for each skill.",
  /** Law 4 disclosure affordance — "based on what, exactly?" is always one tap away. */
  basis: "based on what?",
  basisClose: "okay",
  /** C4 refusal — dismissing tells the engine to never bring this up again. */
  dismissTitle: "Not useful — don't bring this up again",
} as const

/* ─────────── Mentor Notes narrator — the Observation Engine, spoken (ADR 0024 Slice 2) ───────────
 *
 * The engine DECIDED (deterministic rules over evidence, backend); this only SPEAKS.
 * No LLM anywhere in this path (D1, owner-reaffirmed 2026-07-30). Governed by the five
 * stance laws (Voice Guide §7, Amendment 1).
 *
 * SYNTHESIS, NOT ENUMERATION (owner review of the first pass, 2026-07-30): the first
 * version rendered one line per observation and read as "4 database observations
 * printed one after another" — including a same-skill contradiction ("keeps slipping"
 * + "strong on quizzes"). Lucy doesn't enumerate observations; she synthesizes them
 * into ONE thought: one narrative → one key insight (a single focus skill, its
 * observations MERGED into one coherent claim) → one joint next step. Everything else
 * stays in the payload, revealed under "based on what?" (law 4) — and the other
 * surfaces (Learning Map rows, Continue) carry their own roles (D6).
 *
 * The server's `statement_seed` stays the canonical inspectable claim; the spoken
 * lines are voice, never a second source of truth.
 */

export interface MentorNoteObservation {
  id: string
  kind: string
  skill_id: string
  skill_name: string
  confidence: string
  evidence_count: number
}

export interface MentorNotesNarration {
  /** The whole card's spoken text: 1–3 short lines forming one thought. */
  lines: string[]
  /** The single skill the narration is about (the CTA's target), if any. */
  focusSkillId: string | null
  focusSkillName: string | null
}

/** C8 rendered in plain words (contract D3/D7): confidence is carried, not manufactured. */
export function confidenceLabel(confidence: string): string {
  return confidence === "high" ? "consistent pattern" : "early signal"
}

const ISSUE_RANK: Record<string, number> = {
  WEAK_SKILL_PERSISTENT: 0,
  DECAY: 1,
  QUIZ_STRONG_CODE_MISSING: 2,
}

/* Law 4, sharpened at the owner's refinement review (2026-07-30): raw analytics
 * ("12 attempts in") read as system output even inside a warm sentence. The spoken
 * line carries the evidence as the learner LIVED it — effort given, not counts
 * counted; exact numbers stay in the "based on what?" disclosure. And it must never
 * overstate: evidence_count is attempts observed, not misses. */
function focusInsight(kinds: Set<string>, name: string, onlyIssue: boolean): string {
  // Defensive merge: if the engine ever emits both again (pre-v2 rows on an old
  // deployment), the contradiction resolves into the coherent code-gap story.
  if (kinds.has("WEAK_SKILL_PERSISTENT") && kinds.has("QUIZ_STRONG_CODE_MISSING"))
    return `You're answering ${name} well — the gap is proving it in code, and that's what's left.`
  if (kinds.has("WEAK_SKILL_PERSISTENT"))
    return onlyIssue
      ? `${name} is the only thing still resisting. You've given it real work — it just hasn't settled yet.`
      : `You've been putting real work into ${name}, and it still isn't settling.`
  if (kinds.has("DECAY"))
    return `You had ${name} solid — it's been quiet lately and is starting to fade. A short review brings it back.`
  if (kinds.has("QUIZ_STRONG_CODE_MISSING"))
    return `You answer ${name} well — proving it in code is the step left.`
  return ""
}

/** One narration over the whole observation set. Deterministic; same inputs, same words. */
export function narrateMentorNotes(
  obs: MentorNoteObservation[],
  rec: { skill_id: string; skill_name: string } | null,
): MentorNotesNarration {
  // Per-skill grouping first — a skill is ONE subject, however many observations it
  // has. (No iterator spreads: the build targets pre-ES2015 iteration.)
  type SkillGroup = { name: string; kinds: Set<string>; attempts: number; rank: number }
  const bySkill = new Map<string, SkillGroup>()
  for (const o of obs) {
    const s = bySkill.get(o.skill_id) ?? { name: o.skill_name, kinds: new Set<string>(), attempts: 0, rank: 9 }
    s.kinds.add(o.kind)
    s.attempts = Math.max(s.attempts, o.evidence_count)
    s.rank = Math.min(s.rank, o.kind in ISSUE_RANK ? ISSUE_RANK[o.kind] : 9)
    bySkill.set(o.skill_id, s)
  }
  const issues: Array<[string, SkillGroup]> = []
  let strongCount = 0
  bySkill.forEach((s, id) => {
    if (s.rank < 9) issues.push([id, s])
    else if (s.kinds.has("STRONG_CONFIRMED")) strongCount++
  })
  issues.sort(([, a], [, b]) => a.rank - b.rank || a.name.localeCompare(b.name))

  // Nothing moving: the holding line IS the note (licensed — strong evidence exists).
  if (issues.length === 0) {
    return {
      lines: strongCount > 0 ? ["What I'm watching is holding. Nothing needs rescuing right now."] : [],
      focusSkillId: null, focusSkillName: null,
    }
  }

  // ONE focus: the engine's top recommendation when it points at an observed issue,
  // else the highest-ranked issue. The narration never discusses a second skill.
  const focusEntry = (rec && issues.find(([id]) => id === rec.skill_id)) || issues[0]
  const [focusId, focus] = focusEntry

  const lines: string[] = []
  // Law 5: positive framing only when licensed — confirmed-strong evidence exists.
  if (strongCount > 0) lines.push("Most of this is settling.")
  lines.push(focusInsight(focus.kinds, focus.name, issues.length === 1))
  // Others exist but are not enumerated — the map carries them; she stays on one thing.
  if (issues.length > 1) lines.push("One thing at a time — we'll come back to the rest.")
  // Law 3: the joint next step. NO minutes: the engine's est_minutes is a design
  // constant, not learner evidence — an unbacked number is a claim Lucy can't
  // justify, so it is omitted (owner ruling 2026-07-30: every claim explainable).
  if (rec) {
    lines.push(
      rec.skill_id === focusId
        ? "Let's finish that first."
        : `Let's take ${rec.skill_name} next.`,
    )
  }
  return {
    lines: lines.filter(Boolean),
    focusSkillId: focusId,
    focusSkillName: focus.name,
  }
}

/** The single action under the narration — the one place the dashboard says it. */
export const MENTOR_NOTES_CTA = "Practice it now"

/** The explicit finish-reading act (state machine D4). The learner says it; Lucy
 * only explains why she asks — reading is never tracked (C5), only told. */
/* The declaration, and what it is NOT (owner, 2026-08-07).
 *
 * The mechanism was always right — `finishReading` records an ACT and nothing else, and the
 * lesson completes from evidence (quiz_done). But learners read "Finish Reading" as "finish
 * the lesson", so the owner's diagnosis was exact: *"Hum UX problem ko implementation problem
 * samajh rahe the. Asal me woh presentation problem thi."*
 *
 * Two fixes, both copy: the button speaks in the learner's voice so it reads as a claim they
 * are making ("I've finished reading"), not a state the system is setting; and `handoff` says
 * outright what completes the lesson, so the button cannot be mistaken for the end. */
export const LESSON_FINISH = {
  cta: "I've Finished Reading",
  note: "You tell me when the read-through is done — I never track it.",
  /** Stated plainly, because the whole confusion was an unstated handoff. */
  handoff: "Next: check your understanding — the quiz is what completes this lesson.",
  done: "Reading complete",
  next: "Ready for your checkpoint?",
} as const

/** The Checkpoint Overlay (Step 2C). Lucy is the MENTOR here, never the examiner
 * (owner ruling): she frames the moment and hands over; the system owns the
 * question. Skipping is a real, unpunished choice — "Keep reading" is offered as
 * plainly as answering, and it costs the learner nothing. */
export const CHECKPOINT = {
  lead: "Let's check this before we move on.",
  label: (n: number, total: number) => `Quick Check · ${n} of ${total}`,
  /** The inline trigger in the reading flow — never a sticky reminder. */
  trigger: "Take the quick check",
  close: "Keep reading",
  closeAnswered: "Back to the lesson",
} as const

/* ─────────── The finish moment (Step 2D) ───────────
 * Owner's governing principle: *"Don't optimize for perfectly truthful sentences.
 * Optimize for truthful mentor moments."* The learner must leave feeling progress
 * happened, without Lucy ever claiming more than the evidence supports.
 *
 * THE RULE, verbatim: **Lucy never claims mastery from a quiz. She may acknowledge
 * visible improvement.** So: no "you understand X now" (quiz evidence cannot license
 * it — C8, memorize-vs-understood), and no narrating the attempt history back at the
 * learner ("you missed #4 the first time") — that reads as analytics, not a mentor.
 * The specifics stay behind "based on what?"; the moment stays warm and unspecific.
 */
export const FINISH = {
  /** Evidence, plainly. No score/100, no grade, no XP, no confetti. */
  result: (correct: number, total: number) => `${correct} of ${total}.`,
  /** Shown ONLY when something demonstrably moved (a question answered wrong before
   *  and right now). Celebrates the improvement; claims nothing about understanding. */
  improved: [
    "Nice. Something clicked there.",
    "That landed better this time.",
  ] as const,
  /** The beat that asks for NOTHING (owner addition). Completion is allowed to land
   *  before the next step appears — a CTA that arrives instantly steals the payoff.
   *  Owner review: a single neutral line read as generic dialog, so the beat now
   *  belongs to the learner's journey — it closes something and points forward,
   *  without ever claiming what they learned. */
  breaths: [
    "Good. That's one less thing to worry about.",
    "Good. We can leave that behind now.",
    "Good. Let's carry this forward.",
  ] as const,
  /** How long the moment breathes before the next step fades in. */
  breathMs: 2000,
  reviewLead: (n: number) => (n === 1 ? "One slipped. Let's look." : `${n} slipped. Let's look.`),
  reviewProgress: (i: number, n: number) => `${i} of ${n}`,
  reviewYourAnswer: "You answered",
  reviewNext: "Next",
  reviewLast: "That's all of them",
  /** ONE next step, never a menu (D6). */
  ctaChallenge: "Prove it in code",
  ctaPractice: (skill: string) => `Practice ${skill}`,
  ctaNextLesson: "Continue",
  ctaLesson: "Back to the lesson",
} as const

function seededIndex(seed: string, n: number): number {
  let h = 0
  for (let i = 0; i < seed.length; i++) h = (h * 31 + seed.charCodeAt(i)) >>> 0
  return h % n
}

/** Deterministic picks — the same finish shows the same words, every time. */
export function finishImprovedLine(seed: string): string {
  return FINISH.improved[seededIndex(seed, FINISH.improved.length)]
}
export function finishBreathLine(seed: string): string {
  // Offset so a lesson doesn't draw the same slot from both lists.
  return FINISH.breaths[seededIndex(`${seed}:breath`, FINISH.breaths.length)]
}

/* ─────────── Resume continuity (Step 2E) ───────────
 * Owner's bar: restore CONTEXT, not just state — *"Lucy remembers where I stopped,
 * what I was doing, and what makes sense next."*
 *
 * TWO RULINGS THAT SHAPE THIS (2026-08-01):
 *  · **State, never elapsed time.** There is no "returning learner" concept, no
 *    threshold, no time arithmetic anywhere in this path. "You were halfway through
 *    HTTP API Design" is equally true after 15 minutes and after 5 days, so the card
 *    is ALWAYS contextual and one whole class of wrongness disappears.
 *  · **No absence-aware language** (Voice Guide unchanged, C1/C2/C9): no "Welcome
 *    back", no day counts, no "where have you been". Neutral continuation only —
 *    the "where we stopped" line IS the opener, so no greeting is needed at all.
 *
 * One register per rung of the ladder: the sentence must name where they actually
 * stopped, or "halfway through" is decoration rather than memory.
 */
export const RESUME = {
  reading: "You stopped partway through the reading.",
  quizWaiting: (waiting: number) =>
    `Your checkpoint is waiting — ${waiting} ${waiting === 1 ? "question" : "questions"} left.`,
  reviewPending: (n: number) =>
    `${n} ${n === 1 ? "answer is" : "answers are"} still worth another look.`,
  practiceLeft: "Reviewed — proving it in code is what's left.",
  readyNext: "Ready for what's next?",
  /** Neutral continuation, never a greeting (ruling 1). */
  cta: "Let's continue",
} as const

/* ─────────── Journey Authority — the ONE vocabulary for acts (contract D5) ───────────
 *
 * The Authority decides WHICH act. This decides how that act is SPOKEN — and it is the
 * only place that does. No screen writes its own CTA copy, because the CTA is precisely
 * where five-words-for-one-thing grows back (walkthrough W2 found exactly that for state
 * names; the next step's label is the same trap one level down).
 *
 * `kicker` is the quiet uppercase lead-in above a card. `cta` is the button. Neither
 * explains WHY — the Observation Engine owns that (A1), and two why-generators
 * contradicting each other is the audit this came from, in miniature.
 */
export const JOURNEY_ACTS: Record<JourneyAct, { kicker: string; cta: string }> = {
  read_lesson: { kicker: "Up next", cta: "Start the lesson" },
  finish_reading: { kicker: "Where you left off", cta: "Let's continue" },
  // The line that could not be said before: Resume's finest word was "continue_lesson",
  // so a learner who had finished reading was told to continue reading.
  take_quiz: { kicker: "Your checkpoint is waiting", cta: "Take the Quick Check" },
  review_answers: { kicker: "Worth another look", cta: "Review your answers" },
  continue_practice: { kicker: "Prove it in code", cta: "Practice this" },
  next_lesson: { kicker: "Up next in your path", cta: "Next lesson" },
  next_path: { kicker: "Start your next path", cta: "Begin the path" },
  review_due: { kicker: "Review is due", cta: "Start the review" },
  start_track: { kicker: "Start your track", cta: "Begin" },
  all_caught_up: { kicker: "All caught up", cta: "Continue your learning" },
}

/** Where the learner stopped, from the ladder's own facts. Empty string = nothing
 *  true to say (a lesson they have never opened is not a resume). */
export function resumeWhere(
  state: string | undefined,
  facts?: { gradeable_total: number; gradeable_attempted: number; wrong_answers: number },
  /** The Journey Authority's act, when the caller has it. The canonical ladder has no
   *  "finished reading" state — `reading` spans until the quiz — so the act is the only
   *  input that can tell "stopped partway" apart from "told us the read-through is
   *  done". Pre-Sprint-2 gate finding #1 (2026-08-04): right after Finish Reading, this
   *  line said "You stopped partway through the reading." under a "Take the Quick
   *  Check" CTA — contradicting the learner's own explicit act four pixels above. */
  act?: string,
): string {
  if (!state || state === "unread") return ""
  if (state === "reading") {
    const left = (facts?.gradeable_total ?? 0) - (facts?.gradeable_attempted ?? 0)
    // Mid-quiz is a different stopping point from mid-reading, and saying the
    // wrong one is worse than saying nothing.
    if ((facts?.gradeable_attempted ?? 0) > 0 && left > 0) return RESUME.quizWaiting(left)
    // Reading is DONE (the act already moved past it): the kicker + CTA carry the whole
    // truth, and any "where you stopped" sentence here would either repeat them or lie.
    if (act === "take_quiz") return ""
    return RESUME.reading
  }
  if (state === "quiz_done") {
    const wrong = facts?.wrong_answers ?? 0
    return wrong > 0 ? RESUME.reviewPending(wrong) : RESUME.practiceLeft
  }
  if (state === "reviewed") return RESUME.practiceLeft
  return RESUME.readyNext // practiced | mastered
}

/** Learner-facing names for the canonical ladder (state machine D1) — one home,
 * every surface renders these words, none invents its own. */
export const LESSON_STATE_LABELS: Record<string, string> = {
  unread: "Not started",
  reading: "Reading",
  quiz_done: "Quiz done",
  reviewed: "Reviewed",
  practiced: "Practiced",
  mastered: "Mastered",
}

/** Re-entry into the review walk (2D). The Step-1 stopgap — a checkbox claiming
 * "I've reviewed my mistakes" — is gone: the learner reviews by reviewing. */
export const QUIZ_REVIEW = {
  cta: "Review them",
  note: (wrong: number) =>
    `${wrong} ${wrong === 1 ? "answer" : "answers"} still worth a look.`,
} as const

/** D22 — the quiz stepper's own chrome. One question per screen, so the surface
 *  needs words for POSITION and for MOVEMENT, which no other register owned.
 *
 *  `last` is deliberately not "Finish quiz": the final Next is also reachable with
 *  questions skipped (skipping stays a non-event here, exactly as at the checkpoint),
 *  and a label that promises completion would be a claim the ladder hasn't made. */
export const QUIZ_NAV = {
  position: (i: number, n: number) => `Question ${i} of ${n}`,
  prev: "Previous",
  next: "Next",
  last: "Finish",
  backToQuestions: "Back to the questions",
  /** The end panel, when the learner stepped past questions without answering.
   *  States the fact; never scolds, never blocks. */
  unanswered: (n: number) =>
    `${n} ${n === 1 ? "question is" : "questions are"} still unanswered — they're waiting whenever you are.`,
} as const

/* ─────────── Slice 3 registers — same engine, one character, distinct voices (D6) ───────────
 * Mentor Notes states the INSIGHT. The map holds per-skill STATUS + its move. The
 * Continue card answers WHY THIS LESSON NOW. Chat INVITES. No surface repeats
 * another's sentence; all of them speak only what the engine decided (ADR 0026). */

/** Slice 3A — the Continue card's because-clause. One quiet line under the title.
 *  It cites ONLY this lesson's own evidence states: skill-dependency edges do not
 *  exist in the engine, so "you're ready because <other skill> is stable" would be
 *  a fabricated readiness claim (Learning Map honesty rules apply here too).
 *  Nothing true to say → empty string → the card renders exactly as before. */
export function continueBecause(
  /** The Journey Authority's `reason_code` (A1) — NOT the legacy `resume_reason`.
   *  One reason vocabulary; the old key is deprecated and has no readers left. */
  reason: string,
  skills: { name: string; reason_codes: string[] }[],
): string {
  const find = (code: string) => skills.find((s) => s.reason_codes.includes(code))
  // Mid-lesson rungs: the act itself already names what is pending, so the "why" only
  // has to say why it is worth picking back up.
  // LESSON_NOT_OPENED gets its OWN line: it used to share READING_NOT_FINISHED's copy,
  // which told a learner who had never opened the lesson "you're partway through" —
  // factually false, and directly beside a correct "Not started" badge. Journey
  // Authority 2.0.2 made this the standard first card after any track switch, which is
  // what surfaced it. Truth over warmth (constitution T5): Lucy never claims progress
  // that does not exist.
  if (reason === "LESSON_NOT_OPENED")
    return "A fresh start — this is where your track begins."
  if (reason === "READING_NOT_FINISHED")
    return "You're partway through — let's pick it back up."
  if (reason === "QUIZ_UNATTEMPTED")
    return "You've read it — the check is what turns that into evidence."
  if (reason === "WRONG_ANSWERS_UNREVIEWED")
    return "A couple of answers are worth another look before moving on."
  if (reason === "PRACTICE_NOT_STARTED" || reason === "PRACTICE_NOT_MASTERED")
    return "You understood it — this is where it goes into code."
  // A3's honest case: we are moving on because we cannot measure, not because we
  // measured. Say the second half plainly rather than implying mastery (C8).
  if (reason === "MASTERY_EVIDENCE_UNAVAILABLE")
    return "Nothing left to prove here yet — let's keep moving."
  if (reason === "REVIEW_SCHEDULED") {
    const fading = find("DECAY_REVIEW")
    return fading
      ? `Because ${fading.name} is fading — this pass restores it.`
      : "Because review is due — this keeps what you built."
  }
  // PATH_COMPLETE / NO_TRACK_STARTED / LESSON_MASTERED: say what the evidence HERE shows.
  const weak = find("WEAK_SKILL")
  if (weak) return `Because ${weak.name} still needs work — this lesson trains it.`
  const gap = find("NO_CHALLENGE_EVIDENCE")
  if (gap) return `Because ${gap.name} is quiz-strong — here's where it goes into code.`
  const building = find("BUILDING_EVIDENCE")
  if (building) return `Because your ${building.name} evidence is building — this keeps it moving.`
  if (skills.length > 0 && skills.every((s) => s.reason_codes.includes("NO_EVIDENCE")))
    return "New ground — I have no evidence here yet, so let's make some."
  return ""
}

/** Slice 3C — chat opens KNOWING (D6): a deterministic invitation derived from the
 *  same active observations the notes narrate. Register is a question — chat is
 *  conversation — and it never repeats the notes' insight sentence. Null → the
 *  default opener ("What are we working on?"). */
export function chatOpener(obs: MentorNoteObservation[]): string | null {
  if (obs.length === 0) return null
  const n = narrateMentorNotes(obs, null)
  if (n.focusSkillId && n.focusSkillName) {
    const kinds = new Set(obs.filter((o) => o.skill_id === n.focusSkillId).map((o) => o.kind))
    if (kinds.has("WEAK_SKILL_PERSISTENT"))
      return `I noticed ${n.focusSkillName} is still resisting. Want to work through it together?`
    if (kinds.has("DECAY"))
      return `${n.focusSkillName} has started to fade. Want to bring it back?`
    if (kinds.has("QUIZ_STRONG_CODE_MISSING"))
      return `You answer ${n.focusSkillName} well — want to try proving it in code?`
  }
  const strong = obs.find((o) => o.kind === "STRONG_CONFIRMED")
  if (strong) return `${strong.skill_name} held up in code. What are we working on today?`
  return null
}

/** Chat surface (owner IA pass 2026-07-30) — contextual, never ChatGPT-generic.
 * Lucy already knows the curriculum and infers the current lesson, so the starters
 * assume context instead of asking the learner to construct a prompt. */
export const LUCY_CHAT = {
  /** Her opening line on an empty chat — a question, not a role announcement. */
  emptyLine: "What are we working on?",
  studying: (label: string) => `You're studying ${label}.`,

  /**
   * D11 (dogfood, 2026-08-07): the starters were five fixed strings shown directly beneath
   * a banner reading "Grounded in this lesson — Lucy already knows what you're studying."
   * The banner was telling the truth (the grounding works: `ChatSession.lesson_id` folds the
   * sections into the system prompt, and an absent scope infers the lesson from
   * LessonProgress) — but the buttons underneath asked the learner to construct a prompt as
   * if she knew nothing. That contradiction is what made Lucy feel like she had forgotten
   * the lesson.
   *
   * `title` NAMES the lesson only when we actually have it. With no title the generic set
   * stands, unchanged — a starter that says "this lesson" when Lucy could not resolve one
   * would be the same class of claim as "Return to lesson" after a refresh: confident about
   * something unknown. Honesty over apparent intelligence.
   */
  starters: (title?: string | null): string[] =>
    title
      ? [
          `Explain ${title} in simple terms.`,
          `Test me on ${title}.`,
          `Show me another example from ${title}.`,
          "I'm stuck.",
          "Review my understanding.",
        ]
      : [
          "I'm stuck.",
          "Test me on today's lesson.",
          "Show me another example from this lesson.",
          "Why is this important?",
          "Review my understanding.",
        ],
} as const

/** S3-2 — a fact about sustained correct evidence this week. Activity, not a trend. */
export function narrativeAdvanced(name: string, correctAttempts: number): string {
  return `This week you put real evidence behind ${name} — ${correctAttempts} correct ${
    correctAttempts === 1 ? "answer" : "answers"
  }.`
}

/** S3-2 — the one skill still below the assertion floor. Direction, never guilt. */
export function narrativeNeeds(name: string): string {
  return `${name} still needs more evidence — a short practice session will move it.`
}

/* ──────────────────────── Continuous presence (Lucy Everywhere S4) ────────────────────────
   S4-1 timeline group labels, S4-2 compact-card lines. Timeline entry text itself is
   server-seeded (`title_seed`) so history never drifts between consumers. */

export const LUCY_TIMELINE = {
  heading: "Your journey with Lucy",
  recentHeading: "Recently",
  groups: { today: "Today", yesterday: "Yesterday", week: "This week", earlier: "Earlier" },
} as const

export const LUCY_COMPACT = {
  working: (trackLabel: string) => `You're working on ${trackLabel}.`,
  // Voice guide: "watching your evidence" was C5's vocabulary — surveillance-shaped.
  workingGeneric: "Your evidence is building.",
  items: (n: number, minutes: number) =>
    `${n} focus item${n === 1 ? "" : "s"} today (~${minutes} min).`,
  moved: (k: number) => `${k} moved forward already.`,
  warmingUp: "Still getting to know you — every answer teaches me more.",
  cta: "See today's plan",
} as const

export const MENTOR_HOME = {
  narrativeHeading: "Your week, as I measured it",
  readinessBasis: (count: number) => `Based on ${count} measured skill${count === 1 ? "" : "s"}.`,
  readinessTitle: (technology: string) => `${technology} readiness`,
  practiceCta: "Practice it now",
} as const

/** Prettify a technology slug for copy when only the slug is at hand (hot path — no fetch). */
export function prettyTrack(slug: string): string {
  const KNOWN: Record<string, string> = {
    python: "Python", javascript: "JavaScript", dotnet: ".NET",
  }
  if (KNOWN[slug]) return KNOWN[slug]
  return slug.split("-").map((w) => w.charAt(0).toUpperCase() + w.slice(1)).join(" ")
}

/* ─────────── LJX Phase A — Today's Mission (one planner, many renderers) ───────────
 * The mission renderer PHRASES seeds the composer derived; it never invents work,
 * numbers, or reasons (Article V). Golden rule (owner, 2026-08-05): the mission
 * never exposes implementation — outcome language only, no "3 MCQs". Budget renders
 * as a LABEL, never minutes (owner Q3: people can't estimate minutes). */
export const MISSION = {
  heading: "Today's Mission",
  /** Budget labels — the learner-facing face of the internal minute cap. */
  budget: {
    light: "A light day",
    normal: "A normal session",
    focused: "A focused session",
    deep: "A deep session",
  } as Record<string, string>,
  /** Evidence-framed progress (owner amendment 2) — never a checkbox count. */
  evidence: (done: number, total: number) =>
    total === 0 ? "" : `${done} of ${total} evidence goal${total === 1 ? "" : "s"} completed`,
  /** Honest cold start (D3) — same warming-up stance as presence, mission register. */
  warmingUp: "I'm still learning how you learn. Do a lesson or two and your first mission will be ready.",
  /** All items done/skipped. Promise-safe: states only what happened + the one thing
   *  the composer is BOUND to do (a new mission next day) — nothing about content. */
  complete: "Today's mission is complete. Anything more today is a bonus — tomorrow brings a fresh one.",
  /** A5 reflection (D8): phrases ONLY composer-bound facts. Zero → empty string —
   *  absence is silence, never "nothing due tomorrow!" filler. */
  reflectionTomorrow: (reviewsDue: number) =>
    reviewsDue > 0
      ? `${reviewsDue} review${reviewsDue === 1 ? " is" : "s are"} already due by tomorrow — they'll be waiting in your next mission.`
      : "",
  error: "Your mission didn't load.",
  retry: "Try again",
  skip: "Skip today",
  skippedLabel: "Skipped for today",
  doneLabel: "Evidence in",
  /** The because-line for review items — the composer's `review_due` fact, phrased. */
  reviewBecause: "Because review is due — this keeps what you built.",
} as const

/* ─────────── ADR 0030 S3 — Lucy explains the plan (JS-4 + JS-7) ───────────
 * The projection API stays SEMANTIC: it returns `reason_codes`, never prose. This
 * layer is the only place those codes become language.
 *
 * **JS-7 — Lucy TRANSLATES reason codes; she never INTERPRETS them (owner rule).**
 * Every sentence below restates a fact Mentor OS actually recorded. She must never add
 * an inner state she was never told — no "you'll probably enjoy this", no "you're
 * motivated today", no "you seem excited". Those are observations the engine never
 * made, and a mentor who invents feelings is the trust failure this architecture exists
 * to prevent.
 *
 * An unknown code falls SILENT rather than being improvised around (Article V) — which
 * also means the backend can add a code before this map knows it, without ever putting
 * a guess in Lucy's mouth. */
/** Each code carries its phrasing AND its evidence strength (JS-9). The hedge lives
 *  INSIDE the phrase, never in the arrangement — because JS-8 forbids reordering, and
 *  grouping clauses by strength would be exactly that. So a soft clause stays soft in
 *  whatever position the engine put it.
 *
 *  - `fact`       — deterministic; state it plainly.
 *  - `observation`— inferred from behaviour; hedge it ("also", "seem to"). Never assert
 *                   "this is the best time for you" — the engine measured a pattern,
 *                   not an optimum.
 *  - `preference` — the learner's own stated choice; attribute it to them, never claim
 *                   to know them ("the preference you chose", not "I know you prefer"). */
const PLAN_REASONS: Record<string, { text: string; strength: "fact" | "observation" | "preference" }> = {
  REVIEW_DUE: { text: "this review is due, and a pass now keeps what you built", strength: "fact" },
  CURRENT_LESSON: { text: "it continues the lesson you're on", strength: "fact" },
  NEXT_IN_SEQUENCE: { text: "it's the next step in your path", strength: "fact" },
  CURRENT_PATH: { text: "it belongs to the path you're working through", strength: "fact" },
  CHECKPOINT_AFTER_LESSONS: { text: "it checks what these lessons taught you", strength: "fact" },
  MATCHES_LEARNER_RHYTHM: { text: "it also seems to match the rhythm you've settled into", strength: "observation" },
  USING_STATED_PREFERENCE: { text: "I'm following the study preference you chose", strength: "preference" },
}

export const PLAN = {
  heading: "Your Plan",
  /** Honest cold start — the projection exists, the rhythm claim does not yet. */
  warmingUp: "I'm still learning your rhythm. For now I'm spacing things evenly.",
  /** Rendered beside a date the learner selected in the future. */
  recommended: "Recommended",
  /** Never "due"/"overdue"/"late" — those concepts do not exist (JS-1/D3). */
  today: "Today",
  empty: "Nothing recommended for this day.",
} as const

/** Translate an item's reason codes into one sentence.
 *
 *  **JS-8 — order is preserved exactly as the engine emitted it.** The engine's order IS
 *  the priority (a due review outranks a rhythm note), so re-sorting for smoother prose
 *  would silently re-rank the reasons. Codes with no phrasing are dropped, never
 *  guessed; no codes at all ⇒ empty string ⇒ the caller renders nothing. */
export function explainPlanItem(reasonCodes: string[]): string {
  const parts = (reasonCodes || []).map((c) => PLAN_REASONS[c]?.text).filter(Boolean)
  if (parts.length === 0) return ""
  const joined =
    parts.length === 1 ? parts[0]
      : `${parts.slice(0, -1).join(", ")} and ${parts[parts.length - 1]}`
  return `Because ${joined}.`
}

/** Explain a SEQUENCE of items without repeating yourself.
 *
 *  Owner review (2026-08-06): the same three clauses on five consecutive days made
 *  Lucy sound like a form letter — "a learner stops reading after the third line."
 *  So a reason code is spoken ONCE per plan; later items keep only what is new about
 *  them, and an item whose reasons have all been said already falls silent rather than
 *  padding. JS-8 still holds: within each item the engine's order is untouched, and
 *  suppression only ever REMOVES clauses, never reorders them. */
export function explainPlanSequence(items: { reason_codes: string[] }[]): string[] {
  const seen = new Set<string>()
  return (items || []).map((item) => {
    const fresh = (item.reason_codes || []).filter((c) => !seen.has(c))
    fresh.forEach((c) => seen.add(c))
    return explainPlanItem(fresh)
  })
}

/* ─────────── The Journey — narrator copy (ADR 0031 Am.1, v5 approved) ───────────
 * Journey-Lucy NARRATES position; she never briefs the day (that voice belongs to
 * the Dashboard) and never says "I". Identity lines are owner-authored curriculum
 * assets rendered verbatim; everything else here is a template over engine facts.
 * The defining sentence this copy serves: the learner should leave feeling they
 * ADVANCED THROUGH a curriculum, not viewed one. */
export const STORY = {
  kicker: "Your journey",
  /** v1 observation: a plain fact over today's first step. The aspirational form
   *  ("Today you'll make your first endpoint") arrives with outcome metadata. */
  observation: (title: string) => (title ? `Today: ${title}.` : ""),
  continueCta: "Continue →",
  todayLabel: "Today",
  /** The page never ends with completion — the road keeps going (owner rule). */
  ending: "The journey continues…",
  /** Chapter sub-line when the previous path is crossed — position, not praise. */
  crossed: (prevName: string) => (prevName ? `${prevName} is crossed — everything ahead assumes it.` : ""),
} as const
