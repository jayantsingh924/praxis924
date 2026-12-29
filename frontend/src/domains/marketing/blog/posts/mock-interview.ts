/* Praxis924 — build journal post. Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE. */
import type { BlogPost } from "../types"

export const mockInterview: BlogPost = {
  slug: "mock-interview",
  date: "2026-12-08",
  topic: "Practice",
  title: "Mock interviews that start from the job you want",
  summary: "Five questions built around your goal, saved as you go, with a score out of 100 and written feedback at the end.",
  hook: "Practise the interview before the interview.",
  lucy: "focus",
  takeaway: "If losing progress would hurt, save after every step on the server. Don't keep it only in the browser tab.",
  slides: [
    {
      kind: "statement", label: "The problem", title: "Knowing it and saying it are different skills",
      body: "Many people can write the code and still freeze when someone asks them to explain it.",
    },
    {
      kind: "flow", title: "How a session runs", nodes: [
        { title: "Praxis reads your goal", note: "and picks a skill you still need" },
        { title: "Question 1 of 5", note: "one question at a time" },
        { title: "Your answer shapes the next", note: "a follow-up, as in a real interview" },
        { title: "Score out of 100", note: "with written feedback" },
      ],
    },
    {
      kind: "steps", title: "How to get more from it", steps: [
        { title: "Answer out loud first", body: "Then type what you said. The gaps show up quickly." },
        { title: "Say why, then how", body: "Give the reason for a choice before the details." },
        { title: "Repeat it a week later", body: "Past sessions are saved, so you can compare." },
      ],
    },
  ],
  caption: "You can know a topic well and still go blank when someone says \"explain it to me\".\n\nOur mock interview asks five questions based on the role you are aiming for, follows up on your answers, and gives you a score with written feedback.\n\nSend this to someone with an interview coming up.",
  tags: ["mockinterview", "techinterview", "codinginterview", "softwareengineer", "jobsearch"],
  tryIt: { href: "/mock-interview", label: "Start a mock interview" },
  article: `
Reading about a topic and explaining it to another person are different skills. Interviews test the second one, and most of us only practise the first.

## How a session works

Start a session and Praxis looks at your active goal. It picks a skill from your plan that you still need to learn or prove, and builds the interview around it. If you have no goal, you choose a subject.

You get **five questions**, one at a time. Each new question can build on what you just said, so a vague answer tends to earn a follow-up. After the fifth you receive a score out of 100 and written feedback.

## Getting value from it

- **Answer out loud, then type.** Speaking shows you where your explanation runs out.
- **Lead with the reason.** "I'd use an index here because we filter on this column" is stronger than a definition of an index.
- **Say what you don't know.** Then say how you would find out. That is a real interview answer.
- **Return after a week.** Your sessions are saved with their questions, answers and score.

Treat the score as a guide. An AI model gives it, and it can be off by some points. The written feedback is usually the more useful part.

## What changed underneath

The first version had no memory on the server. The browser held the full conversation and sent it back with each answer. That is simple to build, but one page refresh could lose the interview, and there was no history to look back on.

A session is now a saved record. Every answer is stored before the next question appears:

~~~text
start   -> save session, question 1
answer  -> save answer, question 2
...
answer  -> save answer, score, feedback, mark complete
~~~

That gives you a history, and it lets each interview stay linked to the goal it was for.
`,
}
