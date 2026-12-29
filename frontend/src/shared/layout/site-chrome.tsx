// Copyright © 2026 Jayant Singh <jayantsingh924@gmail.com>. Proprietary — see LICENSE.
"use client"

/* ════════════════════════════════════════════════════════════════════════
 * THE public-site chrome. Single source of truth for the header, the footer
 * and the ambient backdrop on every unauthenticated surface.
 *
 * WHY THIS FILE EXISTS — it replaces four divergent copies. Before it, the
 * landing page had a bespoke floating-pill header with a motion layer, while
 * `PublicShell` (about, blog), `MarketingShell` (contact, legal) and
 * `PublicNav` each had their own flat `border-b` bar at a different height,
 * a different max-width and a different footer. Clicking from the landing
 * page to /about visibly changed products: the pill became a slab, the
 * aurora vanished, the nav lost half its links and the buttons changed
 * radius. Every new public page reinvented the header and drifted further.
 *
 * So: pages own their CONTENT, this file owns their CHROME. If you need a
 * different header somewhere, add a prop here — do not fork the markup.
 * ════════════════════════════════════════════════════════════════════════ */

import { useEffect, useState, type ReactNode } from "react"
import Link from "next/link"
import { usePathname } from "next/navigation"
import { ArrowUpRight, Mail, Menu, Workflow, X } from "lucide-react"
import { useAuthStore } from "@/shared/session/use-auth-store"
import { BrandLogo } from "@/shared/ui/brand-logo"
import { ScrollProgress } from "@/shared/motion/scroll-progress"
import { ParticleField } from "@/shared/motion/particle-field"

/* ── Navigation model ──────────────────────────────────────────────────
 * Anchor targets (`#platform`) only resolve on the landing page — they are
 * sections of it. Written as bare hashes here and rewritten to `/#platform`
 * by `resolveHref` when rendered anywhere else, so the same nav works on
 * every page instead of silently dead-linking on /about. */
// NB no "Pricing" entry: the landing page's pricing section was removed, and a nav
// link to a `#pricing` anchor that no longer exists is a dead link that silently
// does nothing when clicked. The FAQ still answers the cost question in prose.
const SITE_NAV: ReadonlyArray<{ label: string; href: string }> = [
  { label: "Platform", href: "#platform" },
  // Points at the real curriculum browser, not an anchor. The landing page's
  // `#curriculum` section ("Not a course library. A mentor.") was removed once the
  // product showcase covered the same ground, and a nav link to a deleted anchor
  // silently does nothing when clicked.
  { label: "Curriculum", href: "/learn" },
  { label: "Blog", href: "/blog" },
  { label: "About", href: "/about" },
  { label: "Contact", href: "/contact" },
]

function resolveHref(href: string, onLanding: boolean): string {
  if (!href.startsWith("#")) return href
  return onLanding ? href : `/${href}`
}

/* ── Header ─────────────────────────────────────────────────────────── */

