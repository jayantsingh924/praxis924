/*
 * Praxis924 — Landing-page teaser for the build journal: the latest posts, linking to /blog.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Posts arrive as props from the server page. This renders inside the landing page's client
 * bundle, so importing the journal here would ship every article to every visitor.
 */
import Link from "next/link"
import { ArrowRight } from "lucide-react"
import type { PostCard } from "../blog/types"

export function BlogPreview({ posts }: { posts: PostCard[] }) {
  return (
    // No section background — see the note on the curriculum section in
    // landing-page.tsx. One continuous page surface, no alternating bands.
    <section id="blog" className="py-16 sm:py-24 fade-in-up">
      <div className="max-w-[1280px] mx-auto px-4 sm:px-6">
        <div className="max-w-2xl mb-10 sm:mb-12">
          <h2 className="text-3xl sm:text-4xl font-bold text-on-surface mb-4 tracking-tight">
            See how it&apos;s built
          </h2>
          <p className="text-on-surface-variant text-base leading-relaxed">
            We write up each feature: how it works, what went wrong, and one idea you can use in
            your own project.
          </p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {posts.map((post) => (
            <Link
              key={post.slug}
              href={`/blog/${post.slug}`}
              className="group glass-card rounded-2xl p-6 flex flex-col gap-3 hover:border-primary/30 transition-colors"
            >
              <p className="text-sm text-on-surface-variant">
                <time dateTime={post.date}>{post.dateLabel}</time> · {post.topic}
              </p>
              <h3 className="text-lg font-bold text-on-surface group-hover:text-primary transition-colors text-balance">
                {post.title}
              </h3>
              <p className="text-on-surface-variant text-sm leading-relaxed">{post.summary}</p>
            </Link>
          ))}
        </div>

        <Link
          href="/blog"
          className="inline-flex items-center gap-2 mt-10 font-bold text-primary hover:underline underline-offset-4"
        >
          Read the build journal <ArrowRight className="w-4 h-4" />
        </Link>
      </div>
    </section>
  )
}
