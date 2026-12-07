/*
 * Praxis924 — admin: all lessons, flat and filterable.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * This route did not exist, and the admin dashboard's Generation Queue linked
 * straight at it ("View all →") — so that link 404'd.
 *
 * It fills a real gap rather than duplicating /admin: that page is the Content
 * Library ROOT and browses by Technology → Domain → Framework, which means a
 * question like "what failed to generate anywhere on the platform?" could not be
 * asked at all. This is the flat inventory, with the generation states as tabs.
 */
"use client"

import { useCallback, useEffect, useState } from "react"
import Link from "next/link"
import {
  AlertCircle, CheckCircle2, ChevronRight, Clock, FileText, Loader2, RotateCw, Search,
} from "lucide-react"
import { adminService } from "@/domains/curriculum/api/admin-service"
import { ContentListItem, ContentStatus, GenerationStatus } from "@/domains/curriculum/types"
import { extractError } from "@/shared/api/errors"
import { parseUtc } from "@/shared/lib/date"

const PAGE_SIZE = 50

/** Tab wording is LESSON state, not run state: "Completed" next to the dashboard's
 *  "Completed 88 / 119 runs" made two different denominators look like one number, so
 *  these say "AI Generated" / "AI Failed". */
const TABS: { key: GenerationStatus | "all"; label: string; icon?: React.ReactNode }[] = [
  { key: "all", label: "All" },
  { key: "pending", label: "Queued", icon: <Clock className="w-3.5 h-3.5" /> },
  { key: "generating", label: "Generating", icon: <RotateCw className="w-3.5 h-3.5" /> },
  { key: "generated", label: "AI Generated", icon: <CheckCircle2 className="w-3.5 h-3.5" /> },
  { key: "failed", label: "AI Failed", icon: <AlertCircle className="w-3.5 h-3.5" /> },
]

