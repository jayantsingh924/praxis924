/* Praxis924 — build journal post. Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE. */
import type { BlogPost } from "../types"

export const oneNextStep: BlogPost = {
  slug: "one-next-step",
  date: "2026-08-02",
  topic: "Engineering",
  title: "Six screens, six different answers to \"what next?\"",
  summary: "Our screens disagreed about the learner's next step. We replaced six decisions with one small function.",
  hook: "Six screens. Six different answers.",
  lucy: "curious",
  takeaway: "When two screens disagree, don't fix the screens. Find the decision they both make and make it once.",
  slides: [
    {
      kind: "statement", label: "The bug", title: "You finished reading. The dashboard said 'Continue reading'.",
      body: "The lesson page knew you were done. The dashboard only knew which lesson you were in.",
    },
    {
      kind: "compare", title: "The real cause",
      before: { label: "Before", points: ["Each screen worked it out alone", "Each knew part of the story", "A fix in one place missed the rest"] },
      after: { label: "After", points: ["One function decides", "Screens only display the answer", "The old logic is deleted"] },
    },
    {
      kind: "code", title: "Same input, same answer", file: "next_step.py",
      code: "def next_step(lesson, reviews_due):\n    if not lesson.read:\n        return \"finish_reading\"\n    if not lesson.quiz_done:\n        return \"take_quiz\"\n    if reviews_due:\n        return \"review\"\n    return \"next_lesson\"",
      note: "Simplified. No database and no clock inside, so it is easy to test.",
    },
    {
      kind: "statement", label: "What fooled us", title: "20 tests passed and the feature was broken",
      body: "The tests used data we had made up in the wrong shape. The first run in a real browser found it.",
    },
  ],
  caption: "Our dashboard told people to continue reading a lesson they had already finished. The dashboard wasn't really the problem. Six screens were each deciding \"what's next\" on their own.\n\nWe moved that decision into one function and deleted the other five.\n\nHave you had this bug? Tell us where.",
  tags: ["softwareengineering", "cleancode", "webdevelopment", "programming", "buildinpublic"],
  article: `
A learner finished reading a lesson. They went back to the dashboard, and it said **Continue reading**.

We could have fixed the dashboard. Then we looked at the other screens and found six places that each worked out what the learner should do next. They didn't agree.

## Why it happened

Two parts of the backend each knew half of the answer. One knew **which lesson** you were in. The other knew **how far** you had got inside it: read, quiz taken, practised.

Nothing joined them. So each screen joined them in its own way, using whatever it had. The dashboard only knew the lesson, and "continue" was the most precise word available to it.

## The fix

One function now takes both facts and returns one step:

~~~python
def next_step(lesson, reviews_due):
    if not lesson.read:
        return "finish_reading"
    if not lesson.quiz_done:
        return "take_quiz"
    if reviews_due:
        return "review"
    return "next_lesson"
~~~

The real one has more cases, but the shape is the same. It doesn't read the database and it doesn't check the time. Everything it needs is passed in, so the same inputs always give the same step.

Screens don't decide any more. They show the step they are given.

## Delete the old way

We removed the old logic from every screen in the same piece of work. Keeping it as a fallback is tempting. But a fallback starts running the first time the new path is slow, and then two answers exist again and nobody notices.

## The tests that lied

We had 20 passing tests, and the feature did nothing. The function expected the lesson ID in one place, and the real data kept it somewhere else.

The tests passed because we had written their data by hand, using the same wrong guess. Code and tests agreed with each other and both were wrong. The first run in a real browser showed it.

Since then, at least one check has to use data from the real source.
`,
}
