/*
 * Praxis924 — shared chrome for public, content-heavy marketing pages
 * (/about, /blog, /blog/[slug]).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * This file used to own its own header, nav model and footer, and had drifted from
 * the landing page's: a flat `border-b` slab instead of the floating pill, four nav
 * links instead of six, `rounded-lg` buttons instead of `rounded-full`, and a
 * one-line footer. All of that now comes from <SiteHeader>/<SiteFooter>, so this is
 * only a LAYOUT: backdrop, content width, vertical rhythm.
 *
 * No longer a client component. The interactivity it used to hold (mobile menu,
 * auth-aware CTA) moved into SiteHeader, so /about and /blog stop shipping this
 * wrapper as client JS — they are static prose and gain nothing from it.
 */
import type { ReactNode } from "react"
import { SiteHeader, SiteFooter, AuroraBackdrop } from "./site-chrome"
import { Reveal } from "@/shared/motion/reveal"

export function PublicShell({ children }: { children: ReactNode }) {
  return (
    <div className="relative min-h-screen flex flex-col bg-[#0f1714] text-[#eaf2ed]">
      {/* Ambient backdrop, confined to the top band of the page.
          `overflow-hidden` is load-bearing, not tidiness: the glows are 130px-blurred
          circles positioned outside the box, and without clipping they widen the
          document and add a horizontal scrollbar.
          Height-limited rather than `inset-0` because these pages can be very long
          (the build journal runs to dozens of entries) and a full-page wash would
          both sit behind body copy and cost a viewport-sized composite on scroll. */}
      <div className="absolute inset-x-0 top-0 h-[560px] overflow-hidden pointer-events-none" aria-hidden>
        <AuroraBackdrop variant="page" particles={10} />
      </div>

      <SiteHeader />

      {/* z-10: the backdrop above is a sibling in the same stacking context, so
          content needs to be lifted out from behind it. */}
      <main className="relative z-10 flex-grow">
        <Reveal className="max-w-[1280px] mx-auto px-4 sm:px-6 py-10 sm:py-16">
          {children}
        </Reveal>
      </main>

      <SiteFooter />
    </div>
  )
}
