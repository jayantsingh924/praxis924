// Copyright © 2026 Jayant Singh <jayantsingh924@gmail.com>. Proprietary — see LICENSE.
"use client"

import type { ReactNode } from "react"
import {
  BookOpen,
  Check,
  Code2,
  Flame,
  Lock,
  MessageSquare,
  Send,
  Sparkles,
  X,
} from "lucide-react"

/**
 * Miniature, faithful renderings of the real Praxis surfaces.
 *
 * ONE library, two consumers: the hero tour (hero-tour.tsx) plays these as scenes,
 * and the product showcase (product-showcase.tsx) puts them behind tabs. They were
 * briefly duplicated across both, which is the same drift that produced four
 * different public headers — one mock per surface, imported twice.
 *
 * ⚠️ HONESTY RULE. Every element here maps to shipped behaviour (CLAUDE.md):
 * 4-section lessons with cited sources, 10 MCQ exercises per lesson, AI-graded
 * challenges with line-level feedback, mock interviews scored /100,
 * completion/accuracy/streak progress, DMs restricted to mutual follows, and
 * per-lesson discussion threads. No aspirational screens — a mock that oversells is
 * a promise the product breaks on first login.
 *
 * All values are hardcoded and DETERMINISTIC. These render during SSR, so anything
 * derived from `Math.random()` or `Date.now()` would differ between the server HTML
 * and the client's first paint — a hydration mismatch (React #418), which is a known
 * recurring bug class in this codebase.
 */

/**
 * The label + body of a mock surface. NOT a window.
 *
 * This used to draw its own rounded, bordered, translucent box — which, sitting
 * inside the tour's glass panel, produced a box inside a box: two nested rounded
 * rectangles with two edges, competing for the same content. The panel is the
 * only container now; a mock contributes a caption, a hairline, and its content.
 */
export function Frame({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="h-full flex flex-col">
      <div className="flex items-center gap-2 pb-2 mb-3 border-b border-white/[0.06] shrink-0">
        <span className="w-1.5 h-1.5 rounded-full bg-primary/50 shrink-0" />
        <span className="text-[10px] font-['JetBrains_Mono'] text-on-surface-variant/40 truncate">{title}</span>
      </div>
      {/* min-h-0: a flex child defaults to min-height:auto and would demand its full
          content height, overflowing the fixed-height stage instead of clipping in it. */}
      <div className="flex-1 min-h-0 overflow-hidden">{children}</div>
    </div>
  )
}

const SKEL = "h-1.5 rounded-full bg-on-surface-variant/12"

/** A meter whose fill sweeps in. `bar-grow` is scaleX, so it composites. */
function Meter({ pct, tone = "primary" }: { pct: number; tone?: "primary" | "grad" }) {
  return (
    <div className="h-1.5 rounded-full bg-on-surface-variant/10 overflow-hidden">
      <div
        className={`bar-grow h-full rounded-full ${
          tone === "grad" ? "bg-gradient-to-r from-primary to-secondary" : "bg-primary/70"
        }`}
        style={{ width: `${pct}%` }}
      />
    </div>
  )
}

/* ── 1 · Onboarding ────────────────────────────────────────────────────── */

export function OnboardingMock() {
  return (
    <Frame title="onboarding · step 1 of 3">
      <div className="stagger flex flex-col gap-2 h-full">
        <p className="text-[11px] text-on-surface/85 leading-snug">What are you aiming for?</p>
        {[
          { t: "Land my first dev job", on: true },
          { t: "Clear DSA interviews", on: false },
          { t: "Go deeper on backend", on: false },
        ].map((o) => (
          <div
            key={o.t}
            className={`flex items-center gap-2 rounded-lg border px-2.5 py-2 text-[10px] ${
              o.on
                ? "border-primary/40 bg-primary/12 text-primary tab-glow"
                : "border-outline-variant/12 text-on-surface-variant/55"
            }`}
          >
            <span
              className={`w-3 h-3 rounded-full border shrink-0 flex items-center justify-center ${
                o.on ? "border-primary bg-primary/25" : "border-outline-variant/30"
              }`}
            >
              {o.on && <Check className="w-2 h-2" />}
            </span>
            {o.t}
          </div>
        ))}
        <div className="mt-auto flex items-center gap-1.5 text-[9px] text-primary/75">
          <Sparkles className="w-3 h-3 shrink-0" />
          Lucy is building your path…
        </div>
      </div>
    </Frame>
  )
}

