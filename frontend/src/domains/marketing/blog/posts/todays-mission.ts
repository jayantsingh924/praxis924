/* Praxis924 — build journal post. Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE. */
import type { BlogPost } from "../types"

export const todaysMission: BlogPost = {
  slug: "todays-mission",
  date: "2026-08-05",
  topic: "Learning",
  title: "Today's Mission: a short list with reasons",
  summary: "Open the app and see what to do today, why each item is there, and skip anything you like.",
  hook: "You have 30 minutes. What should you study?",
  lucy: "teaching",
  takeaway: "Every recommendation should be able to answer 'why am I seeing this?'. If it can't, don't show it.",
  slides: [
    {
      kind: "statement", label: "The problem", title: "Choosing what to study uses up the time you had",
      body: "You sit down for half an hour. Ten minutes later you are still picking a lesson.",
    },
    {
      kind: "steps", title: "What goes into a mission", steps: [
        { title: "Continue", body: "The next step in the lesson you are on." },
        { title: "Strengthen", body: "Up to 2 skills your answers say need work." },
        { title: "Review", body: "Up to 3 lessons due for a second look." },
      ],
    },
    {
      kind: "compare", title: "What it won't do",
      before: { label: "Common in apps", points: ["Guilt when you skip", "A new list on every refresh", "A tick for opening the page"] },
      after: { label: "In a mission", points: ["Skip anything, any time", "Same list all day", "Done means you did the work"] },
    },
  ],
  caption: "Deciding what to study is work too, and it comes out of your study time.\n\nToday's Mission gives you a short list sized to your week: continue, strengthen, review. Each item says why it's there, and you can skip any of them.\n\nWhat would be on your list today?",
  tags: ["learntocode", "studytips", "productivity", "developers", "programming"],
  tryIt: { href: "/journey", label: "See today's mission" },
  article: `
You have thirty minutes and good intentions. Should you continue the lesson, revise last week's topic, or work on the thing you keep getting wrong? By the time you decide, some of the thirty minutes are gone.

Today's Mission makes that decision and shows you its reasons.

## What is on the list

- **Continue.** The next step in your current lesson. It always comes first.
- **Strengthen.** Up to two skills where your recent answers show a gap.
- **Review.** Up to three lessons you finished earlier that are due for another look.

The list is sized by the weekly time you told us. If it is too long, reviews are trimmed first and your current lesson is never dropped.

You see a word such as light, normal, focused or deep. We don't print an exact number of minutes, because we can't promise one.

## Every item has a reason

An item can't be created without a reason. "You've missed this in your last few answers" is a reason. "Recommended for you" isn't.

That rule is useful for us as well. If the software can't say why something belongs on the list, it doesn't go on the list.

## You can say no

Every item can be skipped, and skipping is recorded as information, not as failure. There is no streak to lose and no sad message.

## Done means done

Opening a page doesn't tick anything off. A review is done when you review it. A skill is done for the day when you answer a question or submit code on it.

## The list holds still

The mission stays the same through the day unless you do some work. It is calculated by fixed rules, with no AI involved, so refreshing won't shuffle it. You can trust a list more when it doesn't change each time you look.
`,
}
