/* Praxis924 — build journal post. Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE. */
import type { BlogPost } from "../types"

export const contentGaps: BlogPost = {
  slug: "content-gaps",
  date: "2026-09-12",
  topic: "Engineering",
  title: "Learners' goals decide what we write next",
  summary: "When a goal needs a skill we don't teach, we record it. Those records become the list of lessons to write.",
  hook: "How do you decide what to build next?",
  lucy: "thinking",
  takeaway: "Count people with a need, not page views. One person refreshing ten times is still one request.",
  slides: [
    {
      kind: "statement", label: "The problem", title: "A missing lesson is invisible",
      body: "Normal analytics show what people opened. They can't show what someone needed and never found.",
    },
    {
      kind: "flow", title: "From a goal to a new lesson", nodes: [
        { title: "A goal needs a skill", note: "for example, from a job description" },
        { title: "We have no lesson for it", note: "the gap is recorded once" },
        { title: "The admin list updates", note: "sorted by how many learners need it" },
        { title: "The lesson is published", note: "their plans pick it up" },
      ],
    },
    {
      kind: "compare", title: "Counting it properly",
      before: { label: "Misleading", points: ["Every page load adds one", "Old goals count forever"] },
      after: { label: "Useful", points: ["Once per learner, goal and skill", "Only active goals count"] },
    },
  ],
  caption: "Analytics tell you what people clicked. They don't tell you what people needed and couldn't find.\n\nWhen a learner's goal needs a skill we don't teach, Praxis924 records the gap. That list tells us which lesson to write next.\n\nHow do you choose what to build?",
  tags: ["buildinpublic", "productmanagement", "startup", "edtech", "softwaredevelopment"],
  article: `
Every learning product has to choose the next lesson to write. The usual options are guessing, copying a competitor, or writing about whatever is popular.

We had a better source and weren't using it. When someone sets a goal on Praxis, we compare what the role needs with what we teach. Any skill left over is a gap that a real person has right now.

## Recording a gap

When a learner's plan is built and a needed skill has no published lesson, we save a small record: this learner, this goal, this skill.

The plan is rebuilt every time the page opens. If each rebuild added a record, one person refreshing their goal page would look like a crowd. So the record is unique:

~~~sql
UNIQUE (learner_id, goal_id, skill_id)
~~~

Open the page fifty times and it still counts once.

## Reading the list

The admin page counts how many learners need each missing skill. Only **active** goals count, and that is worked out when the page is read. If someone drops a goal, their demand disappears without a cleanup job.

There are two kinds of gap, and they need different work:

- **A known skill with no lesson.** Someone needs to write it.
- **A requirement we didn't recognise.** It may be a new skill, or another name for one we already have.

The second list is how we find missing names for skills we already teach.

## Closing the loop

An admin can start a draft lesson from the gap itself. After it is reviewed and published, the learner's plan includes it the next time it is built.

We keep the old records after a gap is filled. Months later they answer a question most teams can't: did anyone need the thing we built?
`,
}
