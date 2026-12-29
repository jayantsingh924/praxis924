/* Praxis924 — build journal post. Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE. */
import type { BlogPost } from "../types"

export const aiLessonGeneration: BlogPost = {
  slug: "ai-lesson-generation",
  date: "2026-07-04",
  topic: "Engineering",
  title: "How an AI lesson gets written, checked and saved",
  summary: "Four sections, a review of each one, and a process that carries on after a crash without starting again.",
  hook: "Step 7 of 9 crashed. Do you start again?",
  lucy: "focus",
  takeaway: "Break slow work into steps and save after each one. A crash should cost you one step, not the whole job.",
  slides: [
    {
      kind: "flow", title: "How one lesson is made", nodes: [
        { title: "Gather the sources", note: "the material it must be based on" },
        { title: "Write four sections", note: "one at a time" },
        { title: "Review each section", note: "improve it up to twice" },
        { title: "Add the exercises", note: "then save with its sources" },
      ],
    },
    {
      kind: "statement", label: "The problem", title: "It takes minutes, and anything can fail",
      body: "Providers hit limits. Servers restart. Losing ten finished steps because of the eleventh wastes time and money.",
    },
    {
      kind: "compare", title: "When the server restarts",
      before: { label: "A plain background job", points: ["All progress is lost", "The lesson is stuck at 'generating'"] },
      after: { label: "Saved steps", points: ["Finished steps are kept", "It continues from the next one"] },
    },
    {
      kind: "steps", title: "When an AI provider fails", steps: [
        { title: "Try the next provider", body: "They are tried in a fixed order." },
        { title: "If all are down, pause", body: "The lesson can be run again later." },
        { title: "Fill only the gaps", body: "Finished parts are not generated twice." },
      ],
    },
  ],
  caption: "Generating one lesson takes many AI calls over several minutes. If the server restarts near the end, should it all start again?\n\nOurs saves each finished step and carries on from there. If one AI provider is down, it tries the next.\n\nSave this if you are building with AI.",
  tags: ["aiengineering", "llm", "backend", "systemdesign", "python"],
  tryIt: { href: "/learn", label: "Read a lesson" },
  article: `
Asking an AI model for "a lesson about decorators" takes one request, and the result is usually average. A good lesson takes more steps, and more steps means more that can fail.

## The steps

1. **Gather sources.** If an author has attached reference material, the relevant parts are collected so the lesson is based on them.
2. **Write four sections:** the main explanation, a practical one, key principles, and a summary.
3. **Review each section.** A second pass scores the draft and points out problems. A weak section is improved, up to two times.
4. **Write the exercises** from the finished text, so the questions match what was taught.
5. **Save** everything with its sources.

After that, an author reads it before it is published.

## Surviving a crash

The whole process takes minutes. A deploy, a restart or a network problem can arrive at any point.

We use a tool called DBOS that records each finished step in our database. If the server restarts, it reads the record, skips what is done, and continues:

~~~text
sources       done
section 1     done
section 2     done
--- server restarts ---
section 3     continues here
~~~

This is called **durable execution**. DBOS keeps its records in the PostgreSQL database we already run, so it didn't add another system to look after.

## When a provider is down

AI providers have limits, and free plans reach them often. We keep a list of providers in a fixed order. If one fails, the next is tried.

If they all fail, the lesson isn't marked as broken. It waits and can be run again. **Fill gaps** then creates only the missing pieces. If nothing is missing, it makes no AI calls.

We also save replies to identical requests for an hour, so a retry doesn't pay for the same answer twice.

## Should you do this?

If your AI feature is one short request, no. A simple retry is enough. Once a job has several steps that cost money, saving each one is worth it.
`,
}
