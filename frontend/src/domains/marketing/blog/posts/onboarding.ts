/* Praxis924 — build journal post. Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE. */
import type { BlogPost } from "../types"

export const onboarding: BlogPost = {
  slug: "onboarding",
  date: "2026-12-23",
  topic: "Learning",
  title: "We signed up as a stranger and found 12 problems",
  summary: "A walk through our own sign-up as a brand-new learner, what broke, and how onboarding now ends in one clear first lesson.",
  hook: "We signed up for our own app. We found 12 problems.",
  lucy: "welcome",
  takeaway: "Use your product as a brand-new user, write down every dead end, then turn that walk into a script you can rerun.",
  slides: [
    {
      kind: "statement", label: "The test", title: "New email. Real job description. No shortcuts.",
      body: "We pasted a job description with 13 requirements. Praxis matched none of them to a lesson.",
    },
    {
      kind: "compare", title: "The same job description",
      before: { label: "Before", points: ["0 of 13 requirements matched", "Pages disagreed about what to do first", "Verification links needed you to be signed in"] },
      after: { label: "After", points: ["13 of 13 requirements matched", "One first step on every page", "Links work signed out"] },
    },
    {
      kind: "steps", title: "What we changed", steps: [
        { title: "Save every answer as it is given", body: "Leave halfway and you return to the first unfinished step." },
        { title: "Make Done safe to press twice", body: "Two quick taps still create one goal." },
        { title: "Offer only tracks that are ready", body: "A track needs at least 5 published lessons to appear." },
      ],
    },
    {
      kind: "statement", label: "The result", title: "0.2 seconds to finish with a technology goal",
      body: "Saving your profile no longer waits for an AI call. A pasted job description still takes about 6 to 9 seconds.",
    },
  ],
  caption: "We created a fresh account on our own app and wrote down everything that went wrong. There were 12 problems. The worst one: we pasted a job description with 13 requirements and matched none of them.\n\nSwipe to see what we fixed. When did you last sign up for your own product?",
  tags: ["buildinpublic", "onboarding", "productdesign", "webdevelopment", "learntocode"],
  tryIt: { href: "/register", label: "Create an account" },
  article: `
Teams rarely see their own sign-up flow. We already have accounts, we know which button to press, and our data is already there. So in December we made a new account, pasted a real job description, and tried to start learning.

We wrote down 12 problems.

## What went wrong

The biggest one was quiet. The job description had 13 requirements, and Praxis matched **none** of them to a skill it teaches. Nothing crashed. The learner simply got a plan that had little to do with the job.

Other problems were easier to see:

- The dashboard, the goal page and the roadmap could each suggest a different first step.
- The email verification link only worked if you were already signed in, and a new user often opens it on another device.
- Pressing Done twice could create two goals.

## How we fixed the matching

We wrote down an approved list of 56 skills, including the other names people use for them. A job description might say OOP, pytest or JWT, and each of those now points to a known skill. We then tagged every published lesson in the onboarding tracks with the skills it teaches.

The same job description now matches 13 of 13. To keep it that way, our automated checks fail if a lesson has no skill tag, or if an active skill has no lesson.

## One first step

The learner's active goal now decides the next lesson, and every page asks the same place for it. If Praxis has no lessons for a goal, you see a page that says so and offers real alternatives.

## The double-tap bug

Two Done requests arrived together. Both checked for an existing goal, both found nothing, and both created one. Checking first does not help when two requests check at the same moment.

The fix is a lock held per learner until the save finishes. The second request waits, then finds the goal the first one made.

~~~sql
-- Requests for the same learner take turns; other learners are unaffected
SELECT pg_advisory_xact_lock(hashtext('goal:' || learner_id));
~~~

## Making sure it stays fixed

The walk is now a script. It signs up new learners, goes through every step, checks the result, and deletes the accounts afterwards. We can rerun the whole audit whenever onboarding changes.
`,
}
