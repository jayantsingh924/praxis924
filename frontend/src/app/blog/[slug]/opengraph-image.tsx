/*
 * Praxis924 — the link-preview card for one journal post.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import { notFound } from "next/navigation"
import { getPost } from "@/domains/marketing/blog"
import { renderLinkCard } from "@/domains/marketing/share/slide-image"

export const alt = "Praxis924 build journal"
export const size = { width: 1200, height: 630 }
export const contentType = "image/png"

export default async function Image({ params }: { params: Promise<{ slug: string }> }) {
  const post = getPost((await params).slug)
  if (!post) notFound()
  return renderLinkCard(post)
}
