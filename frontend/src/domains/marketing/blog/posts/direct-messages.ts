/* Praxis924 — build journal post. Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE. */
import type { BlogPost } from "../types"

export const directMessages: BlogPost = {
  slug: "direct-messages",
  date: "2026-07-18",
  topic: "Engineering",
  title: "How our live chat works, step by step",
  summary: "Private and group messages between learners, and the four decisions that keep them reliable.",
  hook: "What happens after you press Send?",
  lucy: "curious",
  takeaway: "Save first, then notify. If the live part fails, the message is late but never lost.",
  slides: [
    {
      kind: "flow", title: "The path of one message", nodes: [
        { title: "Save it to the database", note: "now it can't be lost" },
        { title: "Announce it", note: "through Redis, to every server" },
        { title: "Find the open connection", note: "each server checks its own" },
        { title: "It appears on their screen", note: "no refresh needed" },
      ],
    },
    {
      kind: "statement", label: "Why the extra step?", title: "You and your friend may be on different servers",
      body: "Each server only knows its own connections. The announcement reaches all of them.",
    },
    {
      kind: "compare", title: "Read receipts with one value",
      before: { label: "The heavy way", points: ["A 'read' row for each message", "And for each person"] },
      after: { label: "The light way", points: ["One 'last read' time per person", "Newer messages are unread"] },
    },
    {
      kind: "statement", label: "No spam", title: "You both have to follow each other",
      body: "That is the permission. There is no inbox of requests from strangers.",
    },
  ],
  caption: "You press Send and it shows up on someone else's screen. Here is what happens in between.\n\nThe most important step is the first one: save the message before trying to deliver it. If delivery fails, it arrives late instead of never.\n\nSave this for your next system design interview.",
  tags: ["systemdesign", "websockets", "backend", "redis", "softwareengineering"],
  tryIt: { href: "/messages", label: "Open messages" },
  article: `
Chat looks simple until you ask where the message goes. This post follows one message through Praxis and explains four choices along the way.

## 1. Save first

When you press Send, the message is written to the database before anything else happens. Only then do we try to deliver it live.

If live delivery fails, the message still appears the next time the other person opens the chat. If we delivered first and the save failed, they would see a message that vanishes on refresh.

## 2. Reach the right server

Live updates use a **WebSocket**, a connection that stays open so the server can send you something without being asked.

With several copies of the server running, your connection may be on one and your friend's on another. Neither knows about the other's connections.

So the server **publishes** the message to Redis, and every server is listening. Each one checks whether it holds a connection for the recipient, and the one that does passes the message on.

~~~text
you -> server A -> database (saved)
                -> Redis -> server A: not here
                         -> server B: found, deliver
~~~

If Redis is down, sending still works. Live delivery only reaches people on the same server until it recovers.

## 3. One value for unread and read

You could store a "read" record for each message and person. In a group of ten, one message would create ten records.

We store a single **last read time** for each person in a conversation. Any newer message is unread. Move the time forward and you have marked everything as read. The same value drives the unread count and the read receipts.

## 4. Permission without an inbox of requests

Two people can start a chat only if they follow each other. Following someone back is the yes. There is no pile of requests from strangers to manage.

## What we don't store

"Typing…" and online status are sent live and never saved. If one is lost, the next one corrects it a moment later.
`,
}
