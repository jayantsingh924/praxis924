/*
 * Praxis924 — Lucy's Mentor Presence Entry Point (screen rules §5, owner-ratified 2026-08-02).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Mounted once in the dashboard layout so Lucy is reachable from every page. This is NOT a
 * chat launcher any more: it is her, resident in the corner, and chat is how you reach her.
 * The learner reading it should produce is "Lucy = AI Mentor = Chat".
 *
 * WHY THE FACE IS ALLOWED HERE, given screen rules §3.2 forbids floating support widgets:
 * artwork is not what separates a mentor from a widget — SPEAKING FIRST WITH SOMETHING TRUE
 * is. A widget waits in a corner to be needed. So the greeting below is not a decoration on
 * the face change, it is the CONDITION of it (§5): if the earned greeting or its day latch
 * is ever removed, this button owes a return to a neutral MessageSquare, because a face
 * without a voice is exactly the support-bot avatar the 2026-08-01 ruling named.
 *
 * NOT to be confused with domains/community/components/chat-dock.tsx, which is the DIRECT MESSAGING dock.
 *
 * Offsets: the layout renders a `fixed bottom-0 h-16` mobile nav on `md:hidden`, so a
 * bottom-6 anchor would sit on top of it. `bottom-24` clears it on phones; desktop has no
 * bar and uses `md:bottom-10`.
 */
"use client"

import { useEffect, useState } from "react"
import { usePathname, useRouter } from "next/navigation"

import { LucyFace } from "./lucy-face"
import { useChatDockStore } from "@/domains/community/store/use-chat-dock-store"
import { useUIStore } from "@/shared/store/use-ui-store"
import { useAuthStore } from "@/shared/session/use-auth-store"
import { useMentorPresence } from "../hooks/use-mentor-presence"
import { PRESENCE_MAP, mentorStateForLead } from "../lib/lucy-presence-map"
import { shouldGreet, markGreeted, type GreetingToken } from "../lib/lucy-greeting-latch"

/** Owner ruling: the bubble is a moment. It clears itself rather than becoming furniture. */
const GREETING_MS = 6000

