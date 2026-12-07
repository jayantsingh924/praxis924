/*
 * Praxis924 — Sprint 1 Pass 4: polish + surface integration (not new art).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Pass 3 is LOCKED. This page adds no stances and no expressions.
 * It verifies: 400ms crossfades · same identity across Dashboard / Lesson /
 * Practice / Chat · continuous presence, not six demos.
 */
"use client"

import { useEffect, useState } from "react"
import Link from "next/link"
import { LucyExpression, type LucyExpressionName } from "@/domains/mentor/components/lucy-expression"
import { LayoutDashboard, BookOpen, Dumbbell, MessageCircle, ArrowLeft } from "lucide-react"

type Surface = "dashboard" | "lesson" | "practice" | "chat"

type Stance = {
  id: string
  label: string
  expression: LucyExpressionName
  note: string
}

const STANCES: Stance[] = [
  { id: "present", label: "Present", expression: "neutral", note: "Quiet companion" },
  { id: "observing", label: "Observing", expression: "focus", note: "Deep watch" },
  { id: "guiding", label: "Guiding", expression: "teaching", note: "Quietly available" },
  { id: "reflecting", label: "Reflecting", expression: "thinking", note: "Imperceptible" },
  { id: "encouraging", label: "Encouraging", expression: "encouraging", note: "Gentle" },
  { id: "celebrating", label: "Celebrating", expression: "success", note: "Calm pride" },
]

const SURFACES: { id: Surface; label: string; icon: typeof LayoutDashboard }[] = [
  { id: "dashboard", label: "Dashboard", icon: LayoutDashboard },
  { id: "lesson", label: "Lesson", icon: BookOpen },
  { id: "practice", label: "Practice", icon: Dumbbell },
  { id: "chat", label: "Chat", icon: MessageCircle },
]

