/*
 * Praxis924 — Lucy's single app-wide mount.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Mounted ONCE, in the ROOT layout. This placement is constitutional, not stylistic.
 *
 * TR-1: "Lucy does not enter and does not exit. The learner moves; Lucy persists."
 * Mounting her inside a route group would unmount her at that group's boundary — and
 * /practice/* (where the learner does the hardest work, and where R3's "presence
 * maintained, intervention withheld" is most load-bearing) lives OUTSIDE the
 * (dashboard) group. A per-group mount therefore made Lucy vanish at exactly the
 * moment struggle begins, which is:
 *
 *   TR-1 — she would enter and exit per surface
 *   TR-5 — constrained surfaces narrow her channels; they do not remove her
 *   R3   — the only admissible configuration during struggle requires her PRESENT
 *   A1   — responsiveness contingent on route is contingent responsiveness
 *
 * Mounting twice would be worse than once in the wrong place: React would remount her
 * when crossing route groups, which is the "a new Lucy on every screen" failure TR-1
 * exists to forbid.
 */
"use client"

import { useEffect } from "react"
import { usePathname } from "next/navigation"

import { useUIStore } from "@/shared/store/use-ui-store"
// `./lucy-body` is intentionally no longer imported — see the note at the render site.
import { LucySurfaceBinding } from "./lucy-surface-binding"
import { LucyInspector } from "./lucy-inspector"

/**
 * Where a mentoring relationship exists at all.
 *
 * "Lucy Everywhere" was revised by the owner after the first behavioural walk, and the
 * revision matters:
 *
 *     Lucy Everywhere the learner is LEARNING — not everywhere in the application.
 *
 * A session walk found her sitting in `present/none` on Messages, Search and Chat,
 * claiming nothing while the learner did something that was not learning. That fails
 * the standing test for any Lucy interaction — *if she were removed here, what would
 * the learner lose?* On a utility surface the answer is "nothing", so she does not
 * belong there. Presence with nothing to attend to is not warmth; by §6.3 it is the
 * body register making a claim that is not true.
 *
 * `/chat` is excluded for a different reason (owner ruling 3): that page IS Lucy. A
 * body in the corner while the whole surface is her produces two Lucys on one screen.
 *
 * An allowlist rather than a blocklist: a new public page must not silently acquire a
 * mentor, and a new learner surface should be an explicit decision to include.
 */
const LEARNER_SURFACES = [
  "/dashboard",
  "/learn",
  "/practice",
  "/progress",
  "/journey", // the daily plan
  "/mock-interview",
  "/onboarding",
]

/**
 * Surfaces that render the dashboard sidebar — i.e. everything in the (dashboard)
 * route group. /practice/* is deliberately absent: it sits outside that group and has
 * no sidebar, which is exactly why Lucy's offset cannot be a constant.
 */
const SIDEBAR_SURFACES = [
  "/dashboard",
  "/learn",
  "/chat",
  "/journey",
  "/progress",
  "/search",
  "/messages",
  "/profile",
]

/** Widths of the dashboard sidebar, matching (dashboard)/layout.tsx's w-72 / w-20. */
const SIDEBAR_PX = 288
const SIDEBAR_COLLAPSED_PX = 80

/**
 * Surfaces where Lucy HOSTS the screen rather than accompanying the learner through it.
 *
 * The corner body is suppressed here, for the same reason it is suppressed on /chat: two
 * Lucys on one screen. It is also the specific thing that made her read as an Intercom /
 * Zendesk support widget — a dog parked in the bottom-right corner is the exact posture
 * of a support bot, and the opposite of what a dog actually does. A dog sits in front of
 * you, watches, walks with you, waits. A support widget waits in a corner for you to need
 * it.
 *
 * Where she hosts, she is the page. Where she accompanies, she is present in the lane.
 *
 * /onboarding is hosted too (owner ruling 2026-07-30): the welcome beat opens on her at
 * full size, and a corner body next to "Hi — I'm Lucy" is two Lucys on one screen — the
 * exact duplicate-representation failure Move 1 deleted the sparkle icon for.
 */
const HOSTED_SURFACES = ["/dashboard", "/onboarding"]