export function LucyLauncher() {
  const router = useRouter()
  const pathname = usePathname()
  const dockConversation = useChatDockStore((s) => s.activeConversation)
  // While a lesson is open, launching Lucy carries that lesson as her grounding
  // scope (/chat?lesson_id=…) — the same wiring as the lesson viewer's "Ask
  // Lucy" button, so the floating entry point stops opening a generic chat and
  // Lucy answers "in your current lesson…" like a mentor who was in the room.
  const activeLessonId = useUIStore((s) => s.activeLessonId)
  const userId = useAuthStore((s) => s.user?.id)
  // Ambient presence, not a push: a single quiet dot when Lucy actually has
  // today's focus for this learner (never for a warming-up/dormant learner, and
  // no pulsing/count that would nag). Article VII — presence is free, pushes are
  // earned. Read-only; the hook stays silent on any failure.
  const presence = useMentorPresence("dashboard")
  const hasFocus = !!presence && !presence.warming_up && presence.today_focus.length > 0

  const [greeting, setGreeting] = useState<string | null>(null)

  // A milestone is the one in-day event that has earned a second greeting; everything else
  // rides the single daily one. `lead` is backend-derived, so this reads evidence rather
  // than deciding what counts as significant (Journey Authority: consumers present, they
  // never derive).
  const token: GreetingToken = presence?.lead === "celebration" ? "celebration" : "daily"
  const state = mentorStateForLead(presence?.lead ?? "")
  const maxLines = PRESENCE_MAP[state].maxLines
  const seed = presence?.greeting_seed?.trim() || ""

  // Decided in an effect, never during render: localStorage is read here and the auth store
  // hydrates synchronously from it, so branching on either at render time hydration-mismatches
  // (React #418) — the server has no idea whether this learner was greeted today.
  useEffect(() => {
    // `maxLines: 0` is a real state, not an omission — Lucy present and silent. `idle`
    // resolves here whenever the lead is unknown, so an unrecognised payload goes quiet
    // instead of guessing a tone.
    if (!userId || !seed || maxLines === 0) return
    if (!shouldGreet(userId, token)) return
    markGreeted(userId, token)
    setGreeting(seed)
    const t = setTimeout(() => setGreeting(null), GREETING_MS)
    return () => clearTimeout(t)
  }, [userId, seed, maxLines, token])

  // Never float this over another chat's composer — its bottom-right corner is
  // exactly where every send button lives. That's Lucy's own page, /messages
  // (the inline thread), and any page where <ChatDock/> has a conversation open.
  // The dock case was a live bug: both elements independently parked at
  // `bottom-24 right-*` (each correctly clearing the mobile nav) at the same
  // z-50, and this button renders later — so it won the hit-test and sat on top
  // of the dock's send button and its minimized pill's close button, meaning
  // "Send" on a DM navigated to Lucy instead. Lucy stays one tap away in the
  // bottom nav / sidebar.
  if (pathname?.startsWith("/chat") || pathname === "/messages") return null
  if (dockConversation) return null
  // §3.1 — never two Lucys on one screen. Suppressed on surfaces she HOSTS: she is already
  // the largest thing above the fold there, and a second corner Lucy reads as one broken
  // element rather than two. §5 kept this deliberately: "the same component on every page"
  // means one component, not one that is visible everywhere.
  if (pathname === "/dashboard" || pathname?.startsWith("/dashboard/")) return null

  return (
    // The wrapper owns the position so the bubble is a SIBLING of the button, not a child:
    // a <button> containing a status paragraph absorbs that text into its accessible name,
    // which would make the control announce itself as today's plan.
    <div
      // The TRUE corner, since 2026-08-02. The lane used to be added to both offsets because
      // it was reserved for the corner BODY and this button stood beside it — which is why it
      // sat 112px in from the right with a second Lucy filling the gap. With the body retired
      // the lane reserves THIS element, so it occupies the lane rather than clearing it;
      // adding the offset again would push it into empty space.
      //
      // The extra 0.5rem over the mobile nav's clearance is a safe margin, not a nudge: at
      // 56px the button sat close enough to the bar that the two read as one stacked control
      // (owner, 2026-08-02).
      // 24px, not 16 (owner, 2026-08-02: "corner me chipki hui"). 16px is the low end of a
      // FAB's conventional margin and it read as stuck to the edge rather than placed — a
      // regression from removing the corner body, which had been holding this button 112px
      // in from the right. The bottom drops 48 → 32 on desktop in the same move: a 16/48
      // margin is a 3× asymmetry, and the eye reads unequal margins as an accident.
      //
      // NOTE for anyone re-measuring: a classic scrollbar (Windows Chrome) sits OUTSIDE the
      // containing block a fixed element resolves against, so the gap to the window edge is
      // ~15px larger there than in a headless capture. These numbers are the content-edge
      // gap, which is the one that stays constant.
      style={{
        right: "1.5rem",
        bottom: "calc(6.5rem + env(safe-area-inset-bottom))",
      }}
      // Clear Lucy's reserved lane. The second behavioural walk found this button and
      // Lucy's body stacked in the same corner on every learning surface — two Lucy
      // affordances occupying one spot, which reads as one broken element rather than
      // two. The lane collapses to 0px where Lucy is absent, so utility surfaces keep
      // the original placement.
      // Mobile keeps 6.5rem: that clearance is FUNCTIONAL, not aesthetic — it clears the
      // `fixed bottom-0 h-16` nav. Only desktop, which has no bar, is tuned for balance.
      className="fixed md:!bottom-8 z-50 flex flex-col items-end gap-2 pointer-events-none"
    >
      {greeting && (
        <div
          role="status"
          data-lucy-nudge
          // Capped by the presence map's row, not by a number chosen here — `maxLines` is a
          // HARD CAP on what Lucy may say in a state, and greeting_seed is model-adjacent
          // copy that can run long.
          //
          // The cap no longer subtracts `--lucy-lane`. It had to while this column sat inset
          // beside the corner body — without it the bubble rendered flush against x=0 at
          // 375px, with no margin at all. Now the column is at the true corner, so the space
          // available really is `100vw - 2.5rem` again.
          // POINTER-TRANSPARENT, deliberately. This is a `role="status"` announcement
          // with nothing clickable inside it, and it is `fixed` in the corner — so for the
          // six seconds it is up it was swallowing clicks meant for whatever the page has
          // under that corner. On the Journey that is the calendar rail; on any surface it
          // is whatever happens to sit bottom-right. An ambient greeting must never be able
          // to take an interaction the learner aimed at the product.
          //
          // Only the launcher button below keeps pointer events: it is the one thing here
          // a learner can actually mean to press.
          className="pointer-events-none max-w-[min(17rem,calc(100vw-2.5rem))] rounded-2xl rounded-br-md border border-primary/25 bg-[#18221d] px-3.5 py-2.5 text-sm text-on-surface shadow-lg"
        >
          {/* The clamp lives on an INNER element, and that element must NOT be given a
              `display` of its own — two traps here, both found by probing computed style
              rather than reading the markup:
                1. `overflow: hidden` clips to the PADDING box, not the content box. Clamping
                   the padded bubble let the overflowing line paint its first ~10px into that
                   bottom padding, so the border cut horizontally through "guiding you".
                2. `line-clamp` works by setting `display: -webkit-box`. Anything that wins on
                   `display` silently disables it while leaving `-webkit-line-clamp` in the
                   computed style, so it LOOKS configured and does nothing. A `block` utility
                   here did exactly that; on the padded div, Chromium blockified `-webkit-box`
                   to `flow-root` because that div is a flex item. Hence a bare span. */}
          <span className={maxLines === 1 ? "line-clamp-1" : "line-clamp-2"}>{greeting}</span>
        </div>
      )}

      <button
        onClick={() => router.push(activeLessonId ? `/chat?lesson_id=${activeLessonId}&from=lesson` : "/chat")}
        aria-label="Ask Lucy"
        title="Ask Lucy"
        // A dark disc rather than the old solid-primary fill: her face is photographic, and
        // a saturated green plate behind it both fought the art and kept the shape reading
        // as a generic FAB. The primary survives as the ring and a MUTED glow — alpha .25,
        // down ~38% from the .4 first shipped. Owner, 2026-08-02: "calm mentor, not
        // attention-seeking chatbot." The glow announces her; it should not compete with her.
        className="pointer-events-auto w-12 h-12 md:w-14 md:h-14 bg-[#18221d] border border-primary/30 rounded-full shadow-[0_8px_24px_rgba(16,224,160,0.25)] flex items-center justify-center relative hover:scale-110 active:scale-90 transition-transform motion-reduce:transition-none group"
      >
        {/* Her face IS the identity here (§5). The expression pack cannot be used at this
            size: LucyExpression falls back to this same static face at ≤32px and renders a
            tall portrait above it, and per make-lucy-face.mjs the eleven expressions do not
            share a framing, so per-expression face crops need eleven measured boxes. The
            mentor state therefore reaches the learner through the GREETING, not the art. */}
        <LucyFace size="lg" decorative />
        {/* Ambient "Lucy has something for you today" — a quiet ring dot, not a badge.
            12px, down from 14px: on a 48px disc the larger dot read as a notification
            badge, which is the one thing this signal must never look like. */}
        {hasFocus && (
          <span className="absolute -top-0.5 -right-0.5 w-3 h-3 rounded-full bg-amber-400 border-2 border-[#0f1714]" />
        )}
        {/* Suppressed while she is actually speaking — a hover tooltip stacked on the
            greeting is two Lucy voices in one corner. */}
        {!greeting && (
          <span className="absolute right-20 bg-[#18221d] px-4 py-2 rounded-lg text-sm border border-[#3a4a40]/30 opacity-0 group-hover:opacity-100 transition-opacity motion-reduce:transition-none whitespace-nowrap pointer-events-none text-white hidden md:block">
            {hasFocus ? "Lucy has today's focus" : "Ask Lucy"}
          </span>
        )}
      </button>
    </div>
  )
}
