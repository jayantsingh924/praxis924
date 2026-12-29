/* Praxis924 — build journal post. Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE. */
import type { BlogPost } from "../types"

export const offlinePractice: BlogPost = {
  slug: "offline-practice",
  date: "2026-07-17",
  topic: "Practice",
  title: "Lost signal mid-quiz? Your answer is safe",
  summary: "Praxis installs like an app, and answers you submit without a connection are kept and sent later.",
  hook: "The train enters a tunnel. You press Submit.",
  lucy: "success",
  takeaway: "Decide what must survive a lost connection. Protect that one thing well before trying to make everything work offline.",
  slides: [
    {
      kind: "flow", title: "What happens to your answer", nodes: [
        { title: "You submit with no signal", note: "the request can't get out" },
        { title: "It is saved on your phone", note: "it survives closing the tab" },
        { title: "You see it is waiting", note: "no false 'saved' message" },
        { title: "Signal returns", note: "it is sent for you" },
      ],
    },
    {
      kind: "compare", title: "What we store on your device",
      before: { label: "Never", points: ["Your progress data", "Chats with Lucy", "Anything tied to one account"] },
      after: { label: "Safe to keep", points: ["App code files", "An offline page", "Your unsent answers"] },
    },
    {
      kind: "steps", title: "Install it in three taps", steps: [
        { title: "Open praxis924.com", body: "In Chrome on Android, or Safari on iPhone." },
        { title: "Open the menu", body: "On iPhone, use the Share button." },
        { title: "Add to Home Screen", body: "It opens full screen, like any app." },
      ],
    },
  ],
  caption: "You answer a question, press Submit, and the signal drops. In most web apps that answer is gone.\n\nPraxis924 keeps it on your phone and sends it when you're back online. You can also add it to your home screen like a normal app.\n\nDo you study while travelling?",
  tags: ["pwa", "webdevelopment", "learntocode", "javascript", "studyanywhere"],
  tryIt: { href: "/practice", label: "Practise now" },
  article: `
Plenty of study happens on buses and trains, where the signal comes and goes. If a submitted answer disappears once, people stop trusting the app.

## What happens now

If you answer an exercise with no connection, the answer is saved in your browser's own storage. It stays there if you close the tab. You can see how many answers are waiting to be sent.

When the connection returns, they are sent automatically. Some browsers do this in the background. Others do it the next time you open the app.

If the server receives an answer and **rejects** it, we show you the error. Saving it for later would only fail again. Waiting is for connection problems.

## Why the whole app isn't offline

It is tempting to store every page. We chose not to, for two reasons.

**Old data misleads.** A progress page from yesterday looks exactly like one from today.

**Phones are shared.** If we stored one person's lessons and chats, the next person to sign in on that phone might see them.

So the rule is strict. App code can be stored, because each version has its own file name. Personal data is always fetched fresh. If you open a page with no signal, you see a clear offline page.

## Installing it

Praxis is a **progressive web app**: a website that can be installed. You don't need an app store.

- **Android:** open the site in Chrome and choose Install, or Add to Home screen.
- **iPhone:** open it in Safari, tap Share, then Add to Home Screen.

## Updates that wait for you

When a new version is ready, you see a small message with a Refresh button. We don't reload the page ourselves, because you might be halfway through an answer.
`,
}
