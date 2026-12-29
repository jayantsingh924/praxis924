/* Praxis924 — build journal post. Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE. */
import type { BlogPost } from "../types"

export const codingChallenges: BlogPost = {
  slug: "coding-challenges",
  date: "2026-07-28",
  topic: "Practice",
  title: "Coding challenges, picked by skill",
  summary: "Choose a skill, write real code, run it, and get written feedback. A pass counts as proof that you can do it.",
  hook: "You can pass the quiz. Can you write the code?",
  lucy: "focus",
  takeaway: "Recognising an answer and producing one are different skills. Measure the one you care about.",
  slides: [
    {
      kind: "statement", label: "The gap", title: "Picking the right option isn't the same as writing it",
      body: "Most of us have watched a tutorial, nodded along, then stared at an empty file.",
    },
    {
      kind: "flow", title: "How a challenge works", nodes: [
        { title: "Pick a skill", note: "not a chapter number" },
        { title: "Write your code", note: "in the browser" },
        { title: "Run it", note: "real output and real errors" },
        { title: "Submit", note: "a verdict and written feedback" },
      ],
    },
    {
      kind: "compare", title: "Run and Submit are different",
      before: { label: "Run", points: ["Your code really executes", "As many times as you like", "Never counts against you"] },
      after: { label: "Submit", points: ["AI reviews your code", "You get scores and comments", "A pass counts towards the skill"] },
    },
    {
      kind: "statement", label: "If you don't pass", title: "Your skill level doesn't drop",
      body: "An AI reviewer can be wrong about a failure, so we don't hold it against you. Fix it and try again.",
    },
  ],
  caption: "There's a big step between \"I recognise this\" and \"I can write this\". Quizzes only test the first.\n\nPick a skill on Praxis924, write the code, run it, then submit it for feedback. A pass counts as proof. A miss doesn't lower your level.\n\nWhich skill would you test first?",
  tags: ["codingchallenge", "learntocode", "100daysofcode", "python", "developers"],
  tryIt: { href: "/practice", label: "Pick a skill" },
  article: `
You read the lesson. You pass the quiz. Then you open an empty file and can't start. Recognising an answer is easier than producing one, and only the second gets you through a working day.

## Start from a skill

The **Practice** page is organised by skill. You choose what you want to get better at and see the challenges for it, with unsolved ones first and easier ones before harder ones.

Each skill also says why it is being shown. It might be new to you, fading, or strong in quizzes with no code behind it yet.

## Run, then submit

**Run** executes your code in a separate sandbox and shows the real output, including real errors. Use it as much as you like.

**Submit** sends your code for review. You get a verdict, scores and written comments.

We use both because they answer different questions. Running tells you what the code does. The review tells you whether it solves the problem, and how it could be better.

## What a pass means

A passing submission counts as evidence for that skill, and it is stronger evidence than a quiz answer. In Praxis you can't reach the top level of a skill on quiz answers alone.

A failed submission **doesn't lower your level**. The reviewer is an AI model, and its passes are more reliable than its failures. Until that changes, we only count the result we trust.

## Keeping the cost down

Each problem is written by AI once, the first time anyone opens it, and then saved. Every later learner gets the saved copy. The cost depends on how many problems exist, and doesn't grow with each visit.

If the AI provider is down at that moment, we show an error you can retry. We don't save a half-made problem for everyone else to find.
`,
}
