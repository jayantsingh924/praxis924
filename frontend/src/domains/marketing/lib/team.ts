/*
 * Praxis924 — who builds it.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * One source of truth, read by the landing page's Builders section, the /about
 * page and the Organization JSON-LD. Those three must agree: structured data
 * that names people the visible page doesn't is a manual-action risk, which is
 * the same reason the FAQ copy is a shared array (see _components/landing-faqs.ts).
 *
 * Emails are deliberately NOT listed per person. `CONTACT_EMAIL` in site.ts is
 * the one published address — putting personal inboxes on a public page hands
 * them to every scraper that crawls it.
 */

export type Builder = {
  name: string
  /** Rendered under the name. Identical for both on purpose — see BUILDERS. */
  role: string
  /** Two-letter monogram. There are no photographs to use, so initials are the avatar. */
  initials: string
}

/**
 * Both entries carry the SAME role string, and that is a deliberate claim rather
 * than an oversight: this is a two-person project where both people build the
 * product, so the page credits them as peers instead of inventing a split
 * ("frontend" vs "architecture") that the commit history would contradict — a
 * credit anyone can check is the only kind worth putting on a public page.
 *
 * If the division of work ever becomes real and stable, change it here; every
 * surface that names them reads this array.
 */
export const BUILDERS: ReadonlyArray<Builder> = [
  { name: "Prashant Rajan", role: "Product & engineering", initials: "PR" },
  { name: "Jayant Singh", role: "Product & engineering", initials: "JS" },
]