/* ── 2 · Roadmap / journey ─────────────────────────────────────────────── */

export function RoadmapMock() {
  const steps = [
    { t: "Arrays & Hashing", state: "done" as const },
    { t: "Two Pointers", state: "done" as const },
    { t: "Big-O Notation", state: "now" as const },
    { t: "Binary Search", state: "next" as const },
    { t: "Trees", state: "next" as const },
  ]
  return (
    <Frame title="journey · your route">
      <div className="stagger flex flex-col gap-1.5 h-full">
        {steps.map((s) => (
          <div key={s.t} className="flex items-center gap-2.5">
            {/* The rail: a filled node for done, a ringed node for now. */}
            <span
              className={`w-2.5 h-2.5 rounded-full shrink-0 ${
                s.state === "done"
                  ? "bg-primary"
                  : s.state === "now"
                    ? "bg-primary ring-2 ring-primary/30"
                    : "bg-on-surface-variant/15"
              }`}
            />
            <span
              className={`text-[10px] ${
                s.state === "now"
                  ? "text-primary font-bold"
                  : s.state === "done"
                    ? "text-on-surface-variant/50 line-through decoration-on-surface-variant/20"
                    : "text-on-surface-variant/40"
              }`}
            >
              {s.t}
            </span>
            {s.state === "now" && (
              <span className="ml-auto text-[8px] font-['JetBrains_Mono'] text-primary/70 border border-primary/25 rounded-full px-1.5 py-0.5 shrink-0">
                YOU ARE HERE
              </span>
            )}
            {s.state === "next" && <Lock className="ml-auto w-2.5 h-2.5 text-on-surface-variant/20 shrink-0" />}
          </div>
        ))}
        <div className="mt-auto">
          <div className="flex justify-between text-[9px] mb-1">
            <span className="text-on-surface-variant/50">Step 3 of 12</span>
            <span className="text-primary/70 font-['JetBrains_Mono']">25%</span>
          </div>
          <Meter pct={25} tone="grad" />
        </div>
      </div>
    </Frame>
  )
}

/* ── 3 · Mentor notes ──────────────────────────────────────────────────── */

export function MentorNotesMock() {
  return (
    <Frame title="mentor notes · what Lucy tracks">
      <div className="stagger flex flex-col gap-2 h-full">
        {[
          { t: "Confuses O(n log n) with O(n²)", n: "3 times", tone: "warn" as const },
          { t: "Strong on hash-map patterns", n: "9/10", tone: "good" as const },
          { t: "Skips complexity before coding", n: "noted", tone: "warn" as const },
        ].map((r) => (
          <div
            key={r.t}
            className={`flex items-center gap-2 rounded-lg border px-2.5 py-2 ${
              r.tone === "warn"
                ? "border-secondary/20 bg-secondary/[0.07]"
                : "border-primary/20 bg-primary/[0.07]"
            }`}
          >
            <span className="text-[10px] text-on-surface-variant/80 leading-snug">{r.t}</span>
            <span
              className={`ml-auto text-[8px] font-['JetBrains_Mono'] shrink-0 ${
                r.tone === "warn" ? "text-secondary/80" : "text-primary/80"
              }`}
            >
              {r.n}
            </span>
          </div>
        ))}
        <p className="mt-auto text-[9px] text-on-surface-variant/60 leading-snug border-l-2 border-primary/40 pl-2">
          She brings these back the next time the same mistake shows up — not as a report card.
        </p>
      </div>
    </Frame>
  )
}

