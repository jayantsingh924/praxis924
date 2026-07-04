/*
 * Praxis924 — learner: frameworks under a technology.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
"use client"

import { useEffect, useState } from "react"
import { useParams, useRouter } from "next/navigation"
import Link from "next/link"
import { ArrowLeft, ChevronRight, Library, Loader2 } from "lucide-react"
import { contentService } from "../../../../../services/content-service"
import type { Framework } from "../../../../../services/admin-service"
import { extractError } from "../../../../../services/admin-service"

export default function LearnFrameworksPage() {
  const router = useRouter()
  const params = useParams()
  const techSlug = params.techSlug as string
  const [items, setItems] = useState<Framework[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    contentService
      .listFrameworks(techSlug)
      .then(setItems)
      .catch((e) => setError(extractError(e, "Failed to load")))
      .finally(() => setLoading(false))
  }, [techSlug])

  return (
    <div className="space-y-6">
      <Link href="/learn" className="inline-flex items-center gap-1 text-sm text-on-surface-variant hover:text-on-surface">
        <ArrowLeft className="w-4 h-4" /> All technologies
      </Link>
      <h1 className="text-2xl font-bold text-on-surface capitalize">{techSlug.replace(/-/g, " ")}</h1>

      {error && <div className="rounded-lg bg-red-500/10 border border-red-500/20 p-3 text-sm text-red-400">{error}</div>}

      {loading ? (
        <div className="flex justify-center py-16"><Loader2 className="w-6 h-6 animate-spin text-primary" /></div>
      ) : items.length === 0 ? (
        <div className="text-center py-16 text-on-surface-variant">
          <Library className="w-10 h-10 mx-auto mb-3 opacity-50" />
          No frameworks available here yet.
        </div>
      ) : (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {items.map((f) => (
            <button
              key={f.id}
              onClick={() => router.push(`/learn/frameworks/${f.id}`)}
              className="text-left bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-5 hover:border-primary/40 hover:bg-[#1d2a23] transition-all group"
            >
              <div className="flex items-center justify-between">
                <h3 className="font-bold text-on-surface">{f.name}</h3>
                <ChevronRight className="w-4 h-4 text-on-surface-variant group-hover:text-primary transition-colors" />
              </div>
              <p className="text-xs text-on-surface-variant mt-1 line-clamp-2">{f.description || "Explore lessons"}</p>
            </button>
          ))}
        </div>
      )}
    </div>
  )
}
