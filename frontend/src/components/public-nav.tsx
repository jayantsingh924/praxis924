/*
 * Praxis924 — Minimal header for public, unauthenticated pages (e.g. the blog).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
import Link from "next/link"
import { BrandLogo } from "./brand-logo"

export function PublicNav({ active }: { active?: "home" | "blog" }) {
  const link = (href: string, label: string, key: "home" | "blog") =>
    `text-sm font-medium transition-colors ${
      active === key ? "text-primary" : "text-on-surface-variant hover:text-primary"
    }`

  return (
    <header className="w-full sticky top-0 z-50 bg-[#0f1714]/80 backdrop-blur-md border-b border-outline-variant/10">
      <div className="flex justify-between items-center px-6 max-w-[1280px] mx-auto h-20">
        <BrandLogo />
        <nav className="flex items-center gap-6 sm:gap-8">
          <Link href="/" className={link("/", "Home", "home")}>Home</Link>
          <Link href="/blog" className={link("/blog", "Blog", "blog")}>Blog</Link>
          <Link href="/learn" className="hidden sm:inline text-sm font-medium text-on-surface-variant hover:text-primary transition-colors">Curriculum</Link>
          <Link href="/login" className="hidden sm:inline text-sm font-medium text-on-surface-variant hover:text-primary transition-colors">Sign In</Link>
          <Link href="/register" className="bg-primary text-on-primary px-4 sm:px-5 py-2 rounded-lg text-sm font-bold hover:brightness-110 transition-all active:scale-95 shadow-lg shadow-primary/20">
            Get Started
          </Link>
        </nav>
      </div>
    </header>
  )
}
