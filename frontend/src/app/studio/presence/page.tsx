/*
 * Praxis924 — Sprint 1 Pass 2 Studio (Presence Pass).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Locked Direction: Direction B — Unbounded Companion (Soft Halo Frame)
 * Iteration 2 Question: "Does Lucy feel calm when she is alive?"
 * Restrained micro-presence: soft blink, subtle breathing, tiny head tilt, occasional ear twitch.
 * NO waving, NO bouncing, NO attention-seeking loops.
 */
"use client"

import { useState, useEffect } from "react"
import Link from "next/link"
import { LucyExpression, LucyExpressionName } from "@/domains/mentor/components/lucy-expression"
import { HeartPulse, Check, ArrowRight, ShieldCheck, Pause, Play, Sparkles } from "lucide-react"

export default function PresenceStudio() {
  const [isPlaying, setIsPlaying] = useState(true)
  const [breatheRate, setBreatheRate] = useState<"normal" | "slow" | "ultra-calm">("ultra-calm")
  const [blinkActive, setBlinkActive] = useState(true)
  const [headShiftActive, setHeadShiftActive] = useState(true)
  const [earTwitchActive, setEarTwitchActive] = useState(true)
  const [currentExpression, setCurrentExpression] = useState<LucyExpressionName>("neutral")

  // Random ear twitch trigger (very rare: every 7–12 seconds)
  const [isEarTwitching, setIsEarTwitching] = useState(false)
  useEffect(() => {
    if (!earTwitchActive || !isPlaying) return
    const interval = setInterval(() => {
      if (Math.random() > 0.4) {
        setIsEarTwitching(true)
        setTimeout(() => setIsEarTwitching(false), 300)
      }
    }, 8000)
    return () => clearInterval(interval)
  }, [earTwitchActive, isPlaying])

  // Random soft blink trigger (every 4–6 seconds)
  const [isBlinking, setIsBlinking] = useState(false)
  useEffect(() => {
    if (!blinkActive || !isPlaying) return
    const interval = setInterval(() => {
      setIsBlinking(true)
      setTimeout(() => setIsBlinking(false), 180)
    }, 4800)
    return () => clearInterval(interval)
  }, [blinkActive, isPlaying])

  const breatheDuration =
    breatheRate === "normal" ? "3800ms" : breatheRate === "slow" ? "5200ms" : "6800ms"

  return (
    <main className="min-h-screen bg-[#0b100e] text-[#e1e3e0] p-6 sm:p-10 font-sans">
      {/* CSS Keyframes for Restrained Presence */}
      <style jsx global>{`
        @keyframes presence-breathe {
          0%, 100% { transform: translateY(0) scaleY(1); }
          50%      { transform: translateY(-1.2px) scaleY(1.012); }
        }
        @keyframes head-tilt-micro {
          0%, 100% { transform: rotate(0deg); }
          40%      { transform: rotate(0.8deg); }
          80%      { transform: rotate(-0.5deg); }
        }
        @keyframes ear-twitch-micro {
          0%   { transform: rotate(0deg); }
          30%  { transform: rotate(2.5deg) scaleX(1.02); }
          60%  { transform: rotate(-1deg); }
          100% { transform: rotate(0deg); }
        }
        .animate-presence-breathe {
          animation: presence-breathe ${breatheDuration} ease-in-out infinite;
        }
        .animate-head-micro {
          animation: head-tilt-micro 12s ease-in-out infinite;
        }
        .animate-ear-twitch {
          animation: ear-twitch-micro 280ms ease-out;
        }
      `}</style>

      {/* Header */}
      <header className="max-w-5xl mx-auto mb-10 pb-6 border-b border-[#2d3a33]/60">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-[#18221d] border border-[#3a4a40] text-xs font-mono text-[#10e0a0] mb-3">
              <span>Pass 2 — Presence</span>
              <span>•</span>
              <span className="text-[#a0b0a5]">Iteration 2 of 4</span>
              <span>•</span>
              <span className="text-[#10e0a0]">Locked Direction B (Unbounded Companion)</span>
            </div>
            <h1 className="text-3xl font-extrabold text-white tracking-tight">
              Single Question: <span className="text-[#10e0a0]">"Does she feel calm when she is alive?"</span>
            </h1>
            <p className="text-sm text-[#a0b0a5] mt-1 max-w-2xl">
              Restrained micro-presence pass: Verify that Lucy feels alive, quiet, and trustworthy—without any bouncing, waving, or attention-seeking animation.
            </p>
          </div>
          <Link
            href="/studio/guardian"
            className="self-start sm:self-center px-4 py-2 rounded-lg bg-[#18221d] border border-[#3a4a40] text-xs font-semibold text-white hover:border-[#10e0a0] transition-colors"
          >
            ← Pass 1 Studio
          </Link>
        </div>
      </header>

      {/* Main Studio Display & Controls */}
      <div className="max-w-5xl mx-auto grid grid-cols-1 md:grid-cols-12 gap-8">

        {/* Live Presence Preview Area (7 Cols) */}
        <div className="md:col-span-7 bg-[#121a16] border border-[#2d3a33] rounded-2xl p-8 flex flex-col items-center justify-center relative min-h-[420px] shadow-[0_0_40px_rgba(16,224,160,0.04)]">
          {/* Subtle Ambient Halo */}
          <div className="absolute w-72 h-72 bg-[#10e0a0]/10 rounded-full blur-3xl pointer-events-none" />

          {/* Stance Indicator Badge */}
          <div className="absolute top-4 left-4 flex items-center gap-2 bg-[#0b100e]/80 border border-[#3a4a40] px-3 py-1 rounded-full text-xs font-mono text-[#10e0a0] backdrop-blur">
            <HeartPulse className="w-3.5 h-3.5 text-[#10e0a0]" />
            <span>Presence State: {isPlaying ? "Restrained Calm" : "Static Stills"}</span>
          </div>

          {/* Expression Selector Tabs */}
          <div className="absolute top-4 right-4 flex items-center gap-1 bg-[#0b100e]/80 border border-[#3a4a40] p-1 rounded-lg text-[10px] font-mono text-[#a0b0a5]">
            {(["neutral", "listening", "encouraging"] as LucyExpressionName[]).map((exp) => (
              <button
                key={exp}
                onClick={() => setCurrentExpression(exp)}
                className={`px-2 py-0.5 rounded capitalize ${
                  currentExpression === exp ? "bg-[#10e0a0] text-[#0b100e] font-bold" : "hover:text-white"
                }`}
              >
                {exp}
              </button>
            ))}
          </div>

          {/* Lucy Character Container with Restrained Presence */}
          <div
            className={`relative z-10 select-none transition-transform ${
              isPlaying ? "animate-presence-breathe" : ""
            }`}
          >
            <div className={headShiftActive && isPlaying ? "animate-head-micro" : ""}>
              <div className={isEarTwitching ? "animate-ear-twitch" : ""}>
                {/* Visual Eye Blink Overlay Simulation */}
                <div className="relative">
                  <LucyExpression expression={currentExpression} size={240} priority />

                  {/* Soft Eye Blink Lid Overlay */}
                  {isBlinking && (
                    <div className="absolute top-[28%] left-[28%] right-[28%] h-[12%] bg-[#1a2820] rounded-full opacity-80 backdrop-blur-xs transition-opacity duration-75" />
                  )}
                </div>
              </div>
            </div>
          </div>

          {/* Learner Context Bubble */}
          <div className="mt-6 z-10 max-w-sm text-center bg-[#0b100e]/90 border border-[#2d3a33] px-5 py-3 rounded-xl shadow-lg">
            <p className="text-xs text-[#c0d0c5] leading-relaxed">
              "Take your time on borrowing rules. I'm right here whenever you want to test your understanding."
            </p>
            <span className="text-[10px] text-[#7a8a80] font-mono block mt-1.5">
              Direction B — Unbounded Companion
            </span>
          </div>
        </div>

        {/* Motion Controls & Verification Panel (5 Cols) */}
        <div className="md:col-span-5 bg-[#141f19] border border-[#2d3a33] rounded-2xl p-6 flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between pb-4 mb-4 border-b border-[#2d3a33]">
              <h2 className="text-base font-bold text-white flex items-center gap-2">
                <ShieldCheck className="w-4 h-4 text-[#10e0a0]" /> Micro-Presence Controls
              </h2>
              <button
                onClick={() => setIsPlaying((v) => !v)}
                className="px-3 py-1 rounded-lg bg-[#18221d] border border-[#3a4a40] text-xs font-mono text-white hover:border-[#10e0a0] flex items-center gap-1.5"
              >
                {isPlaying ? <Pause className="w-3.5 h-3.5" /> : <Play className="w-3.5 h-3.5" />}
                {isPlaying ? "Pause Motion" : "Play Motion"}
              </button>
            </div>

            {/* Micro Motion Toggles */}
            <div className="space-y-4 text-xs">
              
              {/* Breathing Rhythm */}
              <div>
                <label className="text-[#a0b0a5] font-mono block mb-1.5">
                  1. Breathing Cycle ({breatheDuration})
                </label>
                <div className="grid grid-cols-3 gap-2">
                  {(["normal", "slow", "ultra-calm"] as const).map((rate) => (
                    <button
                      key={rate}
                      onClick={() => setBreatheRate(rate)}
                      className={`py-1.5 px-2 rounded border font-mono text-[11px] capitalize ${
                        breatheRate === rate
                          ? "border-[#10e0a0] bg-[#10e0a0]/10 text-[#10e0a0] font-bold"
                          : "border-[#2d3a33] text-[#7a8a80] hover:text-white"
                      }`}
                    >
                      {rate}
                    </button>
                  ))}
                </div>
              </div>

              {/* Eye Blink */}
              <div className="flex items-center justify-between p-3 rounded-xl bg-[#0b100e] border border-[#2d3a33]">
                <div>
                  <span className="font-bold text-white block">2. Soft Eye Blink</span>
                  <span className="text-[10px] text-[#7a8a80]">Natural 4.8s interval</span>
                </div>
                <input
                  type="checkbox"
                  checked={blinkActive}
                  onChange={(e) => setBlinkActive(e.target.checked)}
                  className="w-4 h-4 accent-[#10e0a0]"
                />
              </div>

              {/* Head Shift */}
              <div className="flex items-center justify-between p-3 rounded-xl bg-[#0b100e] border border-[#2d3a33]">
                <div>
                  <span className="font-bold text-white block">3. Tiny Head Shift</span>
                  <span className="text-[10px] text-[#7a8a80]">Subtle ±0.8° tilt cycle</span>
                </div>
                <input
                  type="checkbox"
                  checked={headShiftActive}
                  onChange={(e) => setHeadShiftActive(e.target.checked)}
                  className="w-4 h-4 accent-[#10e0a0]"
                />
              </div>

              {/* Ear Twitch */}
              <div className="flex items-center justify-between p-3 rounded-xl bg-[#0b100e] border border-[#2d3a33]">
                <div>
                  <span className="font-bold text-white block">4. Occasional Ear Twitch</span>
                  <span className="text-[10px] text-[#7a8a80]">Rare 8s micro-reaction</span>
                </div>
                <input
                  type="checkbox"
                  checked={earTwitchActive}
                  onChange={(e) => setEarTwitchActive(e.target.checked)}
                  className="w-4 h-4 accent-[#10e0a0]"
                />
              </div>

            </div>

            {/* Prohibition Checklist */}
            <div className="mt-6 p-4 rounded-xl bg-[#0b100e] border border-red-900/30 text-[11px] text-[#a0b0a5] space-y-1">
              <span className="text-red-400 font-bold block mb-1">STRICT MOTION PROHIBITIONS:</span>
              <div className="flex items-center gap-1.5 text-red-300/80">✓ No waving arms</div>
              <div className="flex items-center gap-1.5 text-red-300/80">✓ No body bouncing or hopping</div>
              <div className="flex items-center gap-1.5 text-red-300/80">✓ No attention-seeking loops</div>
            </div>
          </div>

          <div className="mt-6 pt-4 border-t border-[#2d3a33] flex items-center justify-between">
            <span className="text-xs text-[#a0b0a5]">Pass 2 Evaluation Ready</span>
            <button
              onClick={() => alert("Pass 2 Direction B Presence locked!")}
              className="px-4 py-2 rounded-xl bg-[#10e0a0] text-[#0b100e] font-bold text-xs hover:bg-[#0fd094] transition-colors flex items-center gap-1.5"
            >
              Lock Pass 2 Presence <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>

      </div>
    </main>
  )
}
