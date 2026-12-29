/*
 * Praxis924 — /blog/<slug>/slides/<n>.png: one carousel slide, rendered at build time.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import { notFound } from "next/navigation"
import { BLOG_POSTS, getPost } from "@/domains/marketing/blog"
import { carouselSlides } from "@/domains/marketing/share/carousel"
import { renderSlide } from "@/domains/marketing/share/slide-image"

// Every slide is known at build time. Unknown paths 404 instead of rendering on demand,
// so nobody can make the server draw images in a loop.
export const dynamic = "force-static"
export const dynamicParams = false

export function generateStaticParams() {
  return BLOG_POSTS.flatMap((post) =>
    carouselSlides(post).map((_, i) => ({ slug: post.slug, file: `${i + 1}.png` })),
  )
}

export async function GET(_req: Request, { params }: { params: Promise<{ slug: string; file: string }> }) {
  const { slug, file } = await params
  const post = getPost(slug)
  const index = Number.parseInt(file, 10) - 1
  if (!post || !carouselSlides(post)[index]) notFound()
  return renderSlide(post, index)
}
