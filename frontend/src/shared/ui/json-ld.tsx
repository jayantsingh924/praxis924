/*
 * Praxis924 — structured data for search engines, safe for content we did not write by hand.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
export function JsonLd({ data }: { data: object }) {
  // Escaping "<" keeps a "</script>" inside a lesson title from closing the tag.
  return (
    <script
      type="application/ld+json"
      dangerouslySetInnerHTML={{ __html: JSON.stringify(data).replace(/</g, "\\u003c") }}
    />
  )
}
