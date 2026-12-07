/*
 * Praxis924 — Build-journal post detail (public). Renders one feature/chapter's
 * full story with a "Share on Instagram" button. Statically generated per slug.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import Link from "next/link"
import type { Metadata } from "next"
import { notFound } from "next/navigation"
import { ArrowLeft, ArrowRight, Clock } from "lucide-react"
import { PublicShell } from "@/shared/layout/public-shell"
import { BlogShareButton } from "@/domains/marketing/components/blog-share-button"
import { Markdown } from "@/shared/ui/markdown/markdown"
import { BLOG_POSTS, getPost, adjacentPosts } from "@/domains/marketing/data/blog-posts"

export function generateStaticParams() {
  return BLOG_POSTS.map((p) => ({ slug: p.slug }))
}

export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string }>
}): Promise<Metadata> {
  const { slug } = await params
  const post = getPost(slug)
  if (!post) return { title: "Not found — Praxis924" }
  return {
    title: `${post.title} — Praxis924 Build Journal`,
    description: post.summary,
    alternates: { canonical: `/blog/${slug}` },
  }
}

function badgeClasses(badge: string): string {
  if (badge === "AI FEATURE") return "text-primary bg-primary/10 border-primary/20"
  if (badge === "NEW") return "text-secondary bg-secondary/10 border-secondary/20"
  if (badge === "ARCHITECTURE") return "text-tertiary bg-tertiary/10 border-tertiary/20"
  return "text-on-surface-variant/70 bg-surface-container-high/50 border-outline-variant/20"
}

export default async function BlogPostPage({
  params,
}: {
  params: Promise<{ slug: string }>
}) {
  const { slug } = await params
  const post = getPost(slug)
  if (!post) notFound()

  const { prev, next } = adjacentPosts(slug)

  return (
    <PublicShell>
      <div className="max-w-[760px] mx-auto">
        <article className="py-2">
          <Link
            href="/blog"
            className="inline-flex items-center gap-1.5 text-sm font-medium text-on-surface-variant hover:text-primary transition-colors mb-6"
          >
            <ArrowLeft className="w-4 h-4" /> Build journal
          </Link>

          {/* Post header */}
          <div className="flex flex-wrap items-center gap-3 mb-4">
            <span className={`inline-flex items-center text-[9px] font-mono uppercase tracking-widest border px-2 py-0.5 rounded-full ${badgeClasses(post.badge)}`}>
              {post.badge}
            </span>
            <span className="text-[10px] font-mono uppercase tracking-widest text-on-surface-variant/40">
              {post.category}
            </span>
            <span className="inline-flex items-center gap-1 text-[10px] font-mono text-on-surface-variant/40">
              <Clock className="w-3 h-3" /> {post.readMins} min read
            </span>
          </div>

          <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-on-background mb-4 leading-tight">
            {post.title}
          </h1>

          <p className="text-on-surface-variant/40 text-[11px] font-mono uppercase tracking-widest mb-6">
            Published {post.dateLabel}
          </p>

          <div className="text-on-surface-variant text-base leading-relaxed mb-8 border-l-2 border-[#3a4a40]/30 pl-4 italic">
            {post.summary}
          </div>

          {/* Body — full markdown article when written, else the short fallback */}
          {post.article ? (
            <div className="prose prose-invert max-w-none text-sm sm:text-base leading-relaxed space-y-6 text-on-surface">
              <Markdown>{post.article}</Markdown>
            </div>
          ) : (
            <div className="space-y-8">
              {post.body.map((section) => (
                <section key={section.h} className="space-y-3">
                  <h2 className="text-xl font-bold text-on-surface tracking-tight">
                    {section.h}
                  </h2>
                  <div className="space-y-3.5">
                    {section.p.map((para, i) => (
                      <p key={i} className="text-on-surface-variant text-sm sm:text-base leading-relaxed">
                        {para}
                      </p>
                    ))}
                  </div>
                </section>
              ))}
            </div>
          )}

          {/* Footer actions */}
          <div className="mt-10 pt-6 border-t border-[#3a4a40]/25 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <span className="text-[10px] font-mono text-on-surface-variant/40 uppercase tracking-widest">
              Published in build journal
            </span>
            <BlogShareButton item={post} />
          </div>

          {/* Prev / next */}
          <nav className="mt-10 grid grid-cols-1 sm:grid-cols-2 gap-4">
            {prev ? (
              <Link href={`/blog/${prev.slug}`} className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-4 hover:border-primary/30 transition-colors group">
                <span className="inline-flex items-center gap-1.5 text-[9px] font-mono uppercase tracking-widest text-on-surface-variant/40 mb-1.5">
                  <ArrowLeft className="w-3 h-3" /> Newer
                </span>
                <div className="font-bold text-on-surface text-sm group-hover:text-primary transition-colors">{prev.title}</div>
              </Link>
            ) : (
              <span />
            )}
            {next ? (
              <Link href={`/blog/${next.slug}`} className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-4 hover:border-primary/30 transition-colors group sm:text-right">
                <span className="inline-flex items-center gap-1.5 text-[9px] font-mono uppercase tracking-widest text-on-surface-variant/40 mb-1.5 sm:justify-end w-full">
                  Older <ArrowRight className="w-3 h-3" />
                </span>
                <div className="font-bold text-on-surface text-sm group-hover:text-primary transition-colors">{next.title}</div>
              </Link>
            ) : (
              <span />
            )}
          </nav>
        </article>
      </div>
    </PublicShell>
  )
}
