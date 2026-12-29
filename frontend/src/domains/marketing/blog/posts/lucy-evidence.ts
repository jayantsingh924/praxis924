/* Praxis924 — build journal post. Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE. */
import type { BlogPost } from "../types"

export const lucyEvidence: BlogPost = {
  slug: "lucy-evidence",
  date: "2026-07-30",
  topic: "Lucy",
  title: "Why Lucy never guesses about you",
  summary: "Lucy's comments on your progress come from your answers and fixed rules, and each one can show what it is based on.",
  hook: "Our AI mentor isn't allowed to guess about you.",
  lucy: "teaching",
  takeaway: "Let rules decide what is true and let the assistant decide how to say it. Then every claim can be checked.",
  slides: [
    {
      kind: "statement", label: "The problem", title: "\"You're doing great at loops!\" Says who?",
      body: "A language model can praise you with no data at all. It sounds the same when it is right and when it is making it up.",
    },
    {
      kind: "flow", title: "Where Lucy's words come from", nodes: [
        { title: "You answer a question", note: "this is the evidence" },
        { title: "Rules look for a pattern", note: "missed often, fading, or solid" },
        { title: "One suggestion is chosen", note: "with the reason attached" },
        { title: "Lucy says it", note: "tap to see what it's based on" },
      ],
    },
    {
      kind: "steps", title: "How sure is she allowed to sound?", steps: [
        { title: "Fewer than 3 answers", body: "She says nothing about that skill." },
        { title: "Quiz answers only", body: "An early sign. She won't call it mastered." },
        { title: "Quizzes and working code", body: "Now she can say you know it." },
      ],
    },
    {
      kind: "statement", label: "On a quiet week", title: "She says she doesn't know yet",
      body: "An honest 'I'm still learning how you learn' is better than made-up praise.",
    },
  ],
  caption: "AI is very good at sounding sure. That is a problem when it is talking about you.\n\nIn Praxis924, fixed rules read your answers and decide what is true. Lucy only puts it into words, and you can tap to see the evidence.\n\nWould you trust an AI's opinion of your skills?",
  tags: ["aiengineering", "edtech", "responsibleai", "llm", "learntocode"],
  tryIt: { href: "/dashboard", label: "See what Lucy has noticed" },
  article: `
Ask a chatbot how your Python is going and it will answer warmly. It has no idea. It writes the kind of sentence that usually follows that question.

That is harmless in small talk. In a learning app, people plan around it.

## Who does what

We split the job:

- **Your answers** are the evidence. They are never edited.
- **Fixed rules** read the evidence and decide what is true.
- **Lucy** says it in a friendly way.

No language model takes part in the second step. The rules look for simple patterns: a skill you keep missing, one that was solid and is fading, one where your quizzes are strong but you haven't written code yet.

## Strong claims need strong evidence

Each skill has a limit on what Lucy may say about it.

| Evidence | What Lucy can say |
| --- | --- |
| Fewer than 3 answers | Nothing |
| Quiz answers only | An early sign |
| Quizzes and passing code | You know this |

Recognising the right option in a list is easier than writing the code yourself. So quiz answers alone are never called mastery, however many you get right.

How you got there matters too. If you usually need several tries, the skill doesn't count as strong yet.

## You can check

Each note has a "based on what?" behind it. Open it and you see the exact claim and how much evidence is behind it. If you think a note is wrong, dismiss it, and it stops affecting your suggestions.

## Saying less

Early versions listed every pattern found. It read like a report. One card told someone they kept slipping on a skill and were strong at the same skill.

Now Lucy picks one point and one action. If there isn't enough to go on, she says that.

## The cost bonus

Because this step doesn't call an AI model, the notes appear at once, cost nothing to show, and still work when an AI provider is down.
`,
}