/* ── 4 · Lesson ────────────────────────────────────────────────────────── */

export function LessonMock() {
  return (
    <Frame title="learn / lessons / big-o-notation">
      <div className="flex gap-3 h-full">
        <div className="hidden sm:flex w-[100px] shrink-0 flex-col gap-1.5">
          {["Explanation", "In practice", "Key principles", "Summary"].map((c, i) => (
            <div
              key={c}
              className={`text-[9px] leading-tight px-2 py-1.5 rounded-md border ${
                i === 0
                  ? "border-primary/25 bg-primary/10 text-primary"
                  : "border-outline-variant/10 text-on-surface-variant/45"
              }`}
            >
              {c}
            </div>
          ))}
        </div>
        <div className="stagger flex-1 min-w-0 flex flex-col gap-2">
          <p className="text-[12px] font-bold text-on-surface">Big-O Notation</p>
          <div className={`${SKEL} shimmer w-full`} />
          <div className={`${SKEL} shimmer w-[92%]`} />
          <div className="rounded-lg border-l-2 border-primary/50 bg-primary/[0.06] px-2.5 py-2">
            <p className="text-[9px] font-['JetBrains_Mono'] text-primary/80">for i in range(n): # O(n)</p>
          </div>
          <div className={`${SKEL} shimmer w-[84%]`} />
          <span className="mt-auto inline-flex items-center gap-1.5 text-[9px] text-primary/70 font-['JetBrains_Mono']">
            <BookOpen className="w-2.5 h-2.5 shrink-0" /> Sources · 3 cited
          </span>
        </div>
      </div>
    </Frame>
  )
}

/* ── 5 · Quiz ──────────────────────────────────────────────────────────── */

export function QuizMock() {
  const options = [
    { t: "O(n)", state: "idle" as const },
    { t: "O(n log n)", state: "wrong" as const },
    { t: "O(n²)", state: "right" as const },
    { t: "O(1)", state: "idle" as const },
  ]
  return (
    <Frame title="practice · exercise 7 of 10">
      <div className="stagger flex flex-col gap-2 h-full">
        <p className="text-[11px] text-on-surface/85 leading-snug">
          A loop inside a loop, each over <span className="font-['JetBrains_Mono'] text-primary/80">n</span> items.
          What is the time complexity?
        </p>
        {options.map((o) => (
          <div
            key={o.t}
            className={`flex items-center gap-2 rounded-lg border px-2.5 py-1.5 text-[10px] ${
              o.state === "right"
                ? "border-primary/40 bg-primary/12 text-primary"
                : o.state === "wrong"
                  ? "border-red-500/30 bg-red-500/8 text-red-300/80"
                  : "border-outline-variant/12 text-on-surface-variant/55"
            }`}
          >
            {o.state === "right" && <Check className="w-3 h-3 shrink-0" />}
            {o.state === "wrong" && <X className="w-3 h-3 shrink-0" />}
            <span className="font-['JetBrains_Mono']">{o.t}</span>
          </div>
        ))}
        {/* The point: not pass/fail — why the tempting answer was tempting. */}
        <div className="mt-auto rounded-lg border-l-2 border-primary/50 bg-gradient-to-r from-primary/[0.10] to-transparent px-2.5 py-2">
          <p className="text-[9px] text-on-surface-variant/80 leading-snug">
            n log n is sorting. Here the inner loop runs n times for every outer step — so n × n.
          </p>
        </div>
      </div>
    </Frame>
  )
}

/* ── 6 · Coding practice ───────────────────────────────────────────────── */

