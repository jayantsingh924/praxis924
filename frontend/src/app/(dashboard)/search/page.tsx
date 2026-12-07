/*
 * Praxis924 — lesson search page.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { Suspense, useState, useEffect, useRef } from "react"
import { useRouter, useSearchParams } from "next/navigation"
import { Search, Loader2, BookOpen, ChevronRight, AlertCircle, ArrowLeft, Home } from "lucide-react"
import { contentService } from "@/domains/curriculum/api/content-service"
import { useUIStore } from "@/shared/store/use-ui-store"
import type { SearchResult } from "@/domains/curriculum/api/content-service"

const LEVEL_COLORS: Record<string, string> = {
  basic: "bg-emerald-500/10 text-emerald-300",
  intermediate: "bg-amber-500/10 text-amber-300",
  advanced: "bg-red-500/10 text-red-300",
}

function SearchContent() {
  const router = useRouter()
  const params = useSearchParams()
  const [query, setQuery] = useState(params.get("q") || "")
  const [results, setResults] = useState<SearchResult[]>([])
  const [loading, setLoading] = useState(false)
  const [searched, setSearched] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const searchSeqRef = useRef(0)
  const inputRef = useRef<HTMLInputElement>(null)
  const setMobileImmersive = useUIStore((s) => s.setMobileImmersive)

  // Instagram-style search mode: while you're searching, the query owns the
  // phone screen — the bottom nav hides so it isn't sitting under the results
  // (and under the keyboard), and the back arrow beside the field is the way
  // out. Entered by focusing the field (the input autoFocuses, so arriving here
  // counts) and left ONLY via that arrow — not on blur, or scrolling the
  // results would blur the field and make the nav flicker back in.
  const [searchMode, setSearchMode] = useState(false)
  useEffect(() => {
    setMobileImmersive(searchMode)
    return () => setMobileImmersive(false)
  }, [searchMode, setMobileImmersive])

  const exitSearchMode = () => {
    setSearchMode(false)
    inputRef.current?.blur()
  }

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
      {/* The title is a luxury on a phone in search mode — the field and the
          results are what matter once the keyboard is up. Desktop keeps it. */}
      <div className={searchMode ? "hidden md:block" : ""}>
        <h1 className="text-2xl font-bold text-on-surface">Search Lessons</h1>
        <p className="text-on-surface-variant text-sm mt-1">
          Find lessons by title, topic, or concept — semantic + keyword search.
        </p>
      </div>

      <div className="flex items-center gap-2">
        {searchMode && (
          <button
            type="button"
            onClick={exitSearchMode}
            aria-label="Exit search"
            className="md:hidden shrink-0 p-1 -ml-1 text-on-surface-variant hover:text-on-surface"
          >
            <ArrowLeft className="w-5 h-5" />
          </button>
        )}
        <form onSubmit={handleSubmit} className="relative flex-1 min-w-0">
          <Search className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-on-surface-variant pointer-events-none" />
          <input
            ref={inputRef}
            autoFocus
            value={query}
            onChange={handleChange}
            onFocus={() => setSearchMode(true)}
            placeholder="e.g. Python decorators, async/await, list comprehension…"
            className="w-full bg-[#18221d] border border-[#3a4a40]/30 rounded-xl pl-12 pr-4 py-3.5 text-on-surface placeholder:text-on-surface-variant focus:outline-none focus:border-primary/60 focus:ring-1 focus:ring-primary/30 transition-colors"
          />
          {loading && (
            <Loader2 className="absolute right-4 top-1/2 -translate-y-1/2 w-5 h-5 animate-spin text-primary" />
          )}
        </form>
      </div>

      {error && (
        <div className="flex items-center gap-2 rounded-lg bg-red-500/10 border border-red-500/20 p-3 text-sm text-red-400">
          <AlertCircle className="w-4 h-4 shrink-0" /> {error}
        </div>
      )}

      {/* The no-results case is handled by the empty state below, which also
          offers a way out — saying "no results" in both places just repeats. */}
      {searched && !loading && results.length > 0 && (
        <p className="text-xs text-on-surface-variant">
          {results.length} lesson{results.length !== 1 ? "s" : ""} found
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
                  {/* Ancestry breadcrumb — server-provided (learner-projection.md): the learner
                      sees WHICH path a look-alike result belongs to. */}
                  {lesson.breadcrumb && lesson.breadcrumb.length > 0 && (
                    <p className="text-[11px] text-primary/80 truncate mb-0.5">
                      {lesson.breadcrumb.map((b) => b.name).join(" ▸ ")}
                    </p>
                  )}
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

      {/* Nothing searched yet — this is a dead end otherwise: in search mode the
          bottom nav is hidden, so without these there's no way onward except the
          back arrow. Also covers the "searched but no results" case. */}
      {!loading && results.length === 0 && (
        <div className="text-center py-12 text-on-surface-variant">
          <Search className="w-12 h-12 mx-auto mb-4 opacity-30" />
          <p className="text-sm">
            {searched
              ? "Nothing matched. Try a different word, or head somewhere else."
              : "Start typing to search across all published lessons."}
          </p>
          <div className="mt-6 flex items-center justify-center gap-2 flex-wrap">
            <button
              onClick={() => router.push("/dashboard")}
              className="inline-flex items-center gap-1.5 text-sm font-semibold px-4 py-2.5 rounded-xl border border-[#3a4a40]/30 text-on-surface hover:border-primary/40 hover:bg-[#1d2a23] transition-colors"
            >
              <Home className="w-4 h-4" /> Home
            </button>
            <button
              onClick={() => router.push("/learn")}
              className="inline-flex items-center gap-1.5 text-sm font-semibold px-4 py-2.5 rounded-xl border border-[#3a4a40]/30 text-on-surface hover:border-primary/40 hover:bg-[#1d2a23] transition-colors"
            >
              <BookOpen className="w-4 h-4" /> Browse lessons
            </button>
          </div>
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
