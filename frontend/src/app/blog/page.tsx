/*
 * Praxis924 — Build journal (public). A chronological devlog of every feature
 * and architecture chapter, from day one to now, rendered as a timeline.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import Link from "next/link"
import type { Metadata } from "next"
import { ArrowRight, Clock } from "lucide-react"
import { PublicShell } from "@/shared/layout/public-shell"
import { BLOG_POSTS, postsByMonth } from "@/domains/marketing/data/blog-posts"

export const metadata: Metadata = {
  title: "Build Journal — Praxis924",
  description:
    "Every feature and architecture decision behind Praxis924, in the order it was built — from day one to now.",
  alternates: { canonical: "/blog" },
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
    <PublicShell>
      <div className="space-y-10 max-w-[880px] mx-auto pb-4">
        {/* Header */}
        <section className="relative overflow-hidden border-b border-[#3a4a40]/20 pb-8">
          <div className="absolute top-0 right-0 w-[300px] h-[300px] rounded-full bg-primary/3 blur-[80px] pointer-events-none" />
          <div>
            <p className="font-mono text-[10px] uppercase tracking-[0.3em] text-primary mb-3">
              Built in the open
            </p>
            <h1 className="font-bold tracking-tighter text-on-background mb-4" style={{ fontSize: "clamp(28px, 4vw, 40px)", lineHeight: 1.1 }}>
              The build journal.
            </h1>
            <p className="text-on-surface-variant text-base max-w-2xl leading-relaxed">
              Every feature and every architecture decision behind Praxis924 — written up as it was
              built, newest first.
            </p>
            <div className="flex flex-wrap gap-2.5 mt-6">
              <span className="inline-flex items-center gap-2 text-[10px] font-mono uppercase tracking-widest text-on-surface-variant/60 bg-[#18221d]/40 border border-[#3a4a40]/30 px-3 py-1 rounded-full">
                {BLOG_POSTS.length} posts
              </span>
              {firstDate && (
                <span className="inline-flex items-center gap-2 text-[10px] font-mono uppercase tracking-widest text-on-surface-variant/60 bg-[#18221d]/40 border border-[#3a4a40]/30 px-3 py-1 rounded-full">
                  since {firstDate}
                </span>
              )}
            </div>
          </div>
        </section>

        {/* Timeline */}
        <section className="py-2">
          <div>
            {groups.map((group) => (
              <div key={group.label} className="mb-12 last:mb-0">
                {/* Month marker */}
                <div className="flex items-center gap-4 mb-6">
                  <h2 className="text-lg font-bold text-on-surface whitespace-nowrap">
                    {group.label}
                  </h2>
                  <div className="h-px flex-grow bg-gradient-to-r from-[#3a4a40]/20 to-transparent" />
                  <span className="text-[10px] font-mono uppercase tracking-widest text-on-surface-variant/40">
                    {group.posts.length} {group.posts.length === 1 ? "post" : "posts"}
                  </span>
                </div>

                {/* Entries: a vertical rail on the left, cards on the right */}
                <ol className="relative border-l border-[#3a4a40]/25 ml-2 sm:ml-3 space-y-5">
                  {group.posts.map((post) => (
                    <li key={post.slug} className="relative pl-6 sm:pl-8">
                      <span className="absolute -left-[6px] top-6 w-[11px] h-[11px] rounded-full bg-primary ring-4 ring-[#0f1714]" />
                      <Link
                        href={`/blog/${post.slug}`}
                        className="group block bg-[#18221d] border border-[#3a4a40]/20 rounded-2xl p-5 sm:p-6 hover:border-primary/30 transition-colors"
                      >
                        <div className="flex flex-wrap items-center gap-3 mb-2.5">
                          <span className={`inline-flex items-center text-[9px] font-mono uppercase tracking-widest border px-2 py-0.5 rounded-full ${badgeClasses(post.badge)}`}>
                            {post.badge}
                          </span>
                          <span className="text-[10px] font-mono uppercase tracking-widest text-on-surface-variant/40">
                            {post.dateLabel}
                          </span>
                          <span className="inline-flex items-center gap-1 text-[10px] font-mono text-on-surface-variant/40">
                            <Clock className="w-3 h-3" /> {post.readMins} min
                          </span>
                        </div>
                        <h3 className="text-lg font-bold text-on-surface mb-2 group-hover:text-primary transition-colors">
                          {post.title}
                        </h3>
                        <p className="text-on-surface-variant text-sm leading-relaxed mb-4">
                          {post.summary}
                        </p>
                        <span className="inline-flex items-center gap-1.5 text-xs font-bold text-primary group-hover:gap-2.5 transition-all">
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
      </div>
    </PublicShell>
  )
}