export default function AdminContentListPage() {
  // Deep-linkable: the dashboard's "N lessons need attention" links here with
  // ?generation_status=failed. Read from window rather than useSearchParams — this is a
  // client page, and useSearchParams would demand a Suspense boundary around it.
  const [tab, setTab] = useState<GenerationStatus | "all">(() => {
    if (typeof window === "undefined") return "all"
    const v = new URLSearchParams(window.location.search).get("generation_status")
    return TABS.some((t) => t.key === v) ? (v as GenerationStatus) : "all"
  })
  const [published, setPublished] = useState<ContentStatus | "all">(() => {
    if (typeof window === "undefined") return "all"
    const v = new URLSearchParams(window.location.search).get("status")
    return v === "published" || v === "draft" ? (v as ContentStatus) : "all"
  })
  const [q, setQ] = useState("")
  const [items, setItems] = useState<ContentListItem[]>([])
  const [total, setTotal] = useState(0)
  const [counts, setCounts] = useState<Record<string, number>>({})
  const [page, setPage] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const res = await adminService.listAllContent({
        q: q.trim() || undefined,
        generation_status: tab === "all" ? undefined : tab,
        status: published === "all" ? undefined : published,
        limit: PAGE_SIZE,
        offset: page * PAGE_SIZE,
      })
      setItems(res.items)
      setTotal(res.total)
      setCounts(res.counts_by_generation_status || {})
      setError(null)
    } catch (err) {
      setError(extractError(err, "Failed to load content"))
    } finally {
      setLoading(false)
    }
  }, [q, tab, published, page])

  // Debounced so typing in the search box does not fire a request per keystroke.
  useEffect(() => {
    const t = setTimeout(load, 250)
    return () => clearTimeout(t)
  }, [load])

  const pages = Math.ceil(total / PAGE_SIZE)
  // Any filter change must reset to page 0, or you land on an out-of-range offset
  // and see an empty list that looks like "no results".
  const pick = (fn: () => void) => { fn(); setPage(0) }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-on-surface">All lessons</h1>
          <p className="text-on-surface-variant text-sm mt-1">
            Every lesson across every learning path — filter by generation state.
          </p>
        </div>
        <Link
          href="/admin"
          className="text-sm text-on-surface-variant hover:text-on-surface transition-colors shrink-0"
        >
          Browse by technology →
        </Link>
      </div>

      {/* Filters. One row, wrapping — a dense toolbar must never force a phone to
          scroll sideways. */}
      <div className="flex flex-wrap items-center gap-2">
        {TABS.map((t) => {
          const on = tab === t.key
          const n = t.key === "all"
            ? Object.values(counts).reduce((a, b) => a + b, 0)
            : counts[t.key] ?? 0
          return (
            <button
              key={t.key}
              type="button"
              onClick={() => pick(() => setTab(t.key))}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-bold border transition-colors ${
                on
                  ? "border-primary/40 bg-primary/10 text-primary"
                  : "border-[#3a4a40]/30 text-on-surface-variant hover:text-on-surface hover:border-[#3a4a40]/60"
              }`}
            >
              {t.icon}
              {t.label}
              <span className={on ? "text-primary/70" : "text-on-surface-variant/50"}>{n}</span>
            </button>
          )
        })}

        <span className="w-px h-5 bg-[#3a4a40]/40 mx-1 hidden sm:block" />

        <select
          value={published}
          onChange={(e) => pick(() => setPublished(e.target.value as ContentStatus | "all"))}
          className="bg-[#18221d] border border-[#3a4a40]/30 rounded-lg px-2.5 py-1.5 text-xs text-on-surface"
        >
          <option value="all">Any visibility</option>
          <option value="published">Published</option>
          <option value="draft">Draft</option>
        </select>

        <div className="relative flex-1 min-w-[180px]">
          <Search className="w-3.5 h-3.5 text-on-surface-variant absolute left-2.5 top-1/2 -translate-y-1/2" />
          <input
            value={q}
            onChange={(e) => pick(() => setQ(e.target.value))}
            placeholder="Search lesson titles…"
            className="w-full bg-[#18221d] border border-[#3a4a40]/30 rounded-lg pl-8 pr-3 py-1.5 text-xs text-on-surface placeholder:text-on-surface-variant/50 focus:outline-none focus:border-primary/40"
          />
        </div>
      </div>

      {error && (
        <div className="rounded-lg bg-red-500/10 border border-red-500/20 p-4 text-sm text-red-400">{error}</div>
      )}

      {loading ? (
        <div className="flex items-center justify-center py-20">
          <Loader2 className="w-6 h-6 text-primary animate-spin" />
        </div>
      ) : items.length === 0 ? (
        <div className="text-center py-16 text-on-surface-variant text-sm border border-dashed border-[#3a4a40]/30 rounded-xl">
          No lessons match these filters.
        </div>
      ) : (
        <div className="rounded-xl border border-[#3a4a40]/20 divide-y divide-[#3a4a40]/10 overflow-hidden">
          {items.map((c) => (
            <Link
              key={c.id}
              href={`/admin/content/${c.id}`}
              className="flex items-center gap-3 px-4 py-3 bg-[#18221d]/60 hover:bg-[#20302a]/60 transition-colors"
            >
              <FileText className="w-4 h-4 text-on-surface-variant/50 shrink-0" />
              {/* min-w-0 is what lets the title truncate instead of widening the row. */}
              <div className="flex-1 min-w-0">
                <div className="text-sm text-on-surface truncate">{c.title}</div>
                <div className="text-xs text-on-surface-variant truncate">
                  {c.technology_name ?? <span className="italic">unfiled</span>}
                  {c.framework_name ? ` ▸ ${c.framework_name}` : ""}
                </div>
              </div>
              {/* TWO independent dimensions, so each badge names its own: "Queued · Draft"
                  read as one status and left "queued for what?" unanswerable. Generation
                  state and publication state can differ freely (generated + draft,
                  failed + published, …). */}
              <GenBadge value={c.generation_status} />
              {c.status === "published" ? (
                <span title="Publication status" className="hidden sm:inline text-[10px] text-emerald-300 bg-emerald-500/10 px-2 py-0.5 rounded shrink-0">
                  <span className="opacity-60">Content</span> Live
                </span>
              ) : (
                <span title="Publication status" className="hidden sm:inline text-[10px] text-on-surface-variant bg-[#0f1714] px-2 py-0.5 rounded shrink-0">
                  <span className="opacity-60">Content</span> Draft
                </span>
              )}
              <span className="hidden md:inline text-[11px] text-on-surface-variant/60 shrink-0">
                {parseUtc(c.updated_at).toLocaleDateString()}
              </span>
              <ChevronRight className="w-4 h-4 text-on-surface-variant/40 shrink-0" />
            </Link>
          ))}
        </div>
      )}

      {pages > 1 && (
        <div className="flex items-center justify-between gap-3">
          <span className="text-xs text-on-surface-variant">
            Page {page + 1} of {pages} · {total} lessons
          </span>
          <div className="flex gap-2">
            <button
              type="button"
              disabled={page === 0}
              onClick={() => setPage((p) => Math.max(0, p - 1))}
              className="px-3 py-1.5 text-xs rounded-lg border border-[#3a4a40]/30 text-on-surface disabled:opacity-40"
            >
              Previous
            </button>
            <button
              type="button"
              disabled={page + 1 >= pages}
              onClick={() => setPage((p) => p + 1)}
              className="px-3 py-1.5 text-xs rounded-lg border border-[#3a4a40]/30 text-on-surface disabled:opacity-40"
            >
              Next
            </button>
          </div>
        </div>
      )}
    </div>
  )
}

function GenBadge({ value }: { value: GenerationStatus }) {
  // Status colours are reserved for state and always ship with a word, never colour
  // alone — the label is what carries the meaning.
  const map: Record<string, string> = {
    pending: "text-amber-300 bg-amber-500/10",
    generating: "text-sky-300 bg-sky-500/10",
    generated: "text-emerald-300 bg-emerald-500/10",
    failed: "text-red-300 bg-red-500/10",
  }
  const label: Record<string, string> = {
    pending: "Queued",
    generating: "Generating",
    generated: "Generated",
    failed: "Failed",
  }
  // NB the tabs above say "AI Generated"/"AI Failed" — these row badges already carry an
  // "AI" prefix from the caller, so repeating it here would read "AI AI Generated".
  return (
    <span
      title="AI generation status"
      className={`text-[10px] px-2 py-0.5 rounded shrink-0 ${map[value] ?? "text-on-surface-variant bg-[#0f1714]"}`}
    >
      <span className="opacity-60">AI</span> {label[value] ?? value}
    </span>
  )
}
