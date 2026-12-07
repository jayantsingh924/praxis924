/*
 * Praxis924 — Lucy hosting the dashboard (Dashboard IA contract D2).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Lucy may explain, encourage, celebrate, narrate. She may NEVER choose a destination
 * or emit a navigational primary CTA. warming_up is presentation only.
 *
 * Hierarchy slot #2 (voice). Today's Journey (slot #1) owns the sole primary CTA.
 */
"use client"

import { useRouter } from "next/navigation"
import { ArrowRight } from "lucide-react"

import { useMentorPresence } from "../hooks/use-mentor-presence"
import { useAuthStore } from "@/shared/session/use-auth-store"
import { LUCY_HOST, lucyDailyGreeting } from "../lib/lucy-voice"
import { expressionFor } from "../lib/lucy-presence-map"
import { LucyExpression } from "./lucy-expression"

export function LucyHost() {
  const router = useRouter()
  const presence = useMentorPresence("dashboard")
  const user = useAuthStore((s) => s.user)

  // An ambient presence never flashes a loader (A7).
  if (!presence) return null

  const firstName = (user?.full_name || "").split(" ")[0] || undefined

  // The MENTOR STATE this surface is in — never an expression (presence map §0).
  const state = presence.warming_up
    ? "greeting"
    : presence.lead === "celebration"
      ? "milestone"
      : "daily_plan"
  const expression = expressionFor(state)

  // Optional narration line — never a CTA. Prefer continuity; else warming copy.
  const voiceLine = presence.warming_up
    ? LUCY_HOST.warmingLine
    : presence.continuity[0]?.text_seed || null

  return (
    <section className="pt-2 sm:pt-4" data-testid="lucy-host">
      <div className="flex items-start gap-4 sm:gap-6">
        <div className="min-w-0 flex-1">
          <h1 className="font-headline-lg text-xl sm:text-2xl font-bold text-on-surface motion-settle">
            {lucyDailyGreeting(new Date().getHours(), firstName)}
          </h1>

          {voiceLine && (
            <p
              className="mt-2 text-[15px] text-on-surface-variant motion-settle"
              style={{ animationDelay: "80ms" }}
            >
              {voiceLine}
            </p>
          )}

          {/* Quiet conversation entry — not a journey destination (contract D2). */}
          <button
            type="button"
            onClick={() => router.push("/chat")}
            className="mt-4 inline-flex items-center gap-1.5 text-xs font-bold text-on-surface-variant hover:text-primary transition-colors motion-settle"
            style={{ animationDelay: "160ms" }}
          >
            {LUCY_HOST.ask}
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>

        <LucyExpression expression={expression} size="lg" priority className="shrink-0 hidden sm:block motion-soft" />
        <LucyExpression expression={expression} size={104} className="shrink-0 sm:hidden motion-soft" />
      </div>
    </section>
  )
}