export function CodeMock() {
  const lines = [
    { n: 1, t: "def two_sum(nums, target):", flag: false },
    { n: 2, t: "  for i in range(len(nums)):", flag: false },
    { n: 3, t: "    for j in range(len(nums)):", flag: true },
    { n: 4, t: "      if nums[i] + nums[j] == target:", flag: false },
  ]
  return (
    <Frame title="practice / challenge · AI review">
      <div className="stagger flex flex-col gap-1.5 h-full font-['JetBrains_Mono'] text-[9px] leading-relaxed">
        {lines.map((l) => (
          <div key={l.n} className={`flex gap-2 ${l.flag ? "bg-red-500/8 -mx-1 px-1 rounded" : ""}`}>
            <span className="text-on-surface-variant/25 w-3 text-right shrink-0">{l.n}</span>
            <span className={l.flag ? "text-red-300/85" : "text-on-surface-variant/70"}>{l.t}</span>
          </div>
        ))}
        <div className="mt-auto rounded-lg border border-primary/20 bg-primary/[0.07] px-2.5 py-2 font-['Geist']">
          <p className="text-[9px] text-primary/90 font-bold mb-0.5 flex items-center gap-1.5">
            <Code2 className="w-3 h-3 shrink-0" /> Line 3 — the nested scan
          </p>
          <p className="text-[9px] text-on-surface-variant/75 leading-snug">
            Correct output, quadratic cost. A single pass with a seen-map gets this to O(n).
          </p>
        </div>
      </div>
    </Frame>
  )
}

/* ── 7 · Mock interview ────────────────────────────────────────────────── */

export function InterviewMock() {
  return (
    <Frame title="mock interview · debrief">
      <div className="stagger flex flex-col gap-2 h-full">
        <div className="flex items-end gap-2">
          <span className="text-gradient font-bold text-[30px] leading-none">78</span>
          <span className="text-[10px] text-on-surface-variant/45 pb-1">/ 100</span>
        </div>
        {[
          { k: "Correctness", v: 86 },
          { k: "Complexity analysis", v: 64 },
          { k: "Communication", v: 81 },
        ].map((r) => (
          <div key={r.k} className="flex flex-col gap-1">
            <div className="flex justify-between text-[9px]">
              <span className="text-on-surface-variant/60">{r.k}</span>
              <span className="text-on-surface-variant/40 font-['JetBrains_Mono']">{r.v}</span>
            </div>
            <Meter pct={r.v} tone="grad" />
          </div>
        ))}
        <p className="mt-auto text-[9px] text-on-surface-variant/70 leading-snug border-l-2 border-secondary/40 pl-2">
          You reached the optimal solution but narrated it after coding. Say the trade-off first.
        </p>
      </div>
    </Frame>
  )
}

/* ── 8 · Progress ──────────────────────────────────────────────────────── */

export function ProgressMock() {
  return (
    <Frame title="progress">
      <div className="stagger flex flex-col gap-2.5 h-full">
        <div className="grid grid-cols-3 gap-2">
          {[
            { v: "64%", l: "complete" },
            { v: "81%", l: "accuracy" },
            { v: "12", l: "day streak" },
          ].map((s) => (
            <div
              key={s.l}
              className="rounded-lg border border-outline-variant/12 bg-surface-container-high/30 px-2 py-1.5 text-center"
            >
              <p className="text-[15px] font-bold text-primary leading-none">{s.v}</p>
              <p className="text-[8px] text-on-surface-variant/45 mt-0.5">{s.l}</p>
            </div>
          ))}
        </div>
        {/* Activity grid — the rhythm calendar, in miniature. Fill is derived from the
            index, never Math.random(): see the hydration note at the top. */}
        <div className="grid grid-cols-[repeat(14,1fr)] gap-1">
          {Array.from({ length: 42 }, (_, i) => {
            const lit = (i * 7) % 11
            return (
              <span
                key={i}
                className={`aspect-square rounded-[2px] ${
                  lit > 7 ? "bg-primary/70" : lit > 4 ? "bg-primary/35" : "bg-on-surface-variant/8"
                }`}
              />
            )
          })}
        </div>
        <div className="mt-auto flex items-center gap-1.5 text-[9px] text-secondary">
          <Flame className="w-3 h-3 shrink-0" />
          Arrays &amp; Hashing is your weakest area — 3 lessons queued.
        </div>
      </div>
    </Frame>
  )
}

