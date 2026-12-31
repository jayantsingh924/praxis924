/*
 * Praxis924 — learner Browse: canonical hierarchy via the Learner Projection (surface 4).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * ONE slug-path route renders the whole chain (learner-projection.md):
 *   /learn/{tech}                     → specialization tree
 *   /learn/{tech}/{...domain-path}    → branch (children) or library leaf (its learning paths)
 *   /learn/{tech}/{...}/{path-slug}   → the path's ordered lessons
 * The interactive half of ./page.tsx, which supplies the anonymous first paint; this re-reads
 * with the learner's token to add their progress.
 * PURE RENDERER: the server projects (grouping, ordering, pruning, completion); this page paints.
 */
"use client"

import { useEffect, useState } from "react"
import Link from "next/link"
import { BookOpen, ChevronRight, Clock3, FolderTree, Loader2, Swords } from "lucide-react"
import {
  contentService, ProjDomainNode, ProjPathSummary, Crumb,
} from "@/domains/curriculum/api/content-service"
import type { BrowseView as View } from "@/domains/curriculum/api/content-server"

function Breadcrumbs({ crumbs, techSlug }: { crumbs: Crumb[]; techSlug: string }) {
  // Each crumb links to its slug-path prefix; the technology crumb is /learn/{tech}.
  const parts: { href: string; name: string }[] = []
  let acc = `/learn/${techSlug}`
  crumbs.forEach((c, i) => {
    if (i === 0) parts.push({ href: acc, name: c.name })
    else if (c.level === "domain") {
      acc += `/${c.slug}`
      parts.push({ href: acc, name: c.name })
    } else parts.push({ href: "", name: c.name })
  })
  return (
    <nav className="flex flex-wrap items-center gap-1 text-xs text-on-surface-variant mb-4">
      <Link href="/learn" className="hover:text-on-surface">Library</Link>
      {parts.map((p, i) => (
        <span key={i} className="flex items-center gap-1 min-w-0">
          <ChevronRight className="w-3 h-3 shrink-0" />
          {p.href && i < parts.length - 1 ? (
            <Link href={p.href} className="hover:text-on-surface truncate">{p.name}</Link>
          ) : (
            <span className="text-on-surface truncate">{p.name}</span>
          )}
        </span>
      ))}
    </nav>
  )
}

const LEVEL_DOTS: Record<string, string> = {
  Foundation: "bg-emerald-400",
  Intermediate: "bg-amber-400",
  Professional: "bg-rose-400",
}

/** "6 lessons · ⏱ ~2–3 hrs · ● Foundation" — the scannable card meta row. */
function PathMeta({ p }: { p: ProjPathSummary }) {
  // ~20-30 min per lesson (read + practice) → a low–high hour range, floor 1h.
  const lo = Math.max(1, Math.round((p.lesson_count * 20) / 60))
  const hi = Math.max(lo, Math.round((p.lesson_count * 30) / 60))
  return (
    <p className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-on-surface-variant/80 mt-3">
      <span>{p.lesson_count} lesson{p.lesson_count === 1 ? "" : "s"}</span>
      <span className="inline-flex items-center gap-1">
        <Clock3 className="w-3 h-3" /> ~{lo === hi ? lo : `${lo}–${hi}`} hr{hi === 1 ? "" : "s"}
      </span>
      {p.learning_level && (
        <span className="inline-flex items-center gap-1.5">
          <span className={`w-1.5 h-1.5 rounded-full ${LEVEL_DOTS[p.learning_level] || "bg-on-surface-variant"}`} />
          {p.learning_level}
        </span>
      )}
      {p.completed_count > 0 && <span className="text-primary">{p.completed_count} done</span>}
    </p>
  )
}

function PathCard({ p, base }: { p: ProjPathSummary; base: string }) {
  return (
    <Link
      href={`${base}/${p.slug}`}
      className="block rounded-xl bg-[#18221d] border border-[#3a4a40]/25 p-5 shadow-sm shadow-black/20 hover:border-primary/40 hover:bg-[#1d2a23] transition-all"
    >
      <div className="flex items-center justify-between gap-3">
        <h3 className="font-bold text-on-surface truncate">{p.name}</h3>
        {p.pct > 0 && <span className="text-xs text-primary font-bold shrink-0">{p.pct}%</span>}
      </div>
      {p.learning_outcome && (
        <p className="text-sm text-on-surface-variant mt-1.5 line-clamp-2">{p.learning_outcome}</p>
      )}
      <PathMeta p={p} />
    </Link>
  )
}

