/* Praxis924 — build journal post. Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE. */
import type { BlogPost } from "../types"

export const mockInterview: BlogPost = {
  slug: "mock-interview",
  date: "2026-12-08",
  topic: "Practice",
  title: "Mock interviews about what you have actually studied",
  summary: "Quick questions, fill in the blanks, answers in your own words, then code. Built from the lessons you finished, with a score out of 100.",
  hook: "Practise the interview before the interview.",
  lucy: "focus",
  takeaway: "Start with something people can answer in one tap. A blank text box is a hard first question.",
  slides: [
    {
      kind: "statement", label: "The problem", title: "Knowing it and saying it are different skills",
      body: "Many people can write the code and still freeze when someone asks them to explain it.",
    },
    {
      kind: "flow", title: "How an interview runs", nodes: [
        { title: "Quick questions", note: "yes or no, then multiple choice" },
        { title: "Fill in the blank", note: "one missing term at a time" },
        { title: "Explain it", note: "with a follow-up if you were half right" },
        { title: "Write the code", note: "then see your score out of 100" },
      ],
    },
    {
      kind: "steps", title: "How to get more from it", steps: [
        { title: "Answer out loud first", body: "Then type what you said. The gaps show up quickly." },
        { title: "Skip honestly", body: "A guess hides the lesson you should reread." },
        { title: "Reread, then repeat", body: "The result lists the lessons to go back to." },
      ],
    },
  ],
  caption: "You can know a topic well and still go blank when someone says \"explain it to me\".\n\nOur mock interview only asks about lessons you have finished. It starts with quick questions, moves on to explaining and coding, and ends with a score and the lessons to revise.\n\nSend this to someone with an interview coming up.",
  tags: ["mockinterview", "techinterview", "codinginterview", "softwareengineer", "jobsearch"],
  tryIt: { href: "/mock-interview", label: "Start a mock interview" },
  article: `
Reading about a topic and explaining it to another person are different skills. Interviews test the second one, and most of us only practise the first.

## How an interview works

Pick a technology, or one learning path inside it. Every question comes from lessons **you have finished**. If you have not finished any, there is no interview yet, and the page says so.

It gets harder as it goes, like a first technical round:

1. **Quick questions.** Two yes or no, then three multiple choice.
2. **Fill in the blank.** Two missing terms.
3. **Explain.** Two answers in your own words. If you were half right, you get one follow-up.
4. **Coding.** One small task. Python code can be run before you send it.

You see no marks while it runs. At the end you get a score out of 100, a score for each round, the lessons to revise, and the right answer to every question.

## Getting value from it

- **Answer out loud, then type.** Speaking shows you where your explanation runs out.
- **Lead with the reason.** "I'd use an index here because we filter on this column" is stronger than a definition of an index.
- **Skip what you don't know.** The result then points you to the right lesson.
- **Return after a week.** Past results are saved, and new interviews avoid questions you have already had.

Treat the score as a guide. AI marks the explanations and the code, and it can be a little off.

## What changed underneath

The first version asked five open questions about your goal. Two things were wrong with it. A blank text box is a hard way to start, so people left at question one. And it asked about topics they had never studied.

Now the yes or no and multiple choice questions come from the quizzes in the lessons, so their answers are already checked. AI writes only the questions that need writing, and the app throws away any that the lesson does not support:

~~~text
finished lessons -> quiz questions        -> marked by comparison
                 -> AI-written questions  -> checked against the lesson
~~~
`,
}
