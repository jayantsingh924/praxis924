/*
 * Praxis924 — admin: sticky side table-of-contents with scroll-spy.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect, useState } from "react"

export interface TocEntry {
  id: string
  label: string
}

export function LessonToc({ entries }: { entries: TocEntry[] }) {
  const [active, setActive] = useState<string | null>(entries[0]?.id ?? null)

  useEffect(() => {
    const observer = new IntersectionObserver(
      (obs) => {
        const visible = obs
          .filter((e) => e.isIntersecting)
          .sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top)
        if (visible[0]) setActive(visible[0].target.id)
      },
      { rootMargin: "-128px 0px -55% 0px", threshold: 0 },
    )
    entries.forEach((e) => {
      const el = document.getElementById(e.id)
      if (el) observer.observe(el)
    })
    return () => observer.disconnect()
  }, [entries])

  const jump = (id: string) => {
    document.getElementById(id)?.scrollIntoView({ behavior: "smooth", block: "start" })
    setActive(id)
  }

  if (entries.length === 0) return null

  return (
    <nav className="hidden lg:block sticky top-32 self-start">
      <p className="text-[10px] uppercase tracking-widest text-on-surface-variant mb-2 px-3">On this page</p>
      <ul className="space-y-0.5">
        {entries.map((e) => (
          <li key={e.id}>
            <button
              onClick={() => jump(e.id)}
              className={`w-full text-left text-sm px-3 py-1.5 rounded-lg border-l-2 transition-colors truncate ${
                active === e.id
                  ? "border-primary text-on-surface bg-primary/10 font-medium"
                  : "border-transparent text-on-surface-variant hover:text-on-surface hover:bg-[#233029]"
              }`}
            >
              {e.label}
            </button>
          </li>
        ))}
      </ul>
    </nav>
  )
}