/** Leaf (library) page: the paths ARE the journey, so they render as a numbered
 * roadmap — position chip, outcome, per-path progress — under one aggregate bar,
 * not as an unordered card grid that hides the intended sequence. */
function PathRoadmap({ paths, base }: { paths: ProjPathSummary[]; base: string }) {
  const total = paths.reduce((n, p) => n + p.lesson_count, 0)
  const done = paths.reduce((n, p) => n + p.completed_count, 0)
  const pct = total > 0 ? Math.round((100 * done) / total) : 0
  return (
    <div className="space-y-4">
      <div>
        <div className="flex flex-wrap items-center justify-between gap-2 text-sm">
          <span className="font-bold text-on-surface">
            {paths.length} learning path{paths.length === 1 ? "" : "s"}
          </span>
          <span className="text-on-surface-variant">
            {done > 0 ? `Progress ${pct}% · ${done}/${total} lessons` : `${total} lessons`}
          </span>
        </div>
        <div className="mt-2 h-1.5 rounded-full bg-[#233029] overflow-hidden">
          <div
            className="h-full rounded-full bg-gradient-to-r from-primary to-[#10c98c] transition-[width]"
            style={{ width: `${pct}%` }}
          />
        </div>
      </div>
      <ol className="space-y-2.5">
        {paths.map((p, i) => (
          <li key={p.slug}>
            <Link
              href={`${base}/${p.slug}`}
              className="flex items-start gap-3.5 rounded-xl bg-[#18221d] border border-[#3a4a40]/25 p-4 sm:p-5 shadow-sm shadow-black/20 hover:border-primary/40 hover:bg-[#1d2a23] transition-all"
            >
              <span className={`mt-0.5 w-7 h-7 rounded-full grid place-items-center text-xs font-bold shrink-0 ${
                p.pct >= 100 ? "bg-primary text-[#04261b]" : p.pct > 0 ? "bg-primary/15 text-primary border border-primary/40" : "bg-[#233029] text-on-surface-variant"
              }`}>
                {p.pct >= 100 ? "✓" : i + 1}
              </span>
              <span className="min-w-0 flex-1">
                <span className="flex items-center justify-between gap-3">
                  <h3 className="font-bold text-on-surface truncate">{p.name}</h3>
                  {p.pct > 0 && <span className="text-xs text-primary font-bold shrink-0">{p.pct}%</span>}
                </span>
                {p.learning_outcome && (
                  <p className="text-sm text-on-surface-variant mt-1 line-clamp-2">{p.learning_outcome}</p>
                )}
                <PathMeta p={p} />
              </span>
            </Link>
          </li>
        ))}
      </ol>
    </div>
  )
}

function DomainCard({ d, base }: { d: ProjDomainNode; base: string }) {
  return (
    <Link
      href={`${base}/${d.slug}`}
      className="block rounded-xl bg-[#18221d] border border-[#3a4a40]/20 p-5 hover:border-primary/40 hover:bg-[#1d2a23] transition-all"
    >
      <div className="flex items-center gap-2">
        {d.icon ? <span className="text-lg">{d.icon}</span> : <FolderTree className="w-4 h-4 text-primary" />}
        <h3 className="font-bold text-on-surface truncate">{d.name}</h3>
      </div>
      <p className="text-xs text-on-surface-variant/70 mt-2">{d.lesson_count} lessons</p>
    </Link>
  )
}

