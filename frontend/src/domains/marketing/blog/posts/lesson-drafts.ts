/* Praxis924 — build journal post. Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE. */
import type { BlogPost } from "../types"

export const lessonDrafts: BlogPost = {
  slug: "lesson-drafts",
  date: "2026-08-06",
  topic: "Engineering",
  title: "AI can suggest an edit. It can't replace a published lesson.",
  summary: "Every AI rewrite of a live lesson becomes a draft beside it, and every version can be restored.",
  hook: "Never let AI overwrite your published work.",
  lucy: "focus",
  takeaway: "Give AI a place to propose changes. Keep publishing as a separate step that a person takes.",
  slides: [
    {
      kind: "statement", label: "The risk", title: "One click could replace a good lesson",
      body: "Regenerate used to write straight over the live text. If the new version was worse, the old one was gone.",
    },
    {
      kind: "flow", title: "How an AI edit works now", nodes: [
        { title: "AI writes a new version", note: "learners still see the old one" },
        { title: "It is saved as a draft", note: "one open draft per lesson" },
        { title: "Compare side by side", note: "and view it as a learner would" },
        { title: "Publish or discard", note: "a person decides" },
      ],
    },
    {
      kind: "code", title: "Save first, then change", file: "lesson_edit.py",
      code: "def restore(lesson, version):\n    # The restore can be undone too\n    snapshot(lesson, reason=\"restore\")\n    lesson.content = version.content\n    save(lesson)",
      note: "Simplified. A copy is taken before every change, including a restore.",
    },
  ],
  caption: "\"Regenerate\" is a risky button when the thing being regenerated is already live and good.\n\nIn Praxis924, AI writes a draft next to the published lesson. A person compares the two and decides. Every older version can be brought back.\n\nDoes your AI feature have an undo?",
  tags: ["aiengineering", "llm", "softwaredesign", "buildinpublic", "contentcreation"],
  article: `
Generated text varies. Run the same request twice and one result may be clearly better. That is fine while you are writing. It is a problem when the button works on a lesson that people are reading.

Our Regenerate button used to replace the lesson directly. If the new version was weaker, the good one had already gone.

## Rule one: AI writes drafts

When AI rewrites a **published** lesson, the result is saved as a draft beside it. Learners keep reading the current version. The author sees both and chooses.

A lesson that has never been published has no readers, so there the text is written straight in. A draft of a draft would only add a step.

There is one open draft per lesson. If you generate again, the new draft replaces the last one. Two competing drafts would leave the author to merge them.

## Rule two: copy before every change

Before anything changes a lesson, we save a copy of it as it is. That covers AI rewrites, manual edits and imported content.

Restoring an old version counts as a change too, so it also saves a copy first:

~~~python
def restore(lesson, version):
    # The restore can be undone too
    snapshot(lesson, reason="restore")
    lesson.content = version.content
    save(lesson)
~~~

That line is easy to leave out. Without it, restoring the wrong version is the one mistake you can't undo.

## Seeing it as a learner

A text comparison shows which words changed. It doesn't show whether the lesson reads well. So authors can open a draft in **View as Learner**, which shows it in the real lesson page.

## Where this applies

Any feature where AI edits something people rely on has this problem: emails, product pages, documents, code. Let AI propose, let a person publish, and keep the copy.
`,
}
