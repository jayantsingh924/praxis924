/*
 * Praxis924 — Build journal (public). A chronological devlog of every feature
 * and architecture chapter, from day one to now, rendered as a timeline.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
import Link from "next/link"
import type { Metadata } from "next"
import { ArrowRight, Clock } from "lucide-react"
import { PublicNav } from "../../../components/public-nav"
import { BLOG_POSTS, postsByMonth } from "../../../data/blog-posts"

export const metadata: Metadata = {
  title: "Build Journal — Praxis924",
  description:
    "Every feature and architecture decision behind Praxis924, in the order it was built — from day one to now.",
}

function badgeClasses(badge: string): string {
  if (badge === "AI FEATURE") return "text-primary bg-primary/10 border-primary/20"
  if (badge === "NEW") return "text-secondary bg-secondary/10 border-secondary/20"
  if (badge === "ARCHITECTURE") return "text-tertiary bg-tertiary/10 border-tertiary/20"
  return "text-on-surface-variant/70 bg-surface-container-high/50 border-outline-variant/20"
}

export default function BlogIndex() {
  const groups = postsByMonth()
  const firstDate = BLOG_POSTS[BLOG_POSTS.length - 1]?.dateLabel

  return (
    <div className="min-h-screen flex flex-col bg-[#0f1714] text-[#eaf2ed]">
      <PublicNav active="blog" />

      <main className="flex-grow">
        {/* Header */}
        <section className="relative pt-16 pb-12 overflow-hidden border-b border-outline-variant/10">
          <div className="absolute top-0 right-0 w-[500px] h-[500px] rounded-full bg-primary/4 blur-[120px] pointer-events-none" />
          <div className="relative max-w-[880px] mx-auto px-6">
            <p className="font-['JetBrains_Mono'] text-[10px] uppercase tracking-[0.3em] text-primary mb-4">
              Built in the open
            </p>
            <h1 className="font-['Geist'] font-bold tracking-tighter text-on-background mb-5" style={{ fontSize: "clamp(34px, 5vw, 52px)", lineHeight: 1.05 }}>
              The build journal.
            </h1>
            <p className="text-on-surface-variant text-lg max-w-2xl leading-relaxed">
              Every feature and every architecture decision behind Praxis924 — written up as it was
              built, newest first. Read the story of a piece, then share it.
            </p>
            <div className="flex flex-wrap gap-3 mt-8">
              <span className="inline-flex items-center gap-2 text-xs font-['JetBrains_Mono'] uppercase tracking-widest text-on-surface-variant/60 bg-surface-container-high/40 border border-outline-variant/20 px-3 py-1.5 rounded-full">
                {BLOG_POSTS.length} posts
              </span>
              {firstDate && (
                <span className="inline-flex items-center gap-2 text-xs font-['JetBrains_Mono'] uppercase tracking-widest text-on-surface-variant/60 bg-surface-container-high/40 border border-outline-variant/20 px-3 py-1.5 rounded-full">
                  since {firstDate}
                </span>
              )}
            </div>
          </div>
        </section>

        {/* Timeline */}
        <section className="py-14">
          <div className="max-w-[880px] mx-auto px-6">
            {groups.map((group) => (
              <div key={group.label} className="mb-14 last:mb-0">
                {/* Month marker */}
                <div className="flex items-center gap-4 mb-8">
                  <h2 className="font-['Geist'] text-xl font-bold text-on-surface whitespace-nowrap">
                    {group.label}
                  </h2>
                  <div className="h-px flex-grow bg-gradient-to-r from-outline-variant/30 to-transparent" />
                  <span className="text-[10px] font-['JetBrains_Mono'] uppercase tracking-widest text-on-surface-variant/40">
                    {group.posts.length} {group.posts.length === 1 ? "post" : "posts"}
                  </span>
                </div>

                {/* Entries: a vertical rail on the left, cards on the right */}
                <ol className="relative border-l border-outline-variant/15 ml-2 sm:ml-3 space-y-6">
                  {group.posts.map((post) => (
                    <li key={post.slug} className="relative pl-6 sm:pl-8">
                      <span className="absolute -left-[6px] top-6 w-[11px] h-[11px] rounded-full bg-primary ring-4 ring-[#0f1714]" />
                      <Link
                        href={`/blog/${post.slug}`}
                        className="group block glass-card rounded-2xl p-6 hover:border-primary/30 transition-colors"
                      >
                        <div className="flex flex-wrap items-center gap-3 mb-3">
                          <span className={`inline-flex items-center text-[9px] font-['JetBrains_Mono'] uppercase tracking-widest border px-2 py-0.5 rounded-full ${badgeClasses(post.badge)}`}>
                            {post.badge}
                          </span>
                          <span className="text-[11px] font-['JetBrains_Mono'] uppercase tracking-widest text-on-surface-variant/40">
                            {post.dateLabel}
                          </span>
                          <span className="inline-flex items-center gap-1 text-[11px] font-['JetBrains_Mono'] text-on-surface-variant/40">
                            <Clock className="w-3 h-3" /> {post.readMins} min
                          </span>
                        </div>
                        <h3 className="font-['Geist'] text-xl font-bold text-on-surface mb-2 group-hover:text-primary transition-colors">
                          {post.title}
                        </h3>
                        <p className="text-on-surface-variant text-sm leading-relaxed mb-4">
                          {post.summary}
                        </p>
                        <span className="inline-flex items-center gap-1.5 text-sm font-bold text-primary group-hover:gap-2.5 transition-all">
                          Read the story <ArrowRight className="w-4 h-4" />
                        </span>
                      </Link>
                    </li>
                  ))}
                </ol>
              </div>
            ))}
          </div>
        </section>
      </main>

      <footer className="border-t border-outline-variant/10 bg-surface-container-lowest/50">
        <div className="max-w-[880px] mx-auto px-6 py-10 flex flex-col sm:flex-row items-center justify-between gap-4">
          <p className="text-[11px] font-['JetBrains_Mono'] text-on-surface-variant/40 uppercase tracking-widest">
            © 2026 Praxis924 · Built in the open
          </p>
          <Link href="/" className="text-sm font-medium text-on-surface-variant hover:text-primary transition-colors">
            ← Back to home
          </Link>
        </div>
      </footer>
    </div>
  )
}
