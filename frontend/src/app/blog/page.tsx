/*
 * Praxis924 — Build journal (public). What we shipped, how it works, and what a reader can
 * reuse. Posts live in domains/marketing/blog/posts; see docs/features/build-journal.md.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import type { Metadata } from "next"
import { PublicShell } from "@/shared/layout/public-shell"
import { BLOG_POSTS, toCard } from "@/domains/marketing/blog"
import { PostList } from "@/domains/marketing/components/post-list"

export const metadata: Metadata = {
  title: "Build Journal",
  description:
    "How Praxis924's features work, why we built them that way, and what you can reuse in your own projects.",
  alternates: { canonical: "/blog" },
}

export default function BlogIndex() {
  return (
    <PublicShell>
      <div className="max-w-[880px] mx-auto">
        <header className="pb-10">
          <h1 className="font-bold tracking-tighter text-on-background text-4xl sm:text-5xl">The build journal</h1>
          <p className="mt-4 text-lg text-on-surface-variant max-w-[58ch] leading-relaxed">
            How each feature works, what went wrong on the way, and one idea you can use in your own project.
          </p>
        </header>
        <PostList posts={BLOG_POSTS.map(toCard)} />
      </div>
    </PublicShell>
  )
}