export default function Pass4Studio() {
  const [surface, setSurface] = useState<Surface>("dashboard")
  const [stanceIdx, setStanceIdx] = useState(0)
  const [cycling, setCycling] = useState(true)

  const stance = STANCES[stanceIdx]!

  useEffect(() => {
    if (!cycling) return
    const t = window.setInterval(() => {
      setStanceIdx((i) => (i + 1) % STANCES.length)
    }, 2200)
    return () => window.clearInterval(t)
  }, [cycling])

  return (
    <main className="min-h-screen bg-[#0b100e] text-[#e1e3e0] p-6 sm:p-10 font-sans">
      <header className="max-w-6xl mx-auto mb-8 pb-6 border-b border-[#2d3a33]/60">
        <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-4">
          <div>
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-[#18221d] border border-[#3a4a40] text-xs font-mono text-[#10e0a0] mb-3">
              <span>Pass 4 — Polish + Integration</span>
              <span>•</span>
              <span className="text-[#a0b0a5]">Pass 3 locked</span>
              <span>•</span>
              <span className="text-[#a0b0a5]">400ms crossfade</span>
            </div>
            <h1 className="text-3xl font-extrabold text-white tracking-tight">
              Single question:{" "}
              <span className="text-[#10e0a0]">&ldquo;Does she feel continuous?&rdquo;</span>
            </h1>
            <p className="text-sm text-[#a0b0a5] mt-2 max-w-2xl">
              No new features. No new expressions. Watch stance changes across real product
              surfaces — abrupt cuts fail; one continuous mentor ships.
            </p>
          </div>
          <Link
            href="/studio/expressions"
            className="self-start px-4 py-2 rounded-lg bg-[#18221d] border border-[#3a4a40] text-xs font-semibold text-white hover:border-[#10e0a0] transition-colors inline-flex items-center gap-1.5"
          >
            <ArrowLeft className="w-3.5 h-3.5" /> Pass 3 (locked)
          </Link>
        </div>
      </header>

      <div className="max-w-6xl mx-auto flex flex-wrap gap-2 mb-4">
        {SURFACES.map((s) => {
          const Icon = s.icon
          return (
            <button
              key={s.id}
              type="button"
              onClick={() => setSurface(s.id)}
              className={`px-4 py-2.5 rounded-xl text-xs font-bold transition-all inline-flex items-center gap-2 ${
                surface === s.id
                  ? "bg-[#10e0a0] text-[#0b100e]"
                  : "bg-[#141f19] border border-[#2d3a33] text-[#a0b0a5] hover:text-white"
              }`}
            >
              <Icon className="w-3.5 h-3.5" />
              {s.label}
            </button>
          )
        })}
      </div>

      <div className="max-w-6xl mx-auto flex flex-wrap items-center gap-2 mb-8">
        {STANCES.map((s, i) => (
          <button
            key={s.id}
            type="button"
            onClick={() => {
              setCycling(false)
              setStanceIdx(i)
            }}
            className={`px-3 py-1.5 rounded-lg text-[11px] font-bold transition-all ${
              stanceIdx === i
                ? "bg-[#233029] text-[#10e0a0] border border-[#10e0a0]/40"
                : "bg-[#121a16] border border-[#2d3a33] text-[#a0b0a5]"
            }`}
          >
            {s.label}
          </button>
        ))}
        <button
          type="button"
          onClick={() => setCycling((v) => !v)}
          className="ml-auto px-3 py-1.5 rounded-lg text-[11px] font-semibold border border-[#3a4a40] text-[#a0b0a5] hover:text-white"
        >
          {cycling ? "Pause cycle" : "Auto-cycle stances"}
        </button>
      </div>

      <div className="max-w-6xl mx-auto">
        {surface === "dashboard" && <DashboardSurface stance={stance} />}
        {surface === "lesson" && <LessonSurface stance={stance} />}
        {surface === "practice" && <PracticeSurface stance={stance} />}
        {surface === "chat" && <ChatSurface stance={stance} />}
      </div>

      <footer className="max-w-6xl mx-auto mt-12 p-6 rounded-2xl bg-[#141f19] border border-[#2d3a33]">
        <h3 className="text-base font-bold text-white">Ship when</h3>
        <ul className="mt-2 text-xs text-[#a0b0a5] space-y-1.5 list-disc pl-4">
          <li>Stance changes crossfade — never snap</li>
          <li>Same Guardian identity on all four surfaces</li>
          <li>Right-rail / host placement never fights the work</li>
          <li>No studio/demo chrome feeling in the real app</li>
        </ul>
        <p className="mt-4 text-xs text-[#10e0a0]/90 font-mono">
          Next: open /dashboard · /learn/lessons/… · /practice/… · /chat with the live stack.
        </p>
      </footer>
    </main>
  )
}

function StanceRail({ stance, size = 160 }: { stance: Stance; size?: number }) {
  return (
    <aside className="flex flex-col items-center gap-3 shrink-0 w-[min(100%,11rem)]">
      <LucyExpression expression={stance.expression} size={size} className="shrink-0" />
      <div className="text-center">
        <p className="text-xs font-bold text-white">{stance.label}</p>
        <p className="text-[10px] text-[#a0b0a5] mt-0.5">{stance.note}</p>
      </div>
    </aside>
  )
}

function DashboardSurface({ stance }: { stance: Stance }) {
  return (
    <div className="rounded-2xl border border-[#2d3a33] bg-[#0f1714] p-6 sm:p-8">
      <p className="text-[10px] uppercase tracking-widest text-[#10e0a0]/80 font-mono mb-4">
        Surface · Dashboard (host)
      </p>
      <div className="flex items-start gap-6">
        <div className="min-w-0 flex-1">
          <h2 className="text-xl sm:text-2xl font-bold text-white">Good afternoon</h2>
          <p className="mt-2 text-sm text-[#a0b0a5]">
            Today&apos;s Journey owns the primary. Lucy narrates — she does not choose.
          </p>
          <div className="mt-6 rounded-xl border border-[#2d3a33] bg-[#121a16] p-4">
            <p className="text-[10px] uppercase tracking-wider text-[#10e0a0] font-mono">
              Today&apos;s Journey
            </p>
            <p className="mt-2 text-sm font-semibold text-white">Continue reading · Path parameters</p>
          </div>
        </div>
        <StanceRail stance={stance} size={160} />
      </div>
    </div>
  )
}

function LessonSurface({ stance }: { stance: Stance }) {
  return (
    <div className="rounded-2xl border border-[#2d3a33] bg-[#0f1714] overflow-hidden">
      <p className="px-6 pt-4 text-[10px] uppercase tracking-widest text-[#10e0a0]/80 font-mono">
        Surface · Lesson (companion · right rail)
      </p>
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-0 lg:gap-6 p-6">
        <div className="lg:col-span-9 space-y-4">
          <h2 className="text-xl font-bold text-white">Understanding lifetimes</h2>
          <p className="text-sm text-[#c0d0c5] leading-relaxed">
            Every reference in Rust has a lifetime — the scope for which that reference is
            valid. Most of the time lifetimes are implicit. The work owns the eye; Lucy stays
            available without competing.
          </p>
          <div className="h-32 rounded-xl border border-dashed border-[#2d3a33] bg-[#121a16]" />
        </div>
        <div className="lg:col-span-3 flex justify-center lg:justify-end pt-4 lg:pt-0">
          <StanceRail stance={stance} size={140} />
        </div>
      </div>
    </div>
  )
}

function PracticeSurface({ stance }: { stance: Stance }) {
  return (
    <div className="rounded-2xl border border-[#2d3a33] bg-[#0f1714] p-6">
      <p className="text-[10px] uppercase tracking-widest text-[#10e0a0]/80 font-mono mb-4">
        Surface · Practice (coach · transitions only)
      </p>
      <div className="flex flex-col sm:flex-row gap-6 items-start">
        <div className="flex-1 min-w-0 rounded-xl border border-[#2d3a33] bg-[#0b100e] p-4 font-mono text-xs text-[#c0d0c5]">
          <p className="text-[#10e0a0] mb-2">// quiz · deep focus</p>
          <p>Which of the following is true about borrowing?</p>
          <ul className="mt-3 space-y-2 text-[#a0b0a5]">
            <li>○ You can have many mutable borrows</li>
            <li>○ Mutable and immutable may mix freely</li>
            <li>○ At most one mutable borrow at a time</li>
          </ul>
        </div>
        <StanceRail stance={stance} size={120} />
      </div>
    </div>
  )
}

function ChatSurface({ stance }: { stance: Stance }) {
  return (
    <div className="rounded-2xl border border-[#2d3a33] bg-[#0f1714] p-6 max-w-xl mx-auto">
      <p className="text-[10px] uppercase tracking-widest text-[#10e0a0]/80 font-mono mb-4">
        Surface · Chat (host)
      </p>
      <div className="flex flex-col items-center text-center gap-4 py-6">
        <StanceRail stance={stance} size={180} />
        <p className="text-sm text-[#a0b0a5] max-w-sm">
          The page is her. Same Guardian — continuous presence into the conversation.
        </p>
      </div>
    </div>
  )
}
