/* Praxis924 — build journal post. Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE. */
import type { BlogPost } from "../types"

export const goalToRoadmap: BlogPost = {
  slug: "goal-to-roadmap",
  date: "2026-12-08",
  topic: "Learning",
  title: "Paste a job description, get a learning plan",
  summary: "Praxis reads the role you want, compares it with what you have shown you can do, and orders the lessons in between.",
  hook: "Paste a job description. Get a learning plan.",
  lucy: "teaching",
  takeaway: "Let AI read messy text. Let ordinary code make the decision, so the same input gives the same plan and you can explain it.",
  slides: [
    {
      kind: "statement", label: "The problem", title: "A job post tells you what they want. It never says where to start.",
      body: "Ten requirements in no useful order, and you may already know half of them.",
    },
    {
      kind: "flow", title: "From job post to plan", nodes: [
        { title: "Read the job description", note: "find the requirements" },
        { title: "Match them to known skills", note: "you review what was found" },
        { title: "Compare with your evidence", note: "what you have already shown" },
        { title: "Put the gaps in order", note: "basics before what needs them" },
      ],
    },
    {
      kind: "steps", title: "Every skill gets an honest label", steps: [
        { title: "To learn", body: "You have a gap here, and there is a lesson for it." },
        { title: "Not checked yet", body: "We have no evidence yet, so a few questions come first." },
        { title: "Not on Praxis yet", body: "The role needs it and we don't teach it. We say so." },
      ],
    },
    {
      kind: "statement", label: "Why it matters", title: "You approve the list first",
      body: "Praxis shows the requirements it found before saving anything. Close the page and no goal is created.",
    },
  ],
  caption: "Job posts list what a company wants. They don't tell you what to learn first.\n\nPaste one into Praxis924 and you get an ordered plan based on what you already know. If we don't teach something the role needs, the plan says that too.\n\nSave this for your next job search.",
  tags: ["jobsearch", "learntocode", "softwareengineer", "careergrowth", "developers"],
  tryIt: { href: "/goal", label: "Set your goal" },
  article: `
A job description is a list of wants. It doesn't tell you which one to learn first, or which ones you already have. That is the gap this feature fills.

## How to use it

1. Open the **Goal** page and paste the job description.
2. Check the requirements Praxis found. Nothing is saved at this point.
3. Confirm, and you get an ordered plan with one next step at the top.

You can also start from a technology if you don't have a specific role in mind.

## What happens behind the page

**Reading.** Job posts are written by people, so the same skill has many names. "Token-based auth" and "JWT" may mean one thing. Each requirement is matched against a list of skills Praxis knows.

**Comparing.** Praxis checks each skill against your answers and code so far. If you have never answered anything on a skill, it is marked **Not checked yet**. Having no evidence is different from being weak, and mixing the two would send you back to lessons you don't need.

**Ordering.** Skills depend on each other. Functions come before decorators. The plan follows those links, so you don't open a lesson that assumes something you haven't seen.

## Why AI doesn't choose the plan

AI is good at reading messy text. It is a poor judge of your plan, because it can give a different answer each time and can't show its reasons.

The path is chosen by ordinary code that looks at skills, evidence, published lessons and the order between them. The same inputs always give the same plan. When you ask why a lesson is there, a real answer exists.

## When we don't teach something

Some roles need skills we have no lessons for. Those appear in their own section, **not on Praxis yet**. We also count them, because they tell us what to build next. That is covered in [Learners' goals decide what we write next](/blog/content-gaps).
`,
}