export function SiteHeader({ showScrollProgress = true }: { showScrollProgress?: boolean }) {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)
  const pathname = usePathname()
  const onLanding = pathname === "/"

  // Auth-aware CTA. Gated behind `mounted` so the server render and the
  // client's first paint agree — the auth store reads localStorage
  // synchronously, and branching on it during hydration is React #418
  // (a recurring bug class here; see CLAUDE.md).
  const token = useAuthStore((s) => s.token)
  const role = useAuthStore((s) => s.user?.role)
  const [authMounted, setAuthMounted] = useState(false)
  useEffect(() => {
    setAuthMounted(true)
  }, [])
  const loggedIn = authMounted && !!token
  const appHref = role === "admin" ? "/admin/dashboard" : "/dashboard"

  // Solidify the pill once the page has scrolled: over a hero the translucent
  // pill reads as floating glass, but over dense body copy the text behind it
  // shows through and both become hard to read.
  const [scrolled, setScrolled] = useState(false)
  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 12)
    onScroll()
    window.addEventListener("scroll", onScroll, { passive: true })
    return () => window.removeEventListener("scroll", onScroll)
  }, [])

  // Close the mobile sheet on route change. Without this, tapping a link
  // navigates but leaves the menu open over the new page.
  useEffect(() => {
    setMobileMenuOpen(false)
  }, [pathname])

  const isActive = (href: string) => !href.startsWith("#") && pathname === href

  const cta = (variant: "desktop" | "mobile") => {
    const base =
      variant === "desktop"
        ? "px-5 py-2 rounded-full text-sm font-bold inline-flex items-center justify-center gap-1.5 group"
        : "px-5 py-3 rounded-full text-sm font-bold text-center inline-flex items-center justify-center gap-1.5"
    if (loggedIn) {
      return (
        <Link
          href={appHref}
          className={`${base} bg-primary text-on-primary hover:brightness-110 transition-all active:scale-95 shadow-lg shadow-primary/20`}
        >
          Dashboard
          <ArrowUpRight className="w-4 h-4 transition-transform group-hover:translate-x-0.5 group-hover:-translate-y-0.5" />
        </Link>
      )
    }
    return (
      <Link
        href="/register"
        className={`${base} bg-primary text-on-primary hover:brightness-110 transition-all active:scale-95 shadow-lg shadow-primary/20`}
      >
        Get started
        <ArrowUpRight className="w-4 h-4 transition-transform group-hover:translate-x-0.5 group-hover:-translate-y-0.5" />
      </Link>
    )
  }

  return (
    // The bar is transparent and only supplies the sticky positioning; the visible
    // chrome is the inner rounded pill, so the page's aurora glows read *behind* it
    // instead of being cut off by a full-width edge-to-edge band.
    // The header band itself paints NOTHING — no scrim, no background. The page's
    // ambient backdrop is mounted at the page root, anchored to top 0, so the grid
    // and aurora run underneath the header and out the top of the viewport. An
    // earlier version put a black gradient scrim here to cover the seam left when
    // the backdrop started below the header; that fixed the seam by painting the
    // problem black, which is exactly what made the nav look like it sat on a solid
    // bar. The backdrop belongs behind the header, not a scrim in front of it.
    <header className="w-full sticky top-0 z-50 pt-3 sm:pt-4 px-3 sm:px-5">
      <div
        className={`flex justify-between items-center gap-3 sm:gap-6 px-4 sm:px-6 max-w-[1180px] mx-auto h-14 sm:h-16 rounded-full border ring-1 ring-inset ring-white/[0.04] transition-colors duration-300 backdrop-blur-xl ${
          // Translucent glass, so the backdrop behind it stays visible through the
          // pill. The fill is #16211c rather than the page's #0f1714 on purpose: at
          // the page colour it was the background over the background and read as
          // having no surface at all. Lighter + blurred = a floating glass bar.
          scrolled
            ? "border-primary/25 bg-[#16211c]/85 shadow-[0_12px_44px_-14px_rgba(0,0,0,0.85)]"
            : "border-primary/18 bg-[#16211c]/65 shadow-[0_10px_40px_-14px_rgba(0,0,0,0.6)]"
        }`}
      >
        {/* On the landing page the logo scrolls to top; elsewhere it must actually
            navigate home, so it stays a real link and only gains the scroll
            behaviour when there is somewhere to scroll to. */}
        {onLanding ? (
          <button
            type="button"
            className="shrink-0"
            onClick={() => window.scrollTo({ top: 0, behavior: "smooth" })}
            aria-label="Back to top"
          >
            <BrandLogo linked={false} />
          </button>
        ) : (
          <Link href="/" className="shrink-0" aria-label="Praxis924 home">
            <BrandLogo linked={false} />
          </Link>
        )}

        <nav className="hidden md:flex gap-4 lg:gap-7">
          {SITE_NAV.map(({ label, href }) => (
            <Link
              key={label}
              href={resolveHref(href, onLanding)}
              className={`text-sm font-medium transition-colors whitespace-nowrap ${
                isActive(href) ? "text-primary" : "text-on-surface-variant hover:text-primary"
              }`}
              aria-current={isActive(href) ? "page" : undefined}
            >
              {label}
            </Link>
          ))}
        </nav>

        <div className="hidden md:flex items-center gap-4 shrink-0">
          {!loggedIn && (
            <Link
              href="/login"
              className="text-sm font-medium text-on-surface-variant hover:text-primary transition-colors"
            >
              Sign in
            </Link>
          )}
          {cta("desktop")}
        </div>

        <button
          className="md:hidden p-2 -mr-2 rounded-lg text-on-surface-variant hover:text-primary transition-colors"
          onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
          aria-label="Toggle menu"
          aria-expanded={mobileMenuOpen}
        >
          {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
        </button>
      </div>

      {showScrollProgress && <ScrollProgress />}

      {/* Mobile sheet. Capped and internally scrollable: eight rows (six nav links
          + sign-in + CTA) is ~380px, which fits a 667px phone but not a short
          landscape viewport — and because this sheet lives inside the `sticky`
          header, an overflowing version cannot be scrolled to at all, which would
          put the CTA permanently out of reach. */}
      {mobileMenuOpen && (
        <div className="md:hidden mt-2 mx-auto max-w-[1180px] max-h-[calc(100vh-6rem)] overflow-y-auto rounded-3xl border border-primary/12 bg-[#0a100d]/95 backdrop-blur-xl px-6 py-6 flex flex-col gap-5 animate-slide-in-up shadow-[0_16px_50px_-16px_rgba(0,0,0,0.8)]">
          {SITE_NAV.map(({ label, href }) => (
            <Link
              key={label}
              href={resolveHref(href, onLanding)}
              className={`text-sm font-medium transition-colors ${
                isActive(href) ? "text-primary" : "text-on-surface-variant hover:text-primary"
              }`}
              onClick={() => setMobileMenuOpen(false)}
            >
              {label}
            </Link>
          ))}
          <div className="flex flex-col gap-3 pt-4 border-t border-outline-variant/10">
            {!loggedIn && (
              <Link
                href="/login"
                className="text-sm font-medium text-center text-on-surface-variant py-2"
                onClick={() => setMobileMenuOpen(false)}
              >
                Sign in
              </Link>
            )}
            {cta("mobile")}
          </div>
        </div>
      )}
    </header>
  )
}

