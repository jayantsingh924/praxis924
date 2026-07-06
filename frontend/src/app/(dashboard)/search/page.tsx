/*
 * Praxis924 — lesson search page.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
"use client"

import { Suspense, useState, useEffect, useRef } from "react"
import { useRouter, useSearchParams } from "next/navigation"
import { Search, Loader2, BookOpen, ChevronRight, AlertCircle } from "lucide-react"
import { contentService } from "../../../services/content-service"
import type { ContentSummary } from "../../../services/admin-service"

const LEVEL_COLORS: Record<string, string> = {
  basic: "bg-emerald-500/10 text-emerald-300",
  intermediate: "bg-amber-500/10 text-amber-300",
  advanced: "bg-red-500/10 text-red-300",
}

function SearchContent() {
  const router = useRouter()
  const params = useSearchParams()
  const [query, setQuery] = useState(params.get("q") || "")
  const [results, setResults] = useState<ContentSummary[]>([])
  const [loading, setLoading] = useState(false)
  const [searched, setSearched] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const searchSeqRef = useRef(0)

  // A pending debounce firing after navigation would router.replace the user
  // back to /search, destroying where they just went.
  useEffect(() => () => {
    if (debounceRef.current) clearTimeout(debounceRef.current)
  }, [])

  const runSearch = (q: string) => {
    if (q.trim().length < 2) {
      setResults([])
      setSearched(false)
      return
    }
    // Sequence guard: a slow older query resolving after a newer one must not
    // overwrite the newer results.
    const seq = ++searchSeqRef.current
    setLoading(true)
    setError(null)
    contentService
      .search(q.trim())
      .then((r) => {
        if (seq !== searchSeqRef.current) return
        setResults(r); setSearched(true)
      })
      .catch(() => { if (seq === searchSeqRef.current) setError("Search failed. Please try again.") })
      .finally(() => { if (seq === searchSeqRef.current) setLoading(false) })
  }

  useEffect(() => {
    const q = params.get("q") || ""
    setQuery(q)
    if (q) runSearch(q)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [params])

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const val = e.target.value
    setQuery(val)
    if (debounceRef.current) clearTimeout(debounceRef.current)
    debounceRef.current = setTimeout(() => {
      router.replace(`/search?q=${encodeURIComponent(val)}`, { scroll: false })
    }, 400)
  }

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    router.replace(`/search?q=${encodeURIComponent(query)}`, { scroll: false })
  }

  return (
    <div className="space-y-6 max-w-3xl mx-auto">
      <div>
        <h1 className="text-2xl font-bold text-on-surface">Search Lessons</h1>
        <p className="text-on-surface-variant text-sm mt-1">
          Find lessons by title, topic, or concept — semantic + keyword search.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="relative">
        <Search className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-on-surface-variant pointer-events-none" />
        <input
          autoFocus
          value={query}
          onChange={handleChange}
          placeholder="e.g. Python decorators, async/await, list comprehension…"
          className="w-full bg-[#18221d] border border-[#3a4a40]/30 rounded-xl pl-12 pr-4 py-3.5 text-on-surface placeholder:text-on-surface-variant focus:outline-none focus:border-primary/60 focus:ring-1 focus:ring-primary/30 transition-colors"
        />
        {loading && (
          <Loader2 className="absolute right-4 top-1/2 -translate-y-1/2 w-5 h-5 animate-spin text-primary" />
        )}
      </form>

      {error && (
        <div className="flex items-center gap-2 rounded-lg bg-red-500/10 border border-red-500/20 p-3 text-sm text-red-400">
          <AlertCircle className="w-4 h-4 shrink-0" /> {error}
        </div>
      )}

      {searched && !loading && (
        <p className="text-xs text-on-surface-variant">
          {results.length === 0
            ? `No results for "${query}"`
            : `${results.length} lesson${results.length !== 1 ? "s" : ""} found`}
        </p>
      )}

      {results.length > 0 && (
        <div className="space-y-2">
          {results.map((lesson) => (
            <button
              key={lesson.id}
              onClick={() => router.push(`/learn/lessons/${lesson.id}`)}
              className="w-full text-left bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-4 hover:border-primary/40 hover:bg-[#1d2a23] transition-all group flex items-center justify-between gap-4"
            >
              <div className="flex items-start gap-3 min-w-0">
                <BookOpen className="w-5 h-5 text-primary shrink-0 mt-0.5" />
                <div className="min-w-0">
                  <h3 className="font-bold text-on-surface truncate">{lesson.title}</h3>
                  {lesson.topic && (
                    <p className="text-xs text-on-surface-variant mt-0.5 truncate">{lesson.topic}</p>
                  )}
                  {lesson.summary && (
                    <p className="text-xs text-on-surface-variant mt-1 line-clamp-2">{lesson.summary}</p>
                  )}
                </div>
              </div>
              <div className="flex items-center gap-2 shrink-0">
                <span className={`text-[10px] font-bold px-2 py-0.5 rounded capitalize ${LEVEL_COLORS[lesson.level] || "bg-primary/10 text-primary"}`}>
                  {lesson.level}
                </span>
                <ChevronRight className="w-4 h-4 text-on-surface-variant group-hover:text-primary transition-colors" />
              </div>
            </button>
          ))}
        </div>
      )}

      {!searched && !loading && (
        <div className="text-center py-16 text-on-surface-variant">
          <Search className="w-12 h-12 mx-auto mb-4 opacity-30" />
          <p className="text-sm">Start typing to search across all published lessons.</p>
        </div>
      )}
    </div>
  )
}

export default function SearchPage() {
  return (
    <Suspense fallback={<div className="flex justify-center py-16"><div className="w-6 h-6 animate-spin border-2 border-primary border-t-transparent rounded-full" /></div>}>
      <SearchContent />
    </Suspense>
  )
}
