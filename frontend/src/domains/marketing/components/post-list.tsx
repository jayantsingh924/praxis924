/*
 * Praxis924 — the journal's post list with a topic filter. Takes PostCard props so the
 * article bodies stay on the server.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useState } from "react"
import Link from "next/link"
import { TOPICS, type PostCard, type Topic } from "../blog/types"

export function PostList({ posts }: { posts: PostCard[] }) {
  const [topic, setTopic] = useState<Topic | null>(null)
  const shown = topic ? posts.filter((p) => p.topic === topic) : posts

  return (
    <>
      <div role="group" aria-label="Filter by topic" className="flex flex-wrap gap-2 mb-4">
        {[null, ...TOPICS].map((t) => (
          <button
            key={t ?? "all"}
            onClick={() => setTopic(t)}
            aria-pressed={topic === t}
            className={`px-4 py-2 rounded-full text-sm font-medium border transition-colors ${
              topic === t
                ? "bg-primary text-on-primary border-primary"
                : "border-outline-variant text-on-surface-variant hover:text-on-surface hover:border-outline"
            }`}
          >
            {t ?? "All"}
          </button>
        ))}
      </div>

      <ul className="divide-y divide-outline-variant/40">
        {shown.map((post) => (
          <li key={post.slug}>
            <Link href={`/blog/${post.slug}`} className="group grid sm:grid-cols-[150px_1fr] gap-x-8 gap-y-2 py-7">
              <div className="text-sm text-on-surface-variant sm:pt-1">
                <time dateTime={post.date}>{post.dateLabel}</time>
                <span className="sm:block">
                  <span className="sm:hidden"> · </span>{post.topic}
                </span>
              </div>
              <div>
                <h2 className="text-xl font-bold tracking-tight text-on-surface group-hover:text-primary transition-colors text-balance">
                  {post.title}
                </h2>
                <p className="mt-2 text-base leading-relaxed text-on-surface-variant max-w-[62ch]">{post.summary}</p>
              </div>
            </Link>
          </li>
        ))}
      </ul>
    </>
  )
}