/* ── Footer ─────────────────────────────────────────────────────────── */

const FOOTER_PRODUCT: ReadonlyArray<{ label: string; href: string }> = [
  { label: "Platform", href: "#platform" },
  { label: "Curriculum", href: "/learn" },
  { label: "Build journal", href: "/blog" },
  { label: "About", href: "/about" },
  { label: "Get in touch", href: "/contact" },
]

const FOOTER_LEGAL: ReadonlyArray<{ label: string; href: string }> = [
  { label: "Terms", href: "/terms" },
  { label: "Privacy", href: "/privacy" },
  { label: "Security", href: "/security" },
]

/**
 * The full four-column footer, on every public page.
 *
 * Deliberately the RICH version everywhere rather than a compact variant for
 * the "lesser" pages: the legal and contact pages used to end in a single row
 * of five small links, which is where a visitor most often wants to get back
 * into the product and had the fewest ways to.
 */
export function SiteFooter() {
  const pathname = usePathname()
  const onLanding = pathname === "/"

  return (
    // No background fill — separation is carried by the top hairline alone. The
    // footer used to paint `bg-surface-container-lowest/50`, which made it a third
    // distinct tone on a page that should read as one continuous surface.
    <footer className="w-full pt-16 sm:pt-20 pb-12 border-t border-outline-variant/10">
      <div className="max-w-[1280px] mx-auto px-4 sm:px-6">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-10 sm:gap-12 mb-12 sm:mb-16">
          <div className="col-span-1 md:col-span-2">
            <div className="mb-6">
              <BrandLogo size="sm" />
            </div>
            <p className="text-on-surface-variant leading-relaxed max-w-sm mb-8 text-sm">
              Early-stage and built in the open with the people using it. AI-grounded curriculum,
              real mock interviews, and progress that tells you the truth about your readiness.
            </p>
            <div className="flex gap-4">
              <Link
                className="w-10 h-10 rounded-lg glass-card flex items-center justify-center hover:text-primary transition-colors"
                href="/contact"
                aria-label="Contact us"
              >
                <Mail className="w-5 h-5" />
              </Link>
              <Link
                className="w-10 h-10 rounded-lg glass-card flex items-center justify-center hover:text-primary transition-colors"
                href="/register"
                aria-label="Contribute a lesson"
              >
                <Workflow className="w-5 h-5" />
              </Link>
            </div>
          </div>

          <div>
            <h4 className="font-['JetBrains_Mono'] text-[10px] tracking-[0.2em] uppercase text-on-surface-variant mb-6">
              Product
            </h4>
            <nav className="flex flex-col gap-4">
              {FOOTER_PRODUCT.map(({ label, href }) => (
                <Link
                  key={label}
                  className="text-sm text-on-surface-variant hover:text-primary transition-colors"
                  href={resolveHref(href, onLanding)}
                >
                  {label}
                </Link>
              ))}
            </nav>
          </div>

          <div>
            <h4 className="font-['JetBrains_Mono'] text-[10px] tracking-[0.2em] uppercase text-on-surface-variant mb-6">
              Legal
            </h4>
            <nav className="flex flex-col gap-4">
              {FOOTER_LEGAL.map(({ label, href }) => (
                <Link
                  key={label}
                  className="text-sm text-on-surface-variant hover:text-primary transition-colors"
                  href={href}
                >
                  {label}
                </Link>
              ))}
            </nav>
          </div>
        </div>

        <div className="pt-8 border-t border-outline-variant/10 flex flex-col md:flex-row justify-between items-center gap-4">
          <p className="text-[11px] font-['JetBrains_Mono'] text-on-surface-variant/40 uppercase tracking-widest text-center">
            © 2026 Praxis924 · Jayant Singh · All rights reserved.
          </p>
          <span className="text-[11px] font-['JetBrains_Mono'] text-on-surface-variant/40">
            Built in the open
          </span>
        </div>
      </div>
    </footer>
  )
}

