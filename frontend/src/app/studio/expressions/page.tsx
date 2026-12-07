/*
 * Praxis924 — Sprint 1 Pass 3 Studio (Refined Expressions Pass).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Locked Direction: Direction B — Unbounded Companion (Right Rail Anchor)
 * Refined Mentor-Presence Vocabulary:
 *   - Present (Quiet companion stance)
 *   - Observing (Deep technical observation)
 *   - Guiding (Quietly available while you learn — NOT active instructing)
 *   - Reflecting (Imperceptible reflection — eyes slightly left, tiny tilt, NO cartooning)
 *   - Encouraging (Gentle reassurance)
 *   - Celebrating (Calm pride — German Shepherd dignity "I'm proud of you", NO overreaction)
 */
"use client"

import { useState } from "react"
import Link from "next/link"
import { LucyExpression, LucyExpressionName } from "@/domains/mentor/components/lucy-expression"
import { BookOpen, Code, Play, Shield, ArrowRight, CheckCircle2 } from "lucide-react"

export type MentorStanceName = "present" | "observing" | "guiding" | "reflecting" | "encouraging" | "celebrating"

interface MentorStanceInfo {
  id: MentorStanceName
  expression: LucyExpressionName
  label: string
  mentorPhilosophy: string
  visualTraits: string
}

const MENTOR_STANCES: MentorStanceInfo[] = [
  {
    id: "present",
    expression: "neutral",
    label: "Present",
    mentorPhilosophy: "Quiet companion stance during active reading.",
    visualTraits: "Soft eyes, calm posture, zero noise.",
  },
  {
    id: "observing",
    expression: "focus",
    label: "Observing",
    mentorPhilosophy: "Deep technical observation during exercise solution.",
    visualTraits: "Head slightly inclined, steady watchful gaze.",
  },
  {
    id: "guiding",
    expression: "teaching",
    label: "Guiding",
    mentorPhilosophy: "Quietly available while you learn — NOT active instructing or 'look at me'.",
    visualTraits: "Gentle posture, ears relaxed, non-intrusive mentor presence.",
  },
  {
    id: "reflecting",
    expression: "thinking",
    label: "Reflecting",
    mentorPhilosophy: "Imperceptible reflection — never cartoon thinking (no chin holding or rolling eyes).",
    visualTraits: "Eyes slightly left, tiny 0.5° head tilt, calm contemplation.",
  },
  {
    id: "encouraging",
    expression: "encouraging",
    label: "Encouraging",
    mentorPhilosophy: "Gentle reassurance when encountering a tricky concept.",
    visualTraits: "Soft expression, reassuring warmth, patient posture.",
  },
  {
    id: "celebrating",
    expression: "success",
    label: "Celebrating",
    mentorPhilosophy: "Calm pride ('I'm proud of you'). German Shepherd dignity — never cartoon party excitement.",
    visualTraits: "Tiny warm smile, tall quiet stance, zero overreaction.",
  },
]

