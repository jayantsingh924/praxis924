/*
 * Praxis924 — a learn page that does not exist, or is not published yet.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import Link from "next/link"

export default function LearnNotFound() {
  return (
    <div className="max-w-3xl mx-auto py-16 text-center text-on-surface-variant">
      <h1 className="text-xl font-bold text-on-surface">Not found</h1>
      <p className="mt-2">This content may not be published yet.</p>
      <Link href="/learn" className="mt-6 inline-block text-primary hover:underline">Browse all lessons</Link>
    </div>
  )
}