/* ── Ambient backdrop ───────────────────────────────────────────────── */

/**
 * The aurora/grid/particle wash that gives the public site its depth.
 *
 * Absolutely positioned — the PARENT must be `relative overflow-hidden`, or the
 * blurred glows will spill and add a horizontal scrollbar to the document
 * (`body` is `overflow-x: hidden`, which hides the symptom on the page but not
 * inside a nested scroller).
 *
 * Two intensities, and the difference is a readability decision rather than
 * taste: `hero` is tuned to sit behind display type, `page` is roughly a third
 * of the opacity because the same wash behind 15px body copy on the legal
 * pages lifted the background enough to eat into text contrast.
 *
 * `pointerDrift` adds `.pointer-drift` to the glow layers. It does NOT install
 * a pointer listener — it relies on an ancestor writing `--pointer-dx/dy`
 * (CSS custom properties inherit), which is what the landing hero does inside
 * its own rAF loop. Passing it without that ancestor is harmless: the
 * properties fall back to 0px and the layers simply sit still.
 */
export function AuroraBackdrop({
  variant = "page",
  pointerDrift = false,
  particles = 0,
}: {
  variant?: "hero" | "page"
  pointerDrift?: boolean
  particles?: number
}) {
  const hero = variant === "hero"
  const drift = pointerDrift ? " pointer-drift" : ""

  return (
    <>
      <div
        className={`absolute inset-0 pointer-events-none ${hero ? "hero-wash" : "page-wash"}`}
        aria-hidden
      />
      <div
        className={`absolute inset-0 pointer-events-none ${hero ? "hero-grid" : "page-grid"}`}
        aria-hidden
      />
      <div
        className={`absolute top-[-12%] right-[-8%] w-[70vw] max-w-[620px] aspect-square rounded-full blur-[130px] pointer-events-none animate-aurora${drift} ${
          hero ? "bg-primary/20" : "bg-primary/[0.07]"
        }`}
        aria-hidden
      />
      <div
        className={`absolute bottom-[-18%] left-[-12%] w-[55vw] max-w-[460px] aspect-square rounded-full blur-[120px] pointer-events-none animate-aurora-slow${drift} ${
          hero ? "bg-secondary/16" : "bg-secondary/[0.06]"
        }`}
        aria-hidden
      />
      {hero && (
        <div
          className={`absolute top-[28%] left-[38%] w-[42vw] max-w-[380px] aspect-square rounded-full bg-secondary/10 blur-[130px] pointer-events-none animate-aurora${drift}`}
          aria-hidden
        />
      )}
      {particles > 0 && <ParticleField count={particles} />}
    </>
  )
}
