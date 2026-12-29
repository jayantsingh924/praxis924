/* Praxis924 — build journal post. Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE. */
import type { BlogPost } from "../types"

export const hinglishLessons: BlogPost = {
  slug: "hinglish-lessons",
  date: "2026-09-12",
  topic: "Learning",
  title: "Lessons in Hinglish, the way developers talk",
  summary: "Why we chose Hinglish over formal Hindi, and how a translated lesson stays correct when the original changes.",
  hook: "Coding in Hinglish. Kyunki hum aise hi baat karte hain.",
  lucy: "encouraging",
  takeaway: "Grade by an ID or a position, never by the text on screen. Then you can translate anything without breaking the answers.",
  slides: [
    {
      kind: "statement", label: "The idea", title: "Nobody says 'function' in formal Hindi",
      body: "Indian developers explain ideas in Hindi and keep the technical words in English. Our lessons do the same.",
    },
    {
      kind: "compare", title: "What changes, what stays",
      before: { label: "Stays in English", points: ["Buttons such as Submit and Next", "Code", "Technical terms"] },
      after: { label: "In Hinglish", points: ["Explanations", "Questions and options", "Lesson summaries"] },
    },
    {
      kind: "flow", title: "How a translation goes live", nodes: [
        { title: "AI writes a draft", note: "never shown to learners" },
        { title: "A person reviews and edits it", note: "line by line" },
        { title: "Version check", note: "is the English lesson still the same?" },
        { title: "Publish", note: "until then you see English" },
      ],
    },
    {
      kind: "statement", label: "The bug to avoid", title: "Translate the option and the right answer becomes wrong",
      body: "If you compare text, a translated option no longer equals the stored answer. We compare the option's position instead.",
    },
  ],
  caption: "Hum sab 'function call karo' bolte hain, koi formal Hindi nahi bolta. Toh lessons bhi waise hi hone chahiye.\n\nPraxis924 lessons can now be read in Hinglish: explanations the way you'd hear them from a friend, with code and technical words in English. A person reviews each translation before it goes live.\n\nTag a friend who learns better this way.",
  tags: ["hinglish", "codinginhindi", "learntocode", "indiandevelopers", "programming"],
  tryIt: { href: "/learn", label: "Browse lessons" },
  article: `
Listen to two Indian developers discuss a bug. The sentences are Hindi and the nouns are English: *"Yeh function None return kar raha hai."* No one translates "function".

So when we added a second lesson language, we chose Hinglish. Explanations read the way a friend would explain them. Code and technical terms stay in English, because those are the words you will meet in documentation, in errors and at work.

Buttons stay in English too. Submit is Submit in both versions, so changing the language doesn't mean learning the app again.

## Turning it on

Choose your language during onboarding, or switch later. If a lesson hasn't been translated yet, you see the English version.

## How we keep translations correct

AI writes the first draft. It is saved as a draft and learners can't see it. A person reads and edits it, then publishes it.

There is one more check. Lessons change over time, and a translation of last month's lesson can teach something we have since corrected. Each translation remembers which version of the English lesson it came from. If the English has moved on, publishing is blocked until the translation is redone.

## The answer problem

Suppose a quiz stores its correct answer as text:

~~~text
options: ["A list", "A tuple"]
answer:  "A tuple"
~~~

Translate the options and the learner's choice no longer matches the stored answer. A correct reply is marked wrong.

We never translate the stored answer. The app works out the **position** of the correct option from the English original and compares positions. The learner can read any language and the grading stays identical.

This also means your progress is shared. Answer in Hinglish today and English tomorrow, and it counts towards the same skill.
`,
}
