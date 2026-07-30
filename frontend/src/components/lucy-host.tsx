/*
 * Praxis924 — Lucy hosting a screen.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 *
 * THE TEST THIS COMPONENT EXISTS FOR (owner):
 *
 *     "Who is the host of this screen?"
 *     If the answer is "the Praxis UI", the screen fails. If it is "Lucy", it passes.
 *
 * The dashboard failed it. Lucy was technically first on the page — and still lost,
 * because she was a bordered CARD among cards, sitting above a primary-action panel with
 * a bigger gradient and a big green button. First in the DOM, fourth in the eye. The
 * screen read as "nice dark dashboard", and Lucy was noticed about five seconds later.
 *
 * So this is deliberately NOT a card:
 *   - no border, no panel, no surface — a card makes her a widget on someone else's page
 *   - her line is the largest text on the screen, in the reading line, not in a corner
 *   - the work follows her rather than competing with her
 *
 * Constitutionally unchanged: she still only says what she knows (A9/C8), still speaks
 * about the work rather than the learner (A3), still claims nothing when there is nothing
 * to claim. Hosting is a matter of TYPOGRAPHY AND SPACE, not of her saying more.
 */
"use client"

import { useRouter } from "next/navigation"
import { ArrowRight } from "lucide-react"

import { useMentorPresence } from "../services/use-mentor-presence"
import { useAuthStore } from "../store/use-auth-store"
import { LUCY_STARTING_FRAME, lucyDailyGreeting, prettyTrack } from "../lib/lucy-voice"
import { expressionFor } from "../lib/lucy-presence-map"
import { LucyExpression } from "./lucy-expression"

export function LucyHost() {
  const router = useRouter()
  const presence = useMentorPresence("dashboard")
  const user = useAuthStore((s) => s.user)

  // An ambient presence never flashes a loader (A7: waiting is a communicative surface,
  // and a skeleton would communicate the wrong thing).
  if (!presence) return null

  const firstName = (user?.full_name || "").split(" ")[0] || undefined
  const greeting = presence.warming_up
    ? presence.greeting_seed
    : lucyDailyGreeting(new Date().getHours(), firstName)

  const track = user?.learning_track || ""
  const focus = presence.today_focus

  // The MENTOR STATE this surface is in — never an expression (presence map §0).
  // Warming up = she is still meeting this learner (greeting); Mentor OS leading with
  // a celebration = a mastery milestone it computed FROM EVIDENCE (so §2.3's
  // demonstrated-capability-change condition held server-side); otherwise daily_plan.
  const state = presence.warming_up
    ? "greeting"
    : presence.lead === "celebration"
      ? "milestone"
      : "daily_plan"
  const expression = expressionFor(state)

  return (
    <section className="pt-4 pb-2 sm:pt-8">
      <div className="flex items-start sm:items-center gap-4 sm:gap-8">
        {/* Hosting size, per lucy-screen-rules §2. */}
        <LucyExpression
          expression={expression}
          size="xl"
          priority
          className="shrink-0 -ml-2 hidden sm:block"
        />
        <LucyExpression
          expression={expression}
          size={132}
          className="shrink-0 sm:hidden"
        />

        <div className="min-w-0 flex-1">
          {/* Her line is the page's headline. Nothing else on this screen is bigger. */}
          <h1 className="font-headline-lg text-2xl sm:text-[32px] leading-tight font-bold text-on-surface">
            {greeting}
          </h1>

          {presence.warming_up ? (
            <p className="mt-3 text-[15px] sm:text-base text-on-surface-variant max-w-xl leading-relaxed">
              {track
                ? LUCY_STARTING_FRAME.known(prettyTrack(track))
                : "I know this curriculum inside out. What I don't know yet is you."}
            </p>
          ) : (
            focus.length > 0 && (
              <p className="mt-3 text-[15px] sm:text-base text-on-surface-variant max-w-xl leading-relaxed">
                {focus[0].reason}
              </p>
            )
          )}

          {/* One way forward, stated as a sentence rather than a competing hero panel.
              A second gradient block here is what made her lose her own page. */}
          <button
            onClick={() =>
              router.push(
                focus[0]?.lesson_id
                  ? `/learn/lessons/${focus[0].lesson_id}`
                  : track
                    ? `/learn/${track}`
                    : "/learn"
              )
            }
            className="mt-5 inline-flex items-center gap-2 text-[15px] font-bold text-primary hover:gap-3 transition-all"
          >
            {presence.warming_up
              ? track
                ? LUCY_STARTING_FRAME.cta(prettyTrack(track))
                : LUCY_STARTING_FRAME.ctaGeneric
              : "Start where I'd start"}
            <ArrowRight className="w-4 h-4" />
          </button>

          {/* The longitudinal thread — quiet, below the fold of attention. */}
          {presence.continuity.length > 0 && (
            <p className="mt-6 text-xs text-on-surface-variant/70">
              {presence.continuity[0].text_seed}
            </p>
          )}
        </div>
      </div>
    </section>
  )
}
