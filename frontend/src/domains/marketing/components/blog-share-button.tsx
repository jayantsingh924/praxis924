/*
 * Praxis924 — Client "Share on Instagram" trigger for a blog post detail page.
 * Owns the modal open-state; the carousel itself lives in showcase-share.tsx.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useState } from "react"
import { Instagram } from "lucide-react"
import type { ShareItem } from "../data/blog-posts"
import { ShowcaseShare } from "./showcase-share"

export function BlogShareButton({ item }: { item: ShareItem }) {
  const [open, setOpen] = useState(false)
  return (
    <>
      <button
        onClick={() => setOpen(true)}
        className="inline-flex items-center justify-center gap-2 px-5 py-3 rounded-xl font-bold text-sm bg-primary-container text-on-primary-container hover:bg-primary transition-all active:scale-[0.98]"
      >
        <Instagram className="w-4 h-4" />
        Share on Instagram
      </button>
      {open && <ShowcaseShare item={item} onClose={() => setOpen(false)} />}
    </>
  )
}
