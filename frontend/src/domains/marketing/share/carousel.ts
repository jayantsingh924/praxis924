/*
 * Praxis924 — turns a journal post into an Instagram carousel: which slides, in what
 * order, and the caption to paste. Pure data; slide-image.tsx draws it.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import type { BlogPost, Slide } from "../blog/types"

/** Instagram portrait (4:5), the tallest format the feed shows without cropping. */
export const SLIDE_SIZE = { width: 1080, height: 1350 }

/** Printed on images and captions, so it is always the public domain, even in a local build. */
export const PUBLIC_HOST = "praxis924.com"

export type CarouselSlide = { kind: "cover" } | Slide | { kind: "takeaway" } | { kind: "end" }

export function carouselSlides(post: BlogPost): CarouselSlide[] {
  return [{ kind: "cover" }, ...post.slides, { kind: "takeaway" }, { kind: "end" }]
}

/** Same-origin URLs of the slide PNGs, in posting order. */
export function slideUrls(post: BlogPost): string[] {
  return carouselSlides(post).map((_, i) => `/blog/${post.slug}/slides/${i + 1}.png`)
}

export function buildCaption(post: BlogPost): string {
  return [
    post.caption,
    `Full story: ${PUBLIC_HOST}/blog/${post.slug}`,
    ["praxis924", ...post.tags].map((t) => `#${t}`).join(" "),
  ].join("\n\n")
}
