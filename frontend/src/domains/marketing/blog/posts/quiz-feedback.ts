/* Praxis924 — build journal post. Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE. */
import type { BlogPost } from "../types"

export const quizFeedback: BlogPost = {
  slug: "quiz-feedback",
  date: "2026-08-08",
  topic: "Practice",
  title: "One question at a time, and wrong answers that teach",
  summary: "We replaced a long quiz page with one question per screen, feedback beside it, and a retry while the mistake is fresh.",
  hook: "The most useful part of a quiz is the wrong answer.",
  lucy: "encouraging",
  takeaway: "Put the explanation where the mistake happened, and let people try again straight away.",
  slides: [
    {
      kind: "compare", title: "The same quiz, two layouts",
      before: { label: "Before", points: ["Every question on one long page", "Feedback pushed the page down", "Easy to scroll past a mistake"] },
      after: { label: "After", points: ["One question on the screen", "Feedback opens at the side", "Retry a wrong answer on the spot"] },
    },
    {
      kind: "steps", title: "When you get one wrong", steps: [
        { title: "Read why", body: "The explanation appears next to your answer." },
        { title: "Try it again", body: "While you still remember what you were thinking." },
        { title: "Ask Lucy", body: "She can see the question and the answer you gave." },
      ],
    },
    {
      kind: "statement", label: "Small detail", title: "We shuffle the options",
      body: "Otherwise you learn that the answer is C, and you don't learn why.",
    },
    {
      kind: "statement", label: "Come back later", title: "Your answers are still there",
      body: "Reopen a quiz and you see what you answered. If the question has changed since, you get a fresh one.",
    },
  ],
  caption: "Getting a question wrong is the moment you are most ready to learn. Most quizzes waste it with a red cross and a score.\n\nOurs shows one question at a time, explains the mistake beside your answer, and lets you retry right away.\n\nSave this if you are designing a quiz.",
  tags: ["learntocode", "uxdesign", "edtech", "studytips", "programming"],
  tryIt: { href: "/practice", label: "Practise a skill" },
  article: `
Our first quiz page was a list. Ten questions, one under another. It worked, and people scrolled straight past their mistakes.

There was a layout problem as well. Each answer opened an explanation below the question, which pushed everything else down. The button you were about to press moved as you reached for it.

## One question per screen

Now you see a single question. On a large screen the explanation opens in a space kept for it on the right, so nothing moves. On a phone it slides up from the bottom.

You press Next when you are ready. The quiz doesn't move on by itself, because reading an explanation takes a different amount of time for everyone.

## Wrong answers get the most attention

When you miss one, you can:

1. **Read the explanation** beside your answer.
2. **Try again** immediately.
3. **Ask Lucy.** She already knows the question and what you chose, so you don't have to explain it.

The retry doesn't rewrite history. Your first try is still recorded, because getting it right the first time and getting it right after reading the answer are different kinds of evidence.

## Details that are easy to miss

**Options are shuffled.** If the right answer is always third, people remember "third".

**Your earlier answers come back.** Reopen a quiz and your previous choice is shown in its original order. Shuffling it again would make a familiar question look new.

**Changed questions start clean.** If we rewrote a question after you answered it, we don't show your old choice on it. You never answered this version.

**No repeats across pages.** Lessons include short quick checks while you read. If you have already answered one there, it doesn't return in the practice set.
`,
}