/**
 * Width of Lucy's reserved lane on desktop, and the strip she gets on phones.
 *
 * The lane's OCCUPANT changed on 2026-08-02 (owner: remove the second Lucy), so its size
 * did too. It used to reserve room for the corner body — 96px of figure — with the floating
 * entry point parked BESIDE it, which is why the button sat 112px in from the right edge.
 * With the body gone the lane reserves the entry point itself: a 56px disc plus its 16px
 * margin. The lane still exists because SP-5 has not changed — she gets space, she does not
 * float over the work — only what stands in it has.
 */
const LANE_PX = 80
const LANE_BOTTOM_PX = 76

export function LucyShell() {
  const pathname = usePathname()
  const collapsed = useUIStore((s) => s.sidebarCollapsed)

  const inRelationship = LEARNER_SURFACES.some(
    (p) => pathname === p || pathname?.startsWith(`${p}/`)
  )
  // Where she hosts, the corner body would be a second Lucy — and the corner is exactly
  // the support-widget posture. She is the page there instead.
  const hosts = HOSTED_SURFACES.some((p) => pathname === p || pathname?.startsWith(`${p}/`))

  // SP-5 — Lucy gets a RESERVED LANE, never a float over content.
  //
  // The first behavioural walk found her occluding text on 10 of 10 surfaces, including
  // sitting on top of a "Export my data" link. That is not a positioning bug that can be
  // nudged away: any fixed element over a scrolling content area will eventually cover
  // something. SP-5 says "never occlude the work — including transiently", so the layout
  // has to give her space rather than the element having to dodge.
  //
  // These variables are set on the document root so every shell can consume them without
  // knowing anything about Lucy. When she is absent the lane collapses to zero, so
  // utility surfaces lose nothing.
  useEffect(() => {
    const root = document.documentElement
    const wantsLane = inRelationship && !hosts
    // Desktop and phone reserve DIFFERENT axes (see globals.css SP-5) — `--lucy-lane`
    // (right-hand padding) only means something at the `.lucy-anchor` desktop breakpoint
    // (768px); below it there is no side lane, only the bottom strip. Before this media
    // query, both variables were set together regardless of width, so every mobile
    // learner surface (including the lesson viewer) carried an 80px right-padding
    // reserved for a lane that was never actually rendered there — squeezing the whole
    // reading column into ~74% of a 375px screen.
    const mq = window.matchMedia("(min-width: 768px)")
    const apply = () => {
      const isDesktop = mq.matches
      root.style.setProperty("--lucy-lane", wantsLane && isDesktop ? `${LANE_PX}px` : "0px")
      root.style.setProperty("--lucy-lane-bottom", wantsLane && !isDesktop ? `${LANE_BOTTOM_PX}px` : "0px")
    }
    apply()
    mq.addEventListener("change", apply)
    return () => {
      mq.removeEventListener("change", apply)
      root.style.setProperty("--lucy-lane", "0px")
      root.style.setProperty("--lucy-lane-bottom", "0px")
    }
  }, [inRelationship, hosts])

  if (!inRelationship) return null

  // SP-1 — the lane is anchored to the content area, so the sidebar's collapse state
  // still matters on phones-to-desktop transitions. Navigation between surfaces is not
  // a cause for it to move; the sidebar genuinely changing width is.
  const hasSidebar = SIDEBAR_SURFACES.some(
    (p) => pathname === p || pathname?.startsWith(`${p}/`)
  )
  const left = hasSidebar ? (collapsed ? SIDEBAR_COLLAPSED_PX : SIDEBAR_PX) : 0

  return (
    <div style={{ ["--lucy-left" as string]: `${left}px` }}>
      {/* NO CORNER BODY (owner, 2026-08-02). Once the entry point took her face, the body
          register made her appear TWICE on every companion surface — the §3.1 violation the
          reserved lane had been quietly accommodating rather than preventing. The entry point
          is now the single corner presence.

          `lucy-body.tsx` is deliberately NOT deleted: its posture, breathing and gaze work is
          the only thing that can carry expression at size, and the entry point provably cannot
          (LucyExpression falls back to the static face at ≤32px, and per make-lucy-face.mjs the
          eleven poses do not share a framing). If she is ever wanted at full presence on a
          surface, that is the component to bring back — not a new one. */}
      <LucySurfaceBinding />
      <LucyInspector />
    </div>
  )
}