/* ── 9 · Community: DM + lesson discussion ─────────────────────────────── */

export function CommunityMock() {
  return (
    <Frame title="messages · discussions">
      <div className="stagger flex flex-col gap-2 h-full">
        {[
          { m: "did you get the hash-map one?", me: false },
          { m: "yeah — one pass, store the complement", me: true },
        ].map((x) => (
          <div key={x.m} className={`flex ${x.me ? "justify-end" : "justify-start"}`}>
            <div
              className={`max-w-[85%] rounded-xl px-2.5 py-1.5 text-[10px] leading-snug ${
                x.me
                  ? "bg-primary/12 border border-primary/15 text-on-surface/85"
                  : "bg-surface-container-high/60 text-on-surface-variant/75"
              }`}
            >
              {x.m}
            </div>
          </div>
        ))}
        <div className="flex items-center gap-1.5 text-[9px] text-on-surface-variant/40 pl-1">
          <span className="w-1 h-1 rounded-full bg-primary/60 lucy-think" />
          Aarav is typing…
        </div>
        <div className="mt-auto rounded-lg border border-outline-variant/12 bg-surface-container-high/25 px-2.5 py-2">
          <p className="text-[9px] text-on-surface-variant/60 leading-snug flex items-start gap-1.5">
            <MessageSquare className="w-3 h-3 shrink-0 mt-px text-primary/70" />
            <span>
              <span className="text-primary/80">4 replies</span> under “Big-O Notation” — ask right
              where you got stuck, and reply to anyone who did.
            </span>
          </p>
        </div>
      </div>
    </Frame>
  )
}

/* ── 10 · Lucy chat ───────────────────────────────────────────────────── */

/**
 * The chat surface, static. The hero's live typed version lives in hero-tour.tsx;
 * this is the still for the showcase tab, where six panels rotate and a second
 * typing loop would compete with the one already running above it.
 */
export function ChatMock() {
  return (
    <Frame title="chat · Lucy">
      <div className="stagger flex flex-col gap-2 h-full">
        <span className="inline-flex items-center gap-1.5 self-start rounded-full border border-primary/20 bg-primary/8 px-2 py-0.5 text-[9px] text-primary/90">
          <BookOpen className="w-2.5 h-2.5 shrink-0" /> Grounded in Big-O Notation
        </span>
        <div className="flex justify-end">
          <div className="max-w-[85%] rounded-xl rounded-br-sm bg-surface-container-high/70 px-2.5 py-1.5 text-[10px] text-on-surface-variant/80">
            why is my solution O(n²)?
          </div>
        </div>
        <div className="flex justify-start">
          <div className="max-w-[88%] rounded-xl rounded-bl-sm border border-primary/15 bg-primary/10 px-2.5 py-1.5 text-[10px] text-on-surface/90 leading-snug">
            Because you scan the array again inside the loop. Tell me why a hash map fixes it before
            you write it.
          </div>
        </div>
        <span className="inline-flex items-center gap-1.5 text-[9px] text-primary/70 font-['JetBrains_Mono']">
          <BookOpen className="w-2.5 h-2.5 shrink-0" /> Big-O Notation · Key principles
        </span>
        <div className="mt-auto flex items-center gap-2">
          <div className="flex-1 rounded-full border border-outline-variant/20 bg-surface-container-low/50 px-3 py-1.5">
            <span className="text-[9px] text-on-surface-variant/35">Ask Lucy anything…</span>
          </div>
          <span className="w-6 h-6 rounded-full bg-primary/90 text-on-primary flex items-center justify-center shrink-0">
            <Send className="w-3 h-3" />
          </span>
        </div>
      </div>
    </Frame>
  )
}

/** Small shared label used by both consumers for the "ships today" reassurance. */
export const SHIPS_TODAY = "Every screen here is a surface that ships today — not a roadmap."
