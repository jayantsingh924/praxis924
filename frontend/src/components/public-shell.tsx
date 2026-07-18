// Copyright © 2026 Jayant Singh <jayantsingh924@gmail.com>. Proprietary — see LICENSE.
"use client"

// Shared chrome for public, non-landing marketing pages (e.g. the build journal
// at /blog). Gives them the same header menu + footer as the landing page so a
// visitor is never dropped onto a bare page with no navigation. The landing page
// keeps its own bespoke header; everything else public wraps in <PublicShell>.

import { useEffect, useState, type ReactNode } from "react"
import Link from "next/link"
import { Menu, X } from "lucide-react"
import { useAuthStore } from "../store/use-auth-store"
import { BrandLogo } from "./brand-logo"

const NAV_LINKS: [string, string][] = [
  ["Home", "/"],
  ["Curriculum", "/learn"],
  ["Build journal", "/blog"],
  ["About", "/about"],
  ["Pricing", "/#pricing"],
  ["Contact", "/contact"],
]

export function PublicShell({ children }: { children: ReactNode }) {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)

  // Auth-aware CTA, gated behind `mounted` so SSR and first client paint agree.
  const token = useAuthStore((s) => s.token)
  const role = useAuthStore((s) => s.user?.role)
  const [authMounted, setAuthMounted] = useState(false)
  useEffect(() => { setAuthMounted(true) }, [])
  const loggedIn = authMounted && !!token
  const appHref = role === "admin" ? "/admin" : "/dashboard"

  return (
    <div className="min-h-screen flex flex-col bg-[#0f1714] text-[#eaf2ed]">
      {/* ── Header ──────────────────────────────────────────────── */}
      <header className="w-full sticky top-0 z-50 bg-[#0f1714]/80 backdrop-blur-md border-b border-primary/10">
        <div className="flex justify-between items-center px-4 sm:px-6 max-w-[1280px] mx-auto h-16 sm:h-20">
          <BrandLogo />

          <nav className="hidden md:flex gap-4 lg:gap-6">
            {NAV_LINKS.map(([label, href]) => (
              <Link key={label} href={href} className="text-on-surface-variant text-sm font-medium hover:text-primary transition-colors whitespace-nowrap">{label}</Link>
            ))}
          </nav>

          <div className="hidden md:flex items-center gap-4">
            {loggedIn ? (
              <Link href={appHref} className="bg-primary text-on-primary px-5 py-2 rounded-lg text-sm font-bold hover:brightness-110 transition-all active:scale-95 shadow-lg shadow-primary/20">Go to Dashboard</Link>
            ) : (
              <>
                <Link href="/login" className="text-sm font-medium text-on-surface-variant hover:text-primary transition-colors">Sign In</Link>
                <Link href="/register" className="bg-primary text-on-primary px-5 py-2 rounded-lg text-sm font-bold hover:brightness-110 transition-all active:scale-95 shadow-lg shadow-primary/20">Get Started Free</Link>
              </>
            )}
          </div>

          <button className="md:hidden p-2 -mr-2 rounded-lg text-on-surface-variant hover:text-primary transition-colors" onClick={() => setMobileMenuOpen(!mobileMenuOpen)} aria-label="Toggle menu" aria-expanded={mobileMenuOpen}>
            {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
        </div>

        {mobileMenuOpen && (
          <div className="md:hidden border-t border-primary/10 bg-[#0a100d] px-6 py-6 flex flex-col gap-5 animate-slide-in-up">
            {NAV_LINKS.map(([label, href]) => (
              <Link key={label} href={href} className="text-on-surface-variant text-sm font-medium hover:text-primary transition-colors" onClick={() => setMobileMenuOpen(false)}>{label}</Link>
            ))}
            <div className="flex flex-col gap-3 pt-4 border-t border-outline-variant/10">
              {loggedIn ? (
                <Link href={appHref} className="bg-primary text-on-primary px-5 py-3 rounded-lg text-sm font-bold text-center hover:brightness-110 transition-all">Go to Dashboard</Link>
              ) : (
                <>
                  <Link href="/login" className="text-sm font-medium text-center text-on-surface-variant py-2">Sign In</Link>
                  <Link href="/register" className="bg-primary text-on-primary px-5 py-3 rounded-lg text-sm font-bold text-center hover:brightness-110 transition-all">Get Started Free</Link>
                </>
              )}
            </div>
          </div>
        )}
      </header>

      {/* ── Page body ───────────────────────────────────────────── */}
      <main className="flex-grow">
        <div className="max-w-[1280px] mx-auto px-4 sm:px-6 py-10 sm:py-16">
          {children}
        </div>
      </main>

      {/* ── Footer ──────────────────────────────────────────────── */}
      <footer className="border-t border-outline-variant/10 py-10 bg-surface-container-lowest/50">
        <div className="max-w-[1280px] mx-auto px-4 sm:px-6 flex flex-col sm:flex-row items-center justify-between gap-6">
          <BrandLogo size="sm" />
          <nav className="flex flex-wrap justify-center gap-x-6 gap-y-2 text-sm">
            <Link href="/learn" className="text-on-surface-variant hover:text-primary transition-colors">Curriculum</Link>
            <Link href="/blog" className="text-on-surface-variant hover:text-primary transition-colors">Build journal</Link>
            <Link href="/#pricing" className="text-on-surface-variant hover:text-primary transition-colors">Pricing</Link>
            <Link href="/contact" className="text-on-surface-variant hover:text-primary transition-colors">Contact</Link>
          </nav>
          <p className="text-[11px] font-['JetBrains_Mono'] text-on-surface-variant/40 uppercase tracking-widest text-center">© 2026 Praxis924</p>
        </div>
      </footer>
    </div>
  )
}
