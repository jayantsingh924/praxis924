/*
 * Praxis924 — Landing-page teaser for the build journal: the latest posts,
 * linking through to /blog. Static, server-rendered.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import Link from "next/link"
import { ArrowRight, Clock } from "lucide-react"
import { BLOG_POSTS } from "../data/blog-posts"

function badgeClasses(badge: string): string {
  if (badge === "AI FEATURE") return "text-primary bg-primary/10 border-primary/20"
  if (badge === "NEW") return "text-secondary bg-secondary/10 border-secondary/20"
  if (badge === "ARCHITECTURE") return "text-tertiary bg-tertiary/10 border-tertiary/20"
  return "text-on-surface-variant/70 bg-surface-container-high/50 border-outline-variant/20"
}

export function BlogPreview() {
  const latest = BLOG_POSTS.slice(0, 6)

  return (
    // No section background — see the note on the curriculum section in
    // landing-page.tsx. One continuous page surface, no alternating bands.
    <section id="blog" className="py-16 sm:py-24 fade-in-up">
      <div className="max-w-[1280px] mx-auto px-4 sm:px-6">
        <div className="text-center mb-12 sm:mb-16">
          <p className="inline-flex items-center gap-3 font-['JetBrains_Mono'] text-[10px] uppercase tracking-[0.3em] text-primary mb-4">
            <span className="h-px w-5 sm:w-8 bg-gradient-to-r from-transparent to-primary/70" />
            Built in the Open
            <span className="h-px w-5 sm:w-8 bg-gradient-to-l from-transparent to-primary/70" />
          </p>
          <h2 className="font-['Geist'] text-3xl sm:text-4xl font-bold text-on-surface mb-4 tracking-tight">
            No vanity metrics. Just a public build log.
          </h2>
          <p className="text-on-surface-variant max-w-2xl mx-auto text-sm sm:text-base">
            We don&apos;t have big user numbers to wave around — so here&apos;s the honest proof the
            loop is real and moving: every feature and architecture decision, written up as it was
            built. Read the story of a piece, then share it as a ready-made Instagram post.
          </p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
          {latest.map((post) => (
            <Link
              key={post.slug}
              href={`/blog/${post.slug}`}
              className="group glass-card rounded-2xl p-6 flex flex-col gap-4 hover:border-primary/30 transition-colors"
            >
              <div className="flex flex-wrap items-center gap-3">
                <span className={`inline-flex items-center text-[9px] font-['JetBrains_Mono'] uppercase tracking-widest border px-2 py-0.5 rounded-full ${badgeClasses(post.badge)}`}>
                  {post.badge}
                </span>
                <span className="text-[10px] font-['JetBrains_Mono'] uppercase tracking-widest text-on-surface-variant/40">
                  {post.dateLabel}
                </span>
                <span className="inline-flex items-center gap-1 text-[10px] font-['JetBrains_Mono'] text-on-surface-variant/40">
                  <Clock className="w-3 h-3" /> {post.readMins} min
                </span>
              </div>
              <h3 className="font-['Geist'] text-base font-bold text-on-surface group-hover:text-primary transition-colors">
                {post.title}
              </h3>
              <p className="text-on-surface-variant text-sm leading-relaxed flex-grow">{post.summary}</p>
              <span className="inline-flex items-center gap-1.5 text-sm font-bold text-primary group-hover:gap-2.5 transition-all">
                Read the story <ArrowRight className="w-4 h-4" />
              </span>
            </Link>
          ))}
        </div>

        <div className="text-center mt-12">
          <Link
            href="/blog"
            className="inline-flex items-center gap-2 bg-primary text-on-primary px-8 py-4 rounded-xl font-bold hover:shadow-[0_0_30px_rgba(16,224,160,0.35)] transition-all active:scale-95 group"
          >
            Read the full build journal
            <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
          </Link>
        </div>
      </div>
    </section>
  )
}
