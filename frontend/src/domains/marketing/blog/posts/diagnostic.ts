/* Praxis924 — build journal post. Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE. */
import type { BlogPost } from "../types"

export const diagnostic: BlogPost = {
  slug: "diagnostic",
  date: "2026-09-12",
  topic: "Learning",
  title: "Don't make people relearn what they know",
  summary: "A short check finds what you already know. It stops when there is enough evidence, and a wrong answer costs you nothing.",
  hook: "\"No data\" doesn't mean \"beginner\".",
  lucy: "curious",
  takeaway: "Treat 'we don't know' as its own state. Defaulting it to zero makes your product confidently wrong.",
  slides: [
    {
      kind: "statement", label: "The problem", title: "A new account looks just like a beginner",
      body: "Someone with five years of Python signs up. The app has no data on them, so it offers 'What is a variable?'",
    },
    {
      kind: "compare", title: "Two very different facts",
      before: { label: "Weak", points: ["You tried it several times", "The answers show a gap"] },
      after: { label: "Unknown", points: ["You haven't been asked", "So we ask, we don't assume"] },
    },
    {
      kind: "steps", title: "The rules of the check", steps: [
        { title: "Only ask about unknown skills", body: "It never tests you again on what you have already shown." },
        { title: "Stop when we know enough", body: "At most 5 questions per skill." },
        { title: "No fake progress", body: "No streaks, no XP. You were asked, you didn't study." },
      ],
    },
  ],
  caption: "Most learning apps treat a new account as a beginner. Often it is someone experienced on a new website.\n\nPraxis924 keeps \"weak\" and \"unknown\" apart. If we don't know, we ask a few questions, then skip what you already have.\n\nHow many times has an app made you start from zero?",
  tags: ["learntocode", "edtech", "productdesign", "developers", "programming"],
  tryIt: { href: "/goal", label: "See what your goal needs" },
  article: `
A developer with years of experience signs up. The app has no record of them, so every skill reads zero, so it recommends the beginner lesson. The software has mixed up *we have no evidence* with *this person can't do it*.

## Four states, one of them honest

For each skill, Praxis stores one of four states: **strong**, **developing**, **weak** or **unknown**. Unknown means we have seen too few answers to say anything.

When your goal needs an unknown skill, the plan says it needs a check. The diagnostic does that check.

## How it works

You get short questions on the skills your goal needs. They come from exercises already in the lessons, one to three per skill.

It doesn't aim for a fixed number. "Ask ten questions" is a number, not a reason to stop. The check ends for a skill when its answers settle what the plan should do. Two right answers show you know it, so its lessons come off your plan. Two wrong answers, or one "I don't know", keep them on. If you get one right and one wrong, a third question decides.

After each question you see the right answer. At the end you see every answer, and which lessons came off your plan because of it.

## Three rules we hold to

**It only covers unknown skills.** If you have already shown a skill in practice, the diagnostic won't touch it. So a bad day in a check can't erase your earlier work.

**It isn't studying.** Diagnostic answers never complete a lesson, extend a streak or earn XP. Otherwise your progress page would show work you didn't do.

**The server marks the answers.** In practice you are only testing yourself. For an assessment, the result has to be worked out where the browser can't change it.

## Leaving halfway

There is no "diagnostic session" to lose. The list of questions is worked out each time from your goal and your answers so far. Close the tab, return next week, and it continues with whatever is still unknown.

If you change your goal later, your earlier answers still count. A second goal usually starts with a shorter check than the first.
`,
}
