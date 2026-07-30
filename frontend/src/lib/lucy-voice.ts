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
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */

/**
 * Voice-guide rewrite (owner sign-off 2026-07-30, resolving audit item 1): she may say
 * her NAME at first contact — identification — but never her ROLE. "I'm your mentor.
 * Not a chatbot with a syllabus" was a positioning statement in the character's mouth
 * (Experience Pass, Exhibit B); the role is demonstrated by the first exchange instead.
 * Article V honesty survives in three words: "I don't know you yet."
 */
export const LUCY_WELCOME = {
  title: "Hi — I'm Lucy.",
  lines: [
    "I know this curriculum. I don't know you yet.",
    "Let's change that.",
  ],
  // "Let's set up together" read as product copy; two words in her register instead.
  cta: "Let's begin.",
  skip: "Skip the intro",
} as const

/** Lucy's prompt per wizard step — same steps, her voice. */
export const LUCY_STEP_PROMPTS: Record<number, { prompt: string; sub: string }> = {
  1: { prompt: "So — what brings you here?", sub: "This shapes what I watch for as you learn. Be honest; there's no wrong answer." },
  2: { prompt: "Tell me a little about you.", sub: "Your name, and where you are in your journey — so I pitch things right." },
  3: { prompt: "Which track should we build around?", sub: "Pick your main technology. Everything else can change later." },
  4: { prompt: "What matters most to you right now?", sub: "I'll prioritize these when I plan your days." },
  5: { prompt: "How much runway do we have?", sub: "I'll size the plan to fit — honest pace beats heroic pace." },
  6: { prompt: "Here's what I heard.", sub: "Check me — then we start, and I start learning you." },
}

/** Acknowledgments keyed on the wizard's goal ids. */
export const LUCY_ACK_GOAL: Record<string, string> = {
  interview_prep: "Interview prep — good. Then evidence matters double: I'll push you to confirm things in code, not just recognize answers.",
  // Voice guide rule 5 (A3): the sentence's object is the act, never the learner —
  // "my favorite kind of learner" was person-directed affect.
  skill_enhancement: "Going deeper in something you already use. I'll watch for the gaps experience papers over.",
  job_switch: "A switch takes courage. We'll build from fundamentals so the new stack stands on something solid.",
  certification: "Syllabus-first it is. I'll keep us honest about coverage, not just confidence.",
}

/** Acknowledgments keyed on the wizard's experience values. */
export const LUCY_ACK_EXPERIENCE: Record<string, string> = {
  fresher: "Fresh start — that means zero bad habits to unlearn. I'll begin from real fundamentals.",
  "1-3_years": "A base to build on. I'll respect what you know — once you show me what that is.",
  "3-5_years": "Solid mileage. My job is finding what's rusty and what was never quite load-bearing.",
  senior: "Senior — then you know the difference between recognizing and knowing. That's exactly what I measure.",
}

export function lucyAckTrack(trackName: string): string {
  return `${trackName}, locked in. I know this curriculum well — and from your first lesson, I'll start learning how YOU learn it.`
}

export function lucyAckFocus(count: number): string {
  if (count === 1) return "One clear priority. Focus like that makes my job easier."
  return `${count} priorities noted. I'll weigh these when I plan your days.`
}

export function lucyAckTimeline(weeks: number): string {
  if (weeks <= 2) return "Two weeks — a sprint. I'll keep every session sharp; no filler."
  if (weeks <= 4) return "Four weeks — balanced. Enough time to build, enough pressure to move."
  if (weeks <= 6) return "Six weeks — thorough. We can afford to fix foundations properly."
  return "Eight weeks — a deep dive. We'll go at understanding's pace, not the calendar's."
}

export const LUCY_COMPLETION = {
  title: "Setup done. Now the real part begins.",
  body: "I know your goal — but I still don't know YOU. From your first lesson onward, every answer and every line of code teaches me what you actually know. Let's find out together.",
  cta: "Start learning",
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

import type { PracticeSkill, ReasonCode } from "../services/practice-service"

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

/** S3-1 — time-of-day greeting for the plan hero. Hour is the CLIENT's local hour. */
export function lucyDailyGreeting(hour: number, firstName?: string): string {
  const who = firstName ? `, ${firstName}` : ""
  if (hour < 5) return `Late night${who}. Here's today's plan.`
  if (hour < 12) return `Good morning${who}. Here's today's plan.`
  if (hour < 17) return `Good afternoon${who}. Here's today's plan.`
  return `Good evening${who}. Here's today's plan.`
}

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
  digestHeading: "Your week with Lucy",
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