export default function ExpressionsStudioRefined() {
  const [activeStance, setActiveStance] = useState<MentorStanceName>("guiding")

  const currentStance = MENTOR_STANCES.find((s) => s.id === activeStance)!

  return (
    <main className="min-h-screen bg-[#0b100e] text-[#e1e3e0] p-6 sm:p-10 font-sans">
      {/* Header */}
      <header className="max-w-6xl mx-auto mb-8 pb-6 border-b border-[#2d3a33]/60">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-[#18221d] border border-[#3a4a40] text-xs font-mono text-[#10e0a0] mb-3">
              <span>Pass 3 — Refined Expressions</span>
              <span>•</span>
              <span className="text-[#a0b0a5]">Mentor-Presence Vocabulary</span>
              <span>•</span>
              <span className="text-[#10e0a0]">Right-Rail Anchor</span>
            </div>
            <h1 className="text-3xl font-extrabold text-white tracking-tight">
              Single Question: <span className="text-[#10e0a0]">"Does she compete with the lesson?"</span>
            </h1>
            <p className="text-sm text-[#a0b0a5] mt-1 max-w-2xl">
              Mentor Presence Principles: Facial language & posture replace cartoon animations. Teaching is "quietly available", Thinking is "imperceptible reflection", Success is "calm pride".
            </p>
          </div>
          <Link
            href="/studio/presence"
            className="self-start sm:self-center px-4 py-2 rounded-lg bg-[#18221d] border border-[#3a4a40] text-xs font-semibold text-white hover:border-[#10e0a0] transition-colors"
          >
            ← Pass 2 Studio
          </Link>
        </div>
      </header>

      {/* Mentor Stance Selector Tabs (Renamed Vocabulary) */}
      <div className="max-w-6xl mx-auto mb-8 flex flex-wrap gap-2.5">
        {MENTOR_STANCES.map((stance) => (
          <button
            key={stance.id}
            onClick={() => setActiveStance(stance.id)}
            className={`px-4 py-2.5 rounded-xl text-xs font-bold transition-all flex items-center gap-2 ${
              activeStance === stance.id
                ? "bg-[#10e0a0] text-[#0b100e] shadow-[0_0_20px_rgba(16,224,160,0.25)]"
                : "bg-[#141f19] border border-[#2d3a33] text-[#a0b0a5] hover:text-white hover:border-[#3a4a40]"
            }`}
          >
            <span>{stance.label}</span>
          </button>
        ))}
      </div>

      {/* Simulated Lesson Workspace (Right Rail Placement) */}
      <div className="max-w-6xl mx-auto grid grid-cols-1 lg:grid-cols-12 gap-8">
        
        {/* Main Workspace: Lesson Reading & Code Editor (8 Cols) */}
        <div className="lg:col-span-8 space-y-6">
          
          {/* Lesson Title */}
          <div className="bg-[#121a16] border border-[#2d3a33] rounded-2xl p-6">
            <div className="flex items-center gap-2 text-xs text-[#10e0a0] font-mono mb-2 uppercase tracking-wider">
              <BookOpen className="w-3.5 h-3.5" /> Rust Memory Management • Lesson 4
            </div>
            <h2 className="text-2xl font-bold text-white tracking-tight mb-3">
              Understanding Lifetimes and Borrowing
            </h2>
            <p className="text-sm text-[#c0d0c5] leading-relaxed">
              Every reference in Rust has a <i>lifetime</i>, which is the scope for which that reference is valid. Most of the time, lifetimes are implicit and inferred, just like most of the time types are inferred.
            </p>
          </div>

          {/* Code Workspace */}
          <div className="bg-[#0f1714] border border-[#2d3a33] rounded-2xl overflow-hidden shadow-lg">
            <div className="bg-[#18221d] px-4 py-3 border-b border-[#2d3a33] flex items-center justify-between">
              <div className="flex items-center gap-2 text-xs font-mono text-[#a0b0a5]">
                <Code className="w-4 h-4 text-[#10e0a0]" /> src/main.rs
              </div>
              <button className="px-3 py-1 rounded bg-[#10e0a0] text-[#0b100e] text-xs font-bold flex items-center gap-1.5 hover:bg-[#0fd094] transition-colors">
                <Play className="w-3 h-3 fill-current" /> Run Code
              </button>
            </div>
            <pre className="p-5 text-xs font-mono text-[#e1e3e0] overflow-x-auto leading-relaxed">
              <code>{`fn longest<'a>(x: &'a str, y: &'a str) -> &'a str {
    if x.len() > y.len() {
        x
    } else {
        y
    }
}

fn main() {
    let string1 = String::from("long string is long");
    let result;
    {
        let string2 = String::from("xyz");
        result = longest(string1.as_str(), string2.as_str());
    }
    println!("The longest string is {}", result);
}`}</code>
            </pre>
          </div>

          {/* Checkpoint Question */}
          <div className="bg-[#141f19] border border-[#2d3a33] rounded-2xl p-6 space-y-4">
            <h3 className="text-sm font-bold text-[#10e0a0] uppercase tracking-wider">
              Checkpoint Question
            </h3>
            <p className="text-sm text-[#c0d0c5]">
              Why does the Rust compiler reject the code inside <code>main()</code> above?
            </p>
            <div className="space-y-2">
              <div className="p-3.5 rounded-xl border border-[#2d3a33] bg-[#0b100e] text-xs text-[#c0d0c5] hover:border-[#10e0a0] transition-colors cursor-pointer flex items-center justify-between">
                <span>A) <code>string2</code> does not live long enough to satisfy reference lifetime <code>&'a str</code>.</span>
                <span className="w-4 h-4 rounded-full border border-[#3a4a40]" />
              </div>
            </div>
          </div>

        </div>

        {/* Right Rail: Permanent Home for Unbounded Lucy Mentor (4 Cols) */}
        <div className="lg:col-span-4 space-y-6">
          
          <div className="sticky top-8 bg-[#121a16] border border-[#2d3a33] rounded-2xl p-6 space-y-5">
            <div className="flex items-center justify-between border-b border-[#2d3a33] pb-4">
              <div className="flex items-center gap-2">
                <Shield className="w-4 h-4 text-[#10e0a0]" />
                <span className="text-xs font-bold text-white uppercase tracking-wider">Right-Rail Anchor</span>
              </div>
              <span className="text-[10px] font-mono bg-[#10e0a0]/10 text-[#10e0a0] px-2.5 py-0.5 rounded-full font-bold">
                Stance: {currentStance.label}
              </span>
            </div>

            {/* Unbounded Lucy Figure with Soft Atmosphere */}
            <div className="flex flex-col items-center justify-center py-2 relative min-h-[200px]">
              <div className="absolute w-44 h-44 bg-[#10e0a0]/10 rounded-full blur-3xl pointer-events-none" />
              <LucyExpression expression={currentStance.expression} size={180} className="relative z-10" />
            </div>

            {/* Mentor Stance Philosophy Breakdown */}
            <div className="bg-[#0b100e] border border-[#2d3a33] rounded-xl p-4 space-y-2 text-xs">
              <div className="flex items-center justify-between">
                <span className="font-bold text-white text-sm">{currentStance.label} Stance</span>
                <span className="text-[10px] font-mono text-[#a0b0a5]">Refined Mentor Presence</span>
              </div>
              <p className="text-[#c0d0c5] leading-relaxed">
                {currentStance.mentorPhilosophy}
              </p>
              <div className="pt-2 border-t border-[#2d3a33]/60 text-[11px] text-[#10e0a0] font-mono">
                Visual Cues: {currentStance.visualTraits}
              </div>
            </div>

            {/* Premium Mentor Checklist */}
            <div className="pt-2 text-[11px] text-[#a0b0a5] space-y-1">
              <div className="flex items-center gap-1.5 text-emerald-400">
                <CheckCircle2 className="w-3.5 h-3.5 shrink-0" /> Right rail placement locked
              </div>
              <div className="flex items-center gap-1.5 text-emerald-400">
                <CheckCircle2 className="w-3.5 h-3.5 shrink-0" /> Facial language over cartoon animation
              </div>
              <div className="flex items-center gap-1.5 text-emerald-400">
                <CheckCircle2 className="w-3.5 h-3.5 shrink-0" /> Zero overreaction / German Shepherd dignity
              </div>
            </div>

          </div>

        </div>

      </div>

      {/* Pass 3 LOCKED — continue in Pass 4 */}
      <footer className="max-w-6xl mx-auto mt-12 p-6 rounded-2xl bg-[#141f19] border border-[#2d3a33] flex flex-col sm:flex-row items-center justify-between gap-4">
        <div>
          <h3 className="text-base font-bold text-white">Pass 3 — Locked ✅</h3>
          <p className="text-xs text-[#a0b0a5] mt-0.5">
            Mentor stances frozen. Pass 4 is polish only: crossfades + real surfaces.
          </p>
        </div>

        <Link
          href="/studio/pass4"
          className="px-6 py-2.5 rounded-xl bg-[#10e0a0] text-[#0b100e] font-bold text-sm hover:bg-[#0fd094] transition-colors flex items-center gap-2"
        >
          Open Pass 4 <ArrowRight className="w-4 h-4" />
        </Link>
      </footer>
    </main>
  )
}
