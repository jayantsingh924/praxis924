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

export const LUCY_WELCOME = {
  title: "Hi — I'm Lucy.",
  lines: [
    "I'm your mentor here. Not a chatbot with a syllabus — a mentor.",
    "Here's my honest starting point: I don't know you yet. I don't know what you're strong at, what's rusty, or what you've never touched.",
    "That changes the moment you start. Every question you answer and every line of code you submit teaches me what you actually know — and I'll never claim more about you than your evidence supports.",
  ],
  cta: "Let's set up together",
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
  skill_enhancement: "Going deeper in something you already use — my favorite kind of learner. I'll watch for the gaps experience papers over.",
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

/** Prettify a technology slug for copy when only the slug is at hand (hot path — no fetch). */
export function prettyTrack(slug: string): string {
  const KNOWN: Record<string, string> = {
    python: "Python", javascript: "JavaScript", dotnet: ".NET",
  }
  if (KNOWN[slug]) return KNOWN[slug]
  return slug.split("-").map((w) => w.charAt(0).toUpperCase() + w.slice(1)).join(" ")
}
