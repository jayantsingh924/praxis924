/*
 * Praxis924 — Sprint 1 Pass 1 Studio (Static Guardian Review).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Iteration 1 Question: "Does this look like a mentor?"
 * 4 distinct visual directions for 5-second Keep/Reject evaluation.
 */
"use client"

import { useState } from "react"
import Link from "next/link"
import { LucyExpression } from "@/domains/mentor/components/lucy-expression"
import { LucyFace } from "@/domains/mentor/components/lucy-face"
import { Shield, BookOpen, HeartPulse, Check, ArrowRight } from "lucide-react"

export default function StaticGuardianStudio() {
  const [selectedVariant, setSelectedVariant] = useState<string | null>(null)

  return (
    <main className="min-h-screen bg-[#0b100e] text-[#e1e3e0] p-6 sm:p-10 font-sans">
      {/* Header */}
      <header className="max-w-6xl mx-auto mb-10 pb-6 border-b border-[#2d3a33]/60">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-[#18221d] border border-[#3a4a40] text-xs font-mono text-[#10e0a0] mb-3">
              <span>Pass 1 — Static Guardian</span>
              <span>•</span>
              <span className="text-[#a0b0a5]">Iteration 1 of 4</span>
            </div>
            <h1 className="text-3xl font-extrabold text-white tracking-tight">
              Single Question: <span className="text-[#10e0a0]">"Does this look like a mentor?"</span>
            </h1>
            <p className="text-sm text-[#a0b0a5] mt-1 max-w-2xl">
              5-Second Review Rule: Look at each mockup for 5 seconds. Decide which direction instantly conveys an authentic, calm mentor (rather than a chatbot, widget, or mascot).
            </p>
          </div>
          <Link
            href="/dashboard"
            className="self-start sm:self-center px-4 py-2 rounded-lg bg-[#18221d] border border-[#3a4a40] text-xs font-semibold text-white hover:border-[#10e0a0] transition-colors"
          >
            ← Return to Dashboard
          </Link>
        </div>
      </header>

      {/* 4 Mockups Grid */}
      <div className="max-w-6xl mx-auto grid grid-cols-1 md:grid-cols-2 gap-8">
        
        {/* Mockup A: The Grounded Academic Shelf */}
        <div
          onClick={() => setSelectedVariant("A")}
          className={`relative cursor-pointer rounded-2xl border transition-all duration-200 p-6 flex flex-col justify-between ${
            selectedVariant === "A"
              ? "border-[#10e0a0] bg-[#141f19] ring-2 ring-[#10e0a0]/40 shadow-[0_0_30px_rgba(16,224,160,0.15)]"
              : "border-[#2d3a33] bg-[#121a16] hover:border-[#3a4a40]"
          }`}
        >
          {selectedVariant === "A" && (
            <div className="absolute top-4 right-4 bg-[#10e0a0] text-[#0b100e] text-xs font-bold px-2.5 py-1 rounded-full flex items-center gap-1">
              <Check className="w-3.5 h-3.5" /> Selected
            </div>
          )}
          <div>
            <div className="text-xs font-mono text-[#a0b0a5] mb-2 uppercase tracking-wider">
              Direction A — The Academic Shelf
            </div>
            <h2 className="text-lg font-bold text-white mb-4">Grounded Pedestal Frame</h2>
            
            {/* Guardian Mockup Rendering A */}
            <div className="bg-[#0b100e] border border-[#2d3a33] rounded-xl p-5 flex items-center gap-5">
              <div className="relative shrink-0 w-28 h-36 bg-[#16221c] rounded-lg border border-[#3a4a40]/60 p-2 flex flex-col items-center justify-center">
                <LucyExpression expression="neutral" size={110} />
                <div className="absolute -bottom-2 bg-[#0b100e] border border-[#10e0a0]/40 px-2 py-0.5 rounded text-[10px] font-mono text-[#10e0a0]">
                  Lucy · Mentor
                </div>
              </div>
              <div className="space-y-2">
                <div className="flex items-center gap-2">
                  <BookOpen className="w-4 h-4 text-[#10e0a0]" />
                  <span className="text-xs font-bold text-white uppercase tracking-wider">Stance: Observational</span>
                </div>
                <p className="text-xs text-[#c0d0c5] leading-relaxed">
                  "I'm keeping pace with your progress in Rust Memory Management. Take your time on borrowing."
                </p>
                <div className="text-[10px] text-[#7a8a80] font-mono">
                  Grounding: Academic / Authority
                </div>
              </div>
            </div>
          </div>

          <div className="mt-6 pt-4 border-t border-[#2d3a33]/40 flex items-center justify-between text-xs text-[#a0b0a5]">
            <span>Feeling: Formal, structured, clear authority</span>
            <span className="font-semibold text-[#10e0a0]">Direction A</span>
          </div>
        </div>

        {/* Mockup B: The Unbounded Halo Companion */}
        <div
          onClick={() => setSelectedVariant("B")}
          className={`relative cursor-pointer rounded-2xl border transition-all duration-200 p-6 flex flex-col justify-between ${
            selectedVariant === "B"
              ? "border-[#10e0a0] bg-[#141f19] ring-2 ring-[#10e0a0]/40 shadow-[0_0_30px_rgba(16,224,160,0.15)]"
              : "border-[#2d3a33] bg-[#121a16] hover:border-[#3a4a40]"
          }`}
        >
          {selectedVariant === "B" && (
            <div className="absolute top-4 right-4 bg-[#10e0a0] text-[#0b100e] text-xs font-bold px-2.5 py-1 rounded-full flex items-center gap-1">
              <Check className="w-3.5 h-3.5" /> Selected
            </div>
          )}
          <div>
            <div className="text-xs font-mono text-[#a0b0a5] mb-2 uppercase tracking-wider">
              Direction B — Unbounded Companion
            </div>
            <h2 className="text-lg font-bold text-white mb-4">Soft Halo Organic Frame</h2>
            
            {/* Guardian Mockup Rendering B */}
            <div className="bg-[#0b100e] border border-[#2d3a33] rounded-xl p-5 flex items-center gap-5">
              <div className="relative shrink-0 w-28 h-36 flex items-center justify-center">
                <div className="absolute inset-0 bg-[#10e0a0]/10 rounded-full blur-xl" />
                <LucyExpression expression="encouraging" size={130} />
              </div>
              <div className="space-y-2">
                <div className="flex items-center gap-2">
                  <HeartPulse className="w-4 h-4 text-[#10e0a0]" />
                  <span className="text-xs font-bold text-white">Lucy · Present with you</span>
                </div>
                <p className="text-xs text-[#c0d0c5] leading-relaxed">
                  "No rush. When you're ready to unpack ownership rules, I'm right here."
                </p>
                <div className="text-[10px] text-[#7a8a80] font-mono">
                  Grounding: Organic / Warmth
                </div>
              </div>
            </div>
          </div>

          <div className="mt-6 pt-4 border-t border-[#2d3a33]/40 flex items-center justify-between text-xs text-[#a0b0a5]">
            <span>Feeling: Warm, non-intrusive companion</span>
            <span className="font-semibold text-[#10e0a0]">Direction B</span>
          </div>
        </div>

        {/* Mockup C: Integrated Workspace Rail */}
        <div
          onClick={() => setSelectedVariant("C")}
          className={`relative cursor-pointer rounded-2xl border transition-all duration-200 p-6 flex flex-col justify-between ${
            selectedVariant === "C"
              ? "border-[#10e0a0] bg-[#141f19] ring-2 ring-[#10e0a0]/40 shadow-[0_0_30px_rgba(16,224,160,0.15)]"
              : "border-[#2d3a33] bg-[#121a16] hover:border-[#3a4a40]"
          }`}
        >
          {selectedVariant === "C" && (
            <div className="absolute top-4 right-4 bg-[#10e0a0] text-[#0b100e] text-xs font-bold px-2.5 py-1 rounded-full flex items-center gap-1">
              <Check className="w-3.5 h-3.5" /> Selected
            </div>
          )}
          <div>
            <div className="text-xs font-mono text-[#a0b0a5] mb-2 uppercase tracking-wider">
              Direction C — Integrated Workspace Rail
            </div>
            <h2 className="text-lg font-bold text-white mb-4">Lesson-Anchored Header</h2>
            
            {/* Guardian Mockup Rendering C */}
            <div className="bg-[#0b100e] border border-[#2d3a33] rounded-xl p-4 space-y-3">
              <div className="flex items-center justify-between border-b border-[#2d3a33]/60 pb-3">
                <div className="flex items-center gap-3">
                  <LucyFace size="lg" />
                  <div>
                    <h3 className="text-sm font-bold text-white">Lucy</h3>
                    <p className="text-[11px] text-[#10e0a0] font-mono">Senior Learning Mentor</p>
                  </div>
                </div>
                <span className="text-[10px] bg-[#18221d] border border-[#3a4a40] text-[#a0b0a5] px-2 py-1 rounded">
                  Observation Active
                </span>
              </div>
              <p className="text-xs text-[#c0d0c5]">
                "Notice how lifetime scopes apply here. Let me know if you want a quick breakdown."
              </p>
            </div>
          </div>

          <div className="mt-6 pt-4 border-t border-[#2d3a33]/40 flex items-center justify-between text-xs text-[#a0b0a5]">
            <span>Feeling: Seamless workspace integration</span>
            <span className="font-semibold text-[#10e0a0]">Direction C</span>
          </div>
        </div>

        {/* Mockup D: Warm Slate Badge Card */}
        <div
          onClick={() => setSelectedVariant("D")}
          className={`relative cursor-pointer rounded-2xl border transition-all duration-200 p-6 flex flex-col justify-between ${
            selectedVariant === "D"
              ? "border-[#10e0a0] bg-[#141f19] ring-2 ring-[#10e0a0]/40 shadow-[0_0_30px_rgba(16,224,160,0.15)]"
              : "border-[#2d3a33] bg-[#121a16] hover:border-[#3a4a40]"
          }`}
        >
          {selectedVariant === "D" && (
            <div className="absolute top-4 right-4 bg-[#10e0a0] text-[#0b100e] text-xs font-bold px-2.5 py-1 rounded-full flex items-center gap-1">
              <Check className="w-3.5 h-3.5" /> Selected
            </div>
          )}
          <div>
            <div className="text-xs font-mono text-[#a0b0a5] mb-2 uppercase tracking-wider">
              Direction D — Warm Slate Badge
            </div>
            <h2 className="text-lg font-bold text-white mb-4">Portrait & Crest Frame</h2>
            
            {/* Guardian Mockup Rendering D */}
            <div className="bg-gradient-to-r from-[#141f19] to-[#17261f] border border-[#3a4a40] rounded-xl p-5 flex items-center gap-5">
              <div className="relative shrink-0 w-24 h-24 bg-[#0b100e] rounded-full border-2 border-[#10e0a0]/50 p-1 flex items-center justify-center overflow-hidden">
                <LucyExpression expression="teaching" size={100} />
              </div>
              <div className="space-y-2">
                <div className="flex items-center gap-2">
                  <Shield className="w-4 h-4 text-[#10e0a0]" />
                  <span className="text-xs font-bold text-white">Your Mentor · Lucy</span>
                </div>
                <p className="text-xs text-[#c0d0c5]">
                  "You're building solid intuition. Let's tackle the next concept when you feel ready."
                </p>
              </div>
            </div>
          </div>

          <div className="mt-6 pt-4 border-t border-[#2d3a33]/40 flex items-center justify-between text-xs text-[#a0b0a5]">
            <span>Feeling: Personal, dedicated mentor crest</span>
            <span className="font-semibold text-[#10e0a0]">Direction D</span>
          </div>
        </div>

      </div>

      {/* Decision Footer */}
      <footer className="max-w-6xl mx-auto mt-12 p-6 rounded-2xl bg-[#141f19] border border-[#2d3a33] flex flex-col sm:flex-row items-center justify-between gap-4">
        <div>
          <h3 className="text-base font-bold text-white">
            {selectedVariant ? `Selected Direction ${selectedVariant}` : "5-Second Evaluation Status"}
          </h3>
          <p className="text-xs text-[#a0b0a5] mt-0.5">
            {selectedVariant
              ? `Direction ${selectedVariant} locked for Pass 1. Next: Pass 2 (Presence in Live Browser).`
              : "Select the mockup that best answers: 'Does this look like a mentor?'"}
          </p>
        </div>

        {selectedVariant && (
          <button
            onClick={() => alert(`Direction ${selectedVariant} locked for Pass 1!`)}
            className="px-6 py-2.5 rounded-xl bg-[#10e0a0] text-[#0b100e] font-bold text-sm hover:bg-[#0fd094] transition-colors flex items-center gap-2"
          >
            Lock Direction {selectedVariant} <ArrowRight className="w-4 h-4" />
          </button>
        )}
      </footer>
    </main>
  )
}
