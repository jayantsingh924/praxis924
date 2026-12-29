/*
 * Praxis924 — one build-journal post (public), with its Instagram share. Statically
 * generated per slug.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import Link from "next/link"
import type { Metadata } from "next"
import { notFound } from "next/navigation"
import { ArrowLeft, ArrowRight } from "lucide-react"
import { PublicShell } from "@/shared/layout/public-shell"
import { Markdown } from "@/shared/ui/markdown/markdown"
import { SITE_NAME, absoluteUrl } from "@/shared/lib/site"
import { SharePost } from "@/domains/marketing/components/share-post"
import { BLOG_POSTS, adjacentPosts, getPost, toCard } from "@/domains/marketing/blog"
import { buildCaption, slideUrls } from "@/domains/marketing/share/carousel"

export const dynamicParams = false

export function generateStaticParams() {
  return BLOG_POSTS.map((p) => ({ slug: p.slug }))
}

type Params = { params: Promise<{ slug: string }> }

export async function generateMetadata({ params }: Params): Promise<Metadata> {
  const post = getPost((await params).slug)
  if (!post) return { title: "Not found" }
  const url = `/blog/${post.slug}`
  return {
    title: post.title,
    description: post.summary,
    alternates: { canonical: url },
    openGraph: { type: "article", title: post.title, description: post.summary, url, publishedTime: post.date },
    twitter: { card: "summary_large_image", title: post.title, description: post.summary },
  }
}

export default async function BlogPostPage({ params }: Params) {
  const post = getPost((await params).slug)
  if (!post) notFound()

  const { dateLabel, readMins } = toCard(post)
  const { newer, older } = adjacentPosts(post.slug)
  const flow = post.slides.find((s) => s.kind === "flow")
  const jsonLd = {
    "@context": "https://schema.org",
    "@type": "BlogPosting",
    headline: post.title,
    description: post.summary,
    datePublished: post.date,
    url: absoluteUrl(`/blog/${post.slug}`),
    image: absoluteUrl(`/blog/${post.slug}/opengraph-image`),
    author: { "@type": "Organization", name: SITE_NAME },
  }

  return (
    <PublicShell>
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }} />
      <article className="max-w-[720px] mx-auto">
        <Link
          href="/blog"
          className="inline-flex items-center gap-1.5 text-sm font-medium text-on-surface-variant hover:text-primary transition-colors mb-8"
        >
          <ArrowLeft className="w-4 h-4" /> Build journal
        </Link>

        <header className="mb-8">
          <h1 className="text-3xl sm:text-4xl font-bold tracking-tight text-on-background leading-tight text-balance">
            {post.title}
          </h1>
          <p className="mt-4 text-lg text-on-surface-variant leading-relaxed">{post.summary}</p>
          <p className="mt-4 text-sm text-on-surface-variant">
            <time dateTime={post.date}>{dateLabel}</time> · {post.topic} · {readMins} min read
          </p>
        </header>

        {flow && (
          <section className="mb-10 rounded-2xl border border-outline-variant/40 bg-surface-container-low p-5 sm:p-6">
            <h2 className="font-bold text-on-surface mb-4">{flow.title}</h2>
            <ol className="border-l-2 border-primary/50 space-y-4">
              {flow.nodes.map((n) => (
                <li key={n.title} className="pl-5">
                  <span className="font-medium text-on-surface">{n.title}</span>
                  <span className="block text-sm text-on-surface-variant">{n.note}</span>
                </li>
              ))}
            </ol>
          </section>
        )}

        <div className="text-base leading-relaxed text-on-surface">
          {/* explainable off: that button calls an endpoint which needs a signed-in learner. */}
          <Markdown explainable={false}>{post.article.trim()}</Markdown>
        </div>

        <aside className="mt-10 rounded-2xl bg-primary text-on-primary p-6">
          <h2 className="font-bold">Use this in your own work</h2>
          <p className="mt-2 text-lg leading-relaxed">{post.takeaway}</p>
        </aside>

        <div className="mt-8 flex flex-col sm:flex-row gap-3">
          <SharePost slug={post.slug} title={post.title} slides={slideUrls(post)} caption={buildCaption(post)} />
          {post.tryIt && (
            <Link
              href={post.tryIt.href}
              className="inline-flex items-center justify-center gap-2 px-5 py-3 rounded-xl font-bold text-sm border border-outline-variant text-on-surface hover:bg-surface-container-high transition-colors"
            >
              {post.tryIt.label} <ArrowRight className="w-4 h-4" />
            </Link>
          )}
        </div>

        <nav aria-label="More posts" className="mt-12 pt-8 border-t border-outline-variant/40 grid sm:grid-cols-2 gap-6">
          {newer ? (
            <Link href={`/blog/${newer.slug}`} className="group">
              <span className="text-sm text-on-surface-variant">Newer</span>
              <span className="block mt-1 font-bold text-on-surface group-hover:text-primary transition-colors">{newer.title}</span>
            </Link>
          ) : <span className="hidden sm:block" />}
          {older && (
            <Link href={`/blog/${older.slug}`} className="group sm:text-right">
              <span className="text-sm text-on-surface-variant">Older</span>
              <span className="block mt-1 font-bold text-on-surface group-hover:text-primary transition-colors">{older.title}</span>
            </Link>
          )}
        </nav>
      </article>
    </PublicShell>
  )
}
