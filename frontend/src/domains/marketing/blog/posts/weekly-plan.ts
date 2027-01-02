/* Praxis924 — build journal post. Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE. */
import type { BlogPost } from "../types"

export const weeklyPlan: BlogPost = {
  slug: "weekly-plan",
  date: "2026-08-06",
  topic: "Learning",
  title: "A study plan that never says you're late",
  summary: "Your next seven days, worked out from how you really study. Miss a day and the plan moves with you.",
  hook: "Your study plan should never say \"overdue\".",
  lucy: "success",
  takeaway: "If a plan can be calculated from current facts, don't store it. A stored plan is wrong as soon as life happens.",
  slides: [
    {
      kind: "statement", label: "The problem", title: "Miss three days and a normal planner shows a wall of red",
      body: "The plan was made for a perfect week. You had a real one. Many people quit at that point.",
    },
    {
      kind: "compare", title: "Two kinds of plan",
      before: { label: "Fixed calendar", points: ["Dates set on day one", "A missed day becomes overdue", "Catching up means doing double"] },
      after: { label: "Praxis plan", points: ["Rebuilt every time you open it", "Past days show what you did", "It always starts from today"] },
    },
    {
      kind: "flow", title: "What goes first", nodes: [
        { title: "Reviews that are due", note: "before you forget them" },
        { title: "The lesson you are in", note: "finish what you started" },
        { title: "Its checkpoint", note: "see if it stuck" },
        { title: "The next lessons", note: "never more than 3 a day" },
      ],
    },
    {
      kind: "statement", label: "Your real pace", title: "It learns your rhythm, but not in two days",
      body: "It needs 3 active weeks and 6 finished lessons. Until then it keeps it simple: about one thing a day, reviews first.",
    },
  ],
  caption: "Most study plans are made for a perfect week. Then you miss Tuesday and everything turns red.\n\nOurs has no \"overdue\". It rebuilds the next seven days each time you open it, starting from today. Once it knows your rhythm, it follows that.\n\nShare this with someone who feels behind.",
  tags: ["studyplan", "learntocode", "productivity", "studytips", "consistency"],
  tryIt: { href: "/journey", label: "Open your journey" },
  article: `
You make a study plan on Sunday. By Thursday you have missed two days, and the planner shows a stack of overdue tasks. Now opening the app feels bad, so you stop opening it.

The plan failed there, not the person. It was fixed on Sunday, using facts that were out of date by Tuesday.

## The rule: nothing is ever late

In Praxis, the calendar works in three parts:

- **Past days** show what you did.
- **Today** shows today's work.
- **The next days** show suggestions.

A past day never holds a suggestion. Nothing was assigned to last Tuesday, so nothing about last Tuesday can be overdue. Come back after two weeks and the plan starts from today.

This isn't only gentle wording. The app doesn't have a "missed" state at all, so no page can show one by accident.

## Calculated, not stored

We don't save the plan. It is worked out each time you open the page, from what you have finished and what is due.

A saved plan needs repairs whenever something changes. If you finish five lessons on a Saturday, a saved plan is wrong. A calculated plan is already right.

## Finding your real pace

People are bad at guessing how much they will study, so Praxis looks at what you do. It uses the last 30 days and gives the most recent week more weight. One holiday shouldn't erase your pattern.

It also waits before drawing conclusions. It needs at least three active weeks and six completed lessons. Before that, it keeps things simple: about one thing a day, with due reviews first.

## What gets scheduled

The order is always the same: reviews that are due, then your current lesson, then its checkpoint, then new lessons. A day never has more than three lessons or checkpoints. Due reviews take their place first, so a day with reviews has fewer new lessons.

Every item is a real lesson or review you can open.
`,
}
