/*
 * Praxis924 — shared chrome for standalone public pages with a page title
 * (/contact, /terms, /privacy, /security).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Chrome (header, footer, backdrop) comes from <SiteHeader>/<SiteFooter>/<AuroraBackdrop>
 * — the same components the landing page uses. This file previously carried its own
 * header at a different height and max-width, with a two-link nav and a five-link
 * footer, which is why /terms read as a different site than /.
 *
 * What stays here is the part that is genuinely specific: a narrow measure for prose,
 * the page-title block, and the legal section styling.
 *
 * Still a server component: every page using it is static prose, so shipping this as
 * client JS would buy nothing. It renders client components (SiteHeader, Reveal),
 * which is fine — a server component may always render a client one.
 */
import { SiteHeader, SiteFooter, AuroraBackdrop } from "./site-chrome"
import { Reveal } from "@/shared/motion/reveal"

export function MarketingShell({
  title,
  subtitle,
  lastUpdated,
  children,
}: {
  title: string
  subtitle?: string
  /** Rendered verbatim — pass a fixed date string, never a computed "today", or
   *  the page claims it was revised on whatever day the reader loaded it. */
  lastUpdated?: string
  children: React.ReactNode
}) {
  return (
    <div className="relative min-h-screen flex flex-col bg-[#0f1714] text-[#eaf2ed]">
      {/* Top-band backdrop. See the note in public-shell.tsx for why this is
          height-limited and `overflow-hidden` rather than `inset-0`. Particle count
          is lower here than on /about: these pages are dense legal prose, and
          drifting specks behind a wall of 15px text are a distraction rather than
          texture. */}
      <div className="absolute inset-x-0 top-0 h-[480px] overflow-hidden pointer-events-none" aria-hidden>
        <AuroraBackdrop variant="page" particles={7} />
      </div>

      <SiteHeader />

      <main className="relative z-10 flex-grow w-full max-w-[1000px] mx-auto px-6 py-12 sm:py-16">
        <Reveal className="mb-10">
          <h1
            className="font-['Geist'] font-bold tracking-tight mb-4 text-gradient-bright"
            style={{ fontSize: "clamp(30px, 4vw, 44px)" }}
          >
            {title}
          </h1>
          {subtitle && (
            <p className="text-on-surface-variant text-base sm:text-lg max-w-2xl leading-relaxed">{subtitle}</p>
          )}
          {lastUpdated && (
            <p className="mt-5 inline-flex items-center gap-2 text-[10px] font-['JetBrains_Mono'] text-on-surface-variant/40 uppercase tracking-widest">
              <span className="h-px w-6 bg-gradient-to-r from-transparent to-primary/50" />
              Last updated · {lastUpdated}
            </p>
          )}
        </Reveal>
        {children}
      </main>

      <SiteFooter />
    </div>
  )
}

/** Shared prose styling for the legal pages. Tailwind's typography plugin isn't
 *  installed, so headings/paragraphs are styled here once rather than per page.
 *
 *  Wrapped in <Reveal> so sections resolve in as you scroll, matching the rest of
 *  the site. Reduced motion is handled in CSS (`.reveal` is forced to its final
 *  state), so this cannot leave legal text hidden. */
export function LegalSection({ heading, children }: { heading: string; children: React.ReactNode }) {
  return (
    <Reveal as="section" className="mb-10">
      <h2 className="font-['Geist'] text-xl font-bold text-on-surface mb-4 tracking-tight">{heading}</h2>
      <div className="space-y-4 text-sm sm:text-[15px] text-on-surface-variant leading-relaxed [&_a]:text-primary [&_a]:underline [&_a]:underline-offset-2 [&_strong]:text-on-surface [&_ul]:space-y-2 [&_ul]:list-disc [&_ul]:pl-5 [&_code]:font-['JetBrains_Mono'] [&_code]:text-xs [&_code]:text-primary/80">
        {children}
      </div>
    </Reveal>
  )
}
