/* Praxis924 — build journal post. Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE. */
import type { BlogPost } from "../types"

export const llmTracing: BlogPost = {
  slug: "llm-tracing",
  date: "2026-12-23",
  topic: "Engineering",
  title: "Seeing every AI call without storing what learners write",
  summary: "How we track the cost, speed and prompt version of each AI call while keeping learners' own words out of the logs.",
  hook: "Which AI call was slow, and what did it cost?",
  lucy: "thinking",
  takeaway: "Log the shape of private data: the model, the tokens, the timing and the length. You can debug most problems without the text itself.",
  slides: [
    {
      kind: "statement", label: "The problem", title: "One lesson takes many AI calls",
      body: "When a lesson comes out slow or weak, you need to know which call caused it. A single log line that says 'done' cannot tell you.",
    },
    {
      kind: "flow", title: "What one trace shows", nodes: [
        { title: "Generate a lesson", note: "one trace for the whole job" },
        { title: "First provider fails", note: "saved as a warning" },
        { title: "Second provider answers", note: "model, tokens and time" },
        { title: "Repeat of an old request", note: "from cache, no tokens spent" },
      ],
    },
    {
      kind: "compare", title: "What we keep",
      before: { label: "Our own lesson writing", points: ["Prompt and output are kept", "We need them to improve lessons"] },
      after: { label: "A learner's words or code", points: ["Every text is replaced", "Only its length, timing and cost remain"] },
    },
    {
      kind: "code", title: "What a learner message looks like", file: "trace.json",
      code: "{\n  \"feature\": \"lucy-chat\",\n  \"input\": \"[redacted: 84 chars]\",\n  \"tokens\": 912,\n  \"latency_ms\": 1430\n}",
      note: "Example values. The message text never leaves our system through the trace.",
    },
  ],
  caption: "If your app calls an AI model, can you say which call was slow yesterday and what it cost?\n\nWe now trace every call: the model, the tokens, the time and the prompt version. Learners' own messages are replaced with their length before anything is sent. Swipe to see how.",
  tags: ["llm", "aiengineering", "observability", "privacy", "buildinpublic"],
  article: `
Writing one lesson takes many AI calls. Each section is drafted, reviewed and sometimes improved. If the result is slow or poor, "the lesson finished" is not much help. We wanted to see each step.

## Traces, in plain words

A **trace** is the record of one job from start to finish. Inside it sits one entry for each AI call. We send ours to a tool called Langfuse, which displays them as a timeline.

Each entry records:

- which model answered
- how many tokens it used, which is what you pay for
- how long it took
- which version of the prompt was used

If the first provider fails and a second one answers, both appear. A failure that was rescued still cost time, and you want to know when it starts happening often.

When an identical request was answered recently, the reply comes from a cache. We record that separately, because no tokens were spent.

## The privacy problem

A trace normally includes the text sent to the model. That is fine for lessons we write. It is not fine for a learner's chat with Lucy or their code.

So every trace is marked as either **authoring** or **learner**. For learner traces, each piece of text is replaced before it is sent:

~~~json
{
  "feature": "lucy-chat",
  "input": "[redacted: 84 chars]",
  "tokens": 912,
  "latency_ms": 1430
}
~~~

You can still see that a long message was slow or that one feature is expensive. You cannot see what anyone wrote. A call made outside any trace is redacted too, so forgetting to label something leads to the private result.

## Tracing must never break the app

If the keys for the tracing tool are missing, every tracing call does nothing. Development works without an account.

## What it changed

The admin dashboard now shows AI cost, speed and prompt usage in one panel. We can compare two versions of a prompt using numbers from real calls.
`,
}