export default function BrowseView({
  techSlug, joined, initialView,
}: {
  techSlug: string
  joined: string
  initialView: View | null
}) {
  const [view, setView] = useState<View | null>(initialView)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false
    ;(async () => {
      setView(initialView)
      setError(null)
      try {
        if (!joined) {
          const data = await contentService.getDomainTree(techSlug)
          if (!cancelled) setView({ kind: "tree", data })
          return
        }
        try {
          const data = await contentService.getDomain(techSlug, joined)
          if (!cancelled) setView({ kind: "domain", data })
        } catch {
          // last segment may be a learning path under the leaf
          const data = await contentService.getPath(techSlug, joined)
          if (!cancelled) setView({ kind: "path", data })
        }
      } catch {
        // With a first paint on screen, a failed refresh only means no progress marks.
        if (!cancelled && !initialView) setError("Not found — this content may not be published yet.")
      }
    })()
    return () => { cancelled = true }
  }, [techSlug, joined, initialView])

  if (error)
    return <div className="max-w-3xl mx-auto py-16 text-center text-on-surface-variant">{error}</div>
  if (!view)
    return (
      <div className="flex justify-center py-20">
        <Loader2 className="w-6 h-6 animate-spin text-primary" />
      </div>
    )

  const base = `/learn/${techSlug}${joined ? `/${joined}` : ""}`

  if (view.kind === "tree") {
    const t = view.data
    return (
      <div className="max-w-4xl mx-auto space-y-6">
        <Breadcrumbs crumbs={t.breadcrumb} techSlug={techSlug} />
        <h1 className="text-2xl font-bold text-on-surface">{t.technology.name}</h1>
        {t.domains.map((d) => (
          <section key={d.slug}>
            <h2 className="text-sm font-bold uppercase tracking-wider text-on-surface-variant mb-3">
              {d.name}
            </h2>
            {d.paths.length > 0 && (
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                {d.paths.map((p) => <PathCard key={p.slug} p={p} base={`${base}/${d.slug}`} />)}
              </div>
            )}
            {d.children.length > 0 && (
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 mt-3">
                {d.children.map((c) => <DomainCard key={c.slug} d={c} base={`${base}/${d.slug}`} />)}
              </div>
            )}
          </section>
        ))}
      </div>
    )
  }

  if (view.kind === "domain") {
    const d = view.data
    return (
      <div className="max-w-4xl mx-auto space-y-6">
        <Breadcrumbs crumbs={d.breadcrumb} techSlug={techSlug} />
        <h1 className="text-2xl font-bold text-on-surface">{d.name}</h1>
        {d.is_leaf ? (
          <PathRoadmap paths={d.paths} base={base} />
        ) : (
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            {d.children.map((c) => <DomainCard key={c.slug} d={c} base={base} />)}
          </div>
        )}
      </div>
    )
  }

  const p = view.data
  return (
    <div className="max-w-3xl mx-auto space-y-5">
      <Breadcrumbs crumbs={p.breadcrumb} techSlug={techSlug} />
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-bold text-on-surface">{p.name}</h1>
        <Link
          href={`/mock-interview?path=${p.id}`}
          className="inline-flex items-center gap-2 text-sm text-on-surface-variant hover:text-on-surface border border-[#3a4a40]/30 rounded-lg px-3 py-1.5"
        >
          <Swords className="w-4 h-4" /> Mock interview
        </Link>
      </div>
      {p.learning_outcome && <p className="text-sm text-on-surface-variant">{p.learning_outcome}</p>}
      <p className="text-xs text-on-surface-variant/70">
        {p.completed_count}/{p.lesson_count} completed · {p.pct}%
      </p>
      <ol className="space-y-2">
        {p.lessons.map((l, i) => (
          <li key={l.id}>
            <Link
              href={`/learn/lessons/${l.id}`}
              className={`flex items-center gap-3 rounded-xl border px-4 py-3 transition-all ${
                l.completed
                  ? "border-primary/40 bg-primary/5"
                  : "border-[#3a4a40]/20 bg-[#18221d] hover:border-primary/40 hover:bg-[#1d2a23]"
              }`}
            >
              <span className="w-6 text-center text-xs text-on-surface-variant shrink-0">{i + 1}</span>
              <BookOpen className={`w-4 h-4 shrink-0 ${l.completed ? "text-primary" : "text-on-surface-variant"}`} />
              <span className="text-sm text-on-surface truncate">{l.title}</span>
              {/* One vocabulary (owner ruling): the ladder's word, not a
                  screen-local synonym. `completed` is the aggregate mirror of
                  the quiz gate, so "Quiz done" is exactly what it means. */}
              {l.completed && <span className="ml-auto text-[10px] font-bold text-primary shrink-0">Quiz done</span>}
            </Link>
          </li>
        ))}
      </ol>
    </div>
  )
}
