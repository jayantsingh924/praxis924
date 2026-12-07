/*
 * Praxis924 — landing page FAQ copy.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Extracted from the landing component so the server page can emit FAQPage
 * JSON-LD from the same array the accordion renders. Google penalises structured
 * data that doesn't match the visible page, so these must never be two lists.
 */
import { BUILDERS } from "@/domains/marketing/lib/team"

export type Faq = { q: string; a: string }

export const FAQS: Faq[] = [
  {
    q: "How is this different from LeetCode or Neetcode?",
    a: "Those platforms are coding-challenge libraries. Praxis924 is a full learning system: structured curriculum, an AI tutor that knows your lesson content, and mock interview sessions with real scoring. The coding challenges are one part of a larger prep pipeline, not the whole product.",
  },
  {
    q: "What technologies are supported?",
    a: "Any technology an admin adds to the syllabus. Out of the box: Python, Go, System Design, and data structures. Admins can create new technology tracks in minutes — the AI handles the content.",
  },
  {
    q: "Is the AI content actually accurate?",
    a: "Lessons can be grounded in uploaded datasets via RAG (pgvector retrieval). When a data source is attached to a framework, every lesson pulls from it. Without a data source, the AI generates from its base training — same as any LLM tool. The review loop (score < 7 → auto-improve) filters out weak first drafts.",
  },
  {
    q: "Can I use this for a team or company?",
    a: "Yes. The content pool allows a company to maintain a private curriculum that any instance can import. Roadmaps can be built per role (L4, L5, L6) and shared across the team.",
  },
  {
    q: "What happens if the LLM API goes down?",
    a: "Praxis924 routes through Groq → NVIDIA → Gemini → Hugging Face in priority order. If all four are down or quota-exhausted, lesson generation fails gracefully — the lesson stays in 'pending' state and can be retried. Nothing is corrupted.",
  },
  {
    q: "Why is it free right now — will that change?",
    a: "It's free because we're early and still figuring out what's actually worth paying for. If pricing ever changes, it'll be announced clearly, not sprung on existing accounts — nobody likes a bait-and-switch.",
  },
  {
    q: "Who builds Praxis924?",
    // Names come from domains/marketing/lib/team.ts rather than being typed again here: this answer
    // is also emitted as FAQPage JSON-LD, so a stale name would ship as
    // structured data contradicting the Builders section on the same page.
    a:
      `Two people — ${BUILDERS.map((b) => b.name).join(" and ")}. There's no company behind it and ` +
      "no support department: the code, the decisions and the replies to your bug reports all come " +
      "from the two of us. That's also why the build journal reads like a log rather than a press release.",
  },
  {
    q: "How can I actually help this grow?",
    a: "Three ways, in order of impact: contribute a lesson if you know a topic well, tell a friend who's prepping for interviews, and report anything that's wrong, confusing, or missing. All three shape what we build next more than any roadmap doc would.",
  },
]
