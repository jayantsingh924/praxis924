/*
 * Praxis924 — shared chrome for standalone public pages (contact, legal).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 *
 * The landing page keeps its own bespoke header/footer — it's a marketing surface
 * with nav anchors into its own sections. This is the plain version for pages that
 * just need the brand, a way back, and the legal links: without it, each new public
 * page reinvents the header and they drift apart.
 *
 * A server component (no "use client"): every page using it is static prose, so
 * shipping the header as client JS would buy nothing.
 */
import Link from "next/link"
import { BrandLogo } from "./brand-logo"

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
    <div className="min-h-screen flex flex-col bg-[#0f1714] text-[#eaf2ed]">
      <header className="w-full sticky top-0 z-50 bg-[#0f1714]/80 backdrop-blur-md border-b border-outline-variant/10">
        <div className="flex justify-between items-center px-6 max-w-[1000px] mx-auto h-20 gap-4">
          <BrandLogo />
          <div className="flex items-center gap-4 sm:gap-6">
            <Link href="/learn" className="text-sm font-medium text-on-surface-variant hover:text-primary transition-colors">
              {/* Long label collapses under sm so this row can't overflow a 375px phone. */}
              <span className="hidden sm:inline">Explore </span>Curriculum
            </Link>
            <Link
              href="/register"
              className="bg-primary text-on-primary px-4 sm:px-5 py-2 rounded-lg text-sm font-bold hover:brightness-110 transition-all active:scale-95 shadow-lg shadow-primary/20 whitespace-nowrap"
            >
              Get Started
            </Link>
          </div>
        </div>
      </header>

      <main className="flex-grow w-full max-w-[1000px] mx-auto px-6 py-12 sm:py-16">
        <div className="mb-10">
          <h1 className="font-['Geist'] font-bold text-on-surface tracking-tight mb-4" style={{ fontSize: "clamp(30px, 4vw, 44px)" }}>
            {title}
          </h1>
          {subtitle && <p className="text-on-surface-variant text-base sm:text-lg max-w-2xl leading-relaxed">{subtitle}</p>}
          {lastUpdated && (
            <p className="mt-5 text-[10px] font-['JetBrains_Mono'] text-on-surface-variant/40 uppercase tracking-widest">
              Last updated · {lastUpdated}
            </p>
          )}
        </div>
        {children}
      </main>

      <footer className="w-full py-10 bg-surface-container-lowest/50 border-t border-outline-variant/10">
        <div className="max-w-[1000px] mx-auto px-6 flex flex-col sm:flex-row justify-between items-center gap-4">
          <p className="text-[11px] font-['JetBrains_Mono'] text-on-surface-variant/40 uppercase tracking-widest text-center sm:text-left">
            © 2026 Praxis924 · Jayant Singh
          </p>
          <nav className="flex flex-wrap justify-center gap-x-6 gap-y-2">
            {[
              ["Home", "/"],
              ["Contact", "/contact"],
              ["Terms", "/terms"],
              ["Privacy", "/privacy"],
              ["Security", "/security"],
            ].map(([label, href]) => (
              <Link key={href} href={href} className="text-xs text-on-surface-variant/60 hover:text-primary transition-colors">
                {label}
              </Link>
            ))}
          </nav>
        </div>
      </footer>
    </div>
  )
}

/** Shared prose styling for the legal pages. Tailwind's typography plugin isn't
 *  installed, so headings/paragraphs are styled here once rather than per page. */
export function LegalSection({ heading, children }: { heading: string; children: React.ReactNode }) {
  return (
    <section className="mb-10">
      <h2 className="font-['Geist'] text-xl font-bold text-on-surface mb-4 tracking-tight">{heading}</h2>
      <div className="space-y-4 text-sm sm:text-[15px] text-on-surface-variant leading-relaxed [&_a]:text-primary [&_a]:underline [&_a]:underline-offset-2 [&_strong]:text-on-surface [&_ul]:space-y-2 [&_ul]:list-disc [&_ul]:pl-5 [&_code]:font-['JetBrains_Mono'] [&_code]:text-xs [&_code]:text-primary/80">
        {children}
      </div>
    </section>
  )
}
