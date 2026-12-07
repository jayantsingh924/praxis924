/*
 * Praxis924 — canonical site identity, shared by every SEO surface.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * One source of truth for the public origin. metadataBase, canonical URLs,
 * robots.txt, the sitemap, and JSON-LD all read from here — a wrong origin in
 * any one of them silently breaks link previews or de-indexes the site, and
 * that class of bug is invisible in a local build.
 */

/**
 * The public origin, no trailing slash. Set NEXT_PUBLIC_SITE_URL in production —
 * it must match the domain certbot holds the TLS cert for. The localhost default
 * only makes dev builds work; shipping it would point every canonical URL and OG
 * image at a machine nobody else can reach.
 */
export const SITE_URL = (
  process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3000"
).replace(/\/+$/, "")

export const SITE_NAME = "Praxis924"

export const SITE_TAGLINE = "AI-Powered Skill Practice & Mock Interviews for Engineers"

export const SITE_DESCRIPTION =
  "Learn any technology with an AI-generated curriculum grounded in real docs, " +
  "practice with auto-graded exercises and line-level code feedback, and run mock " +
  "interviews scored like real debriefs. Free while we build it."

export const CONTACT_EMAIL = "jayantsingh924@gmail.com"

/** Absolute URL for a site-relative path — required by OG tags and JSON-LD, which reject relative URLs. */
export function absoluteUrl(path = "/"): string {
  return `${SITE_URL}${path.startsWith("/") ? path : `/${path}`}`
}
