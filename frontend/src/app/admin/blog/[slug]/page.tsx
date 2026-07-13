/*
 * Praxis924 — Build-journal post detail (public). Renders one feature/chapter's
 * full story with a "Share on Instagram" button. Statically generated per slug.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
import Link from "next/link"
import type { Metadata } from "next"
import { notFound } from "next/navigation"
import { ArrowLeft, ArrowRight, Clock } from "lucide-react"
import { PublicNav } from "../../../../components/public-nav"
import { BlogShareButton } from "../../../../components/blog-share-button"
import { Markdown } from "../../../../components/markdown"
import { BLOG_POSTS, getPost, adjacentPosts } from "../../../../data/blog-posts"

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
    <div className="min-h-screen flex flex-col bg-[#0f1714] text-[#eaf2ed]">
      <PublicNav active="blog" />

      <main className="flex-grow">
        <article className="max-w-[760px] mx-auto px-6 py-14">
          <Link
            href="/blog"
            className="inline-flex items-center gap-1.5 text-sm font-medium text-on-surface-variant hover:text-primary transition-colors mb-8"
          >
            <ArrowLeft className="w-4 h-4" /> Build journal
          </Link>

          {/* Post header */}
          <div className="flex flex-wrap items-center gap-3 mb-5">
            <span className={`inline-flex items-center text-[9px] font-['JetBrains_Mono'] uppercase tracking-widest border px-2 py-0.5 rounded-full ${badgeClasses(post.badge)}`}>
              {post.badge}
            </span>
            <span className="text-[11px] font-['JetBrains_Mono'] uppercase tracking-widest text-on-surface-variant/40">
              {post.category}
            </span>
            <span className="text-[11px] font-['JetBrains_Mono'] uppercase tracking-widest text-on-surface-variant/40">
              {post.dateLabel}
            </span>
            <span className="inline-flex items-center gap-1 text-[11px] font-['JetBrains_Mono'] text-on-surface-variant/40">
              <Clock className="w-3 h-3" /> {post.readMins} min read
            </span>
          </div>

          <h1 className="font-['Geist'] font-bold tracking-tight text-on-background mb-5" style={{ fontSize: "clamp(30px, 4.5vw, 44px)", lineHeight: 1.08 }}>
            {post.title}
          </h1>
          <p className="text-on-surface-variant text-xl leading-relaxed mb-8">{post.summary}</p>

          {/* Share — up top, so a reader who's already sold can act immediately */}
          <div className="flex items-center gap-4 pb-8 mb-10 border-b border-outline-variant/10">
            <BlogShareButton item={post} />
            <span className="text-xs text-on-surface-variant/50">
              Turn this into an Instagram carousel in one click.
            </span>
          </div>

          {/* Body — full markdown article when written, else the short fallback */}
          {post.article ? (
            <div className="blog-article text-[17px]">
              <Markdown explainable={false}>{post.article}</Markdown>
            </div>
          ) : (
            <div className="space-y-10">
              {post.body.map((section) => (
                <section key={section.h}>
                  <h2 className="font-['Geist'] text-2xl font-bold text-on-surface mb-4 tracking-tight">
                    {section.h}
                  </h2>
                  <div className="space-y-4">
                    {section.p.map((para, i) => (
                      <p key={i} className="text-on-surface-variant text-base leading-relaxed">
                        {para}
                      </p>
                    ))}
                  </div>
                </section>
              ))}
            </div>
          )}

          {/* Key points recap */}
          {post.points.length > 0 && (
            <div className="mt-12 glass-card rounded-2xl p-6">
              <h3 className="font-['JetBrains_Mono'] text-[10px] uppercase tracking-[0.2em] text-primary mb-4">
                In short
              </h3>
              <ul className="space-y-3">
                {post.points.map((pt, i) => (
                  <li key={i} className="flex items-start gap-3 text-sm text-on-surface-variant">
                    <span className="mt-1.5 w-1.5 h-1.5 rounded-full bg-primary flex-shrink-0" />
                    {pt}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Share again — after reading */}
          <div className="mt-12 flex flex-col sm:flex-row items-start sm:items-center gap-4 p-6 glass-card rounded-2xl border-primary/20">
            <div className="flex-grow">
              <h3 className="font-['Geist'] font-bold text-on-surface mb-1">Liked this one?</h3>
              <p className="text-sm text-on-surface-variant">Share it as a ready-made Instagram post.</p>
            </div>
            <BlogShareButton item={post} />
          </div>

          {/* Prev / next */}
          <nav className="mt-12 grid grid-cols-1 sm:grid-cols-2 gap-4">
            {prev ? (
              <Link href={`/blog/${prev.slug}`} className="glass-card rounded-xl p-5 hover:border-primary/30 transition-colors group">
                <span className="inline-flex items-center gap-1.5 text-[10px] font-['JetBrains_Mono'] uppercase tracking-widest text-on-surface-variant/40 mb-2">
                  <ArrowLeft className="w-3 h-3" /> Newer
                </span>
                <div className="font-['Geist'] font-bold text-on-surface text-sm group-hover:text-primary transition-colors">{prev.title}</div>
              </Link>
            ) : (
              <span />
            )}
            {next ? (
              <Link href={`/blog/${next.slug}`} className="glass-card rounded-xl p-5 hover:border-primary/30 transition-colors group sm:text-right">
                <span className="inline-flex items-center gap-1.5 text-[10px] font-['JetBrains_Mono'] uppercase tracking-widest text-on-surface-variant/40 mb-2 sm:justify-end w-full">
                  Older <ArrowRight className="w-3 h-3" />
                </span>
                <div className="font-['Geist'] font-bold text-on-surface text-sm group-hover:text-primary transition-colors">{next.title}</div>
              </Link>
            ) : (
              <span />
            )}
          </nav>
        </article>
      </main>

      <footer className="border-t border-outline-variant/10 bg-surface-container-lowest/50">
        <div className="max-w-[760px] mx-auto px-6 py-10 flex flex-col sm:flex-row items-center justify-between gap-4">
          <p className="text-[11px] font-['JetBrains_Mono'] text-on-surface-variant/40 uppercase tracking-widest">
            © 2026 Praxis924 · Built in the open
          </p>
          <Link href="/blog" className="text-sm font-medium text-on-surface-variant hover:text-primary transition-colors">
            ← All posts
          </Link>
        </div>
      </footer>
    </div>
  )
}
