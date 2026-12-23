/*
 * Praxis924 — admin: Content Gaps, the supply/demand bridge.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * What learners' ACTIVE goals need that Praxis cannot teach yet, highest demand first. This is
 * not a notification list — it is the measurement that turns the content roadmap from a guess
 * into a queue: build the lesson once, tag it to the canonical skill, and every existing and
 * future journey picks it up. Nothing here is ever "resolved" by hand; a skill leaves the list
 * by getting published, tagged content.
 */
"use client"

import { useCallback, useEffect, useState } from "react"
import { AlertTriangle, Loader2, RefreshCw, Users } from "lucide-react"
import Link from "next/link"
import { apiClient } from "@/shared/api/api-client"
import { extractError } from "@/shared/api/errors"
import { parseUtc } from "@/shared/lib/date"
import { SkillContentPanel } from "./skill-content-panel"

interface UnmappedRequirement {
  label: string
  demand: number
  learners: number
  status: string
}

/** A published lesson no goal can reach: it has no skill tag (fix-first-learner-onboarding 3.3). */
interface UntaggedLesson {
  id: string
  slug: string
  title: string | null
  path: string
  technology: string
}

interface ContentGap {
  skill_id: string
  skill_slug: string
  skill_name: string
  demand: number
  learners: number
  last_requested_at: string | null
  status: string
}

export default function AdminContentGapsPage() {
  const [items, setItems] = useState<ContentGap[]>([])
  const [unmapped, setUnmapped] = useState<UnmappedRequirement[]>([])
  const [untagged, setUntagged] = useState<UntaggedLesson[]>([])
  const [untaggedTotal, setUntaggedTotal] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [openSkill, setOpenSkill] = useState<{ id: string; name: string } | null>(null)
  const [creating, setCreating] = useState<string | null>(null)

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const { data } = await apiClient.get<{
        items: ContentGap[]; unmapped: UnmappedRequirement[]
        untagged_lessons?: UntaggedLesson[]; untagged_total?: number
      }>("/admin/content-gaps")
      setItems(data.items)
      setUnmapped(data.unmapped ?? [])
      setUntagged(data.untagged_lessons ?? [])
      setUntaggedTotal(data.untagged_total ?? 0)
      setError(null)
    } catch (err) {
      setError(extractError(err, "Failed to load content gaps"))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { load() }, [load])

  /** Define the canonical skill a learner goal keeps asking for. Until it exists, Praxis
   *  cannot even record demand for content — this is the first step of the pipeline, not a
   *  shortcut past it. Slug is derived from the label; the create is idempotent server-side,
   *  so a double click cannot split one competency across two nodes. */
  const createSkill = async (label: string) => {
    setCreating(label)
    setError(null)
    try {
      const slug = label.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "")
      const { data } = await apiClient.post<{ id: string; name: string }>("/admin/skills", {
        slug, name: label, description: label,
      })
      await load()
      setOpenSkill({ id: data.id, name: data.name })   // straight into "what exists for it?"
    } catch (err) {
      setError(extractError(err, "Could not define that skill"))
    } finally {
      setCreating(null)
    }
  }

  return (
    <div className="space-y-6 max-w-4xl">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-on-surface">Content Gaps</h1>
          <p className="text-on-surface-variant text-sm mt-1">
            Skills learners&apos; active goals require that Praxis has no published lesson for.
            Build it once and tag it to the skill — every journey that needs it picks it up.
          </p>
        </div>
        <button
          onClick={load}
          disabled={loading}
          className="h-9 px-3 inline-flex items-center gap-2 rounded-lg border border-[#3a4a40]/30 text-sm text-on-surface hover:border-primary/40 hover:bg-[#1d2a23] transition-all disabled:opacity-60"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} /> Refresh
        </button>
      </div>

      {error && (
        <div className="rounded-lg bg-red-500/10 border border-red-500/20 p-3 text-sm text-red-400">{error}</div>
      )}

      {loading ? (
        <div className="flex justify-center py-16"><Loader2 className="w-6 h-6 text-primary animate-spin" /></div>
      ) : items.length === 0 ? (
        // Deliberately not phrased as an achievement: no gaps can also mean nobody has set a
        // goal yet, and claiming full coverage on an empty platform would be false.
        <div className="text-center py-14 text-on-surface-variant text-sm border border-dashed border-[#3a4a40]/30 rounded-xl">
          No skill is currently blocked on missing content.
        </div>
      ) : (
        <div className="rounded-xl border border-[#3a4a40]/20 divide-y divide-[#3a4a40]/10 overflow-hidden">
          <div className="flex items-center gap-3 px-4 py-2 bg-[#18221d] text-[11px] uppercase tracking-wider text-on-surface-variant">
            <span className="flex-1">Skill</span>
            <span className="w-28 text-right">Learner demand</span>
            <span className="w-24 text-right hidden sm:inline">Last asked</span>
            <span className="w-20 text-right">Status</span>
          </div>
          {items.map((g) => (
            <button
              key={g.skill_id}
              onClick={() => setOpenSkill({ id: g.skill_id, name: g.skill_name })}
              className="w-full text-left flex items-center gap-3 px-4 py-3 bg-[#18221d]/60 hover:bg-[#20302a]/60 transition-colors"
            >
              <div className="flex-1 min-w-0">
                <div className="text-sm text-on-surface truncate">{g.skill_name}</div>
                <div className="text-[11px] text-on-surface-variant font-mono truncate">{g.skill_slug}</div>
              </div>
              <div className="w-28 text-right">
                <span className="text-lg font-bold text-on-surface">{g.demand}</span>
                <span className="text-[11px] text-on-surface-variant inline-flex items-center gap-1 ml-1">
                  <Users className="w-3 h-3" />{g.learners}
                </span>
              </div>
              <span className="w-24 text-right text-[11px] text-on-surface-variant hidden sm:inline">
                {g.last_requested_at ? parseUtc(g.last_requested_at).toLocaleDateString() : "—"}
              </span>
              <span className="w-20 text-right">
                <span className="text-[10px] font-bold px-2 py-0.5 rounded border text-amber-300 bg-amber-500/10 border-amber-500/20">
                  Missing
                </span>
              </span>
            </button>
          ))}
        </div>
      )}

      {/* The step BEFORE a content gap. These are things learners' goals ask for that Praxis
          does not MODEL yet — no canonical skill exists, so no gap can even be recorded and
          the demand above can never mention them. The admin action here is different: define
          the skill first, then write content for it. */}
      {unmapped.length > 0 && (
        <section className="space-y-2">
          <h2 className="text-sm font-bold text-on-surface">
            Not modelled yet <span className="font-normal text-on-surface-variant">· no canonical skill exists</span>
          </h2>
          <div className="rounded-xl border border-[#3a4a40]/20 divide-y divide-[#3a4a40]/10 overflow-hidden">
            {unmapped.map((u) => (
              <div key={u.label} className="flex items-center gap-3 px-4 py-2.5 bg-[#18221d]/40">
                <span className="flex-1 min-w-0 text-sm text-on-surface truncate">{u.label}</span>
                <span className="text-sm font-bold text-on-surface">{u.demand}</span>
                <button
                  onClick={() => createSkill(u.label)}
                  disabled={creating === u.label}
                  className="shrink-0 inline-flex items-center gap-1 h-7 px-2.5 rounded-lg bg-primary-container text-on-primary-container text-xs font-bold hover:bg-primary transition-all disabled:opacity-50"
                >
                  {creating === u.label ? <Loader2 className="w-3 h-3 animate-spin" /> : null}
                  Define skill
                </button>
              </div>
            ))}
          </div>
          <p className="text-[11px] text-on-surface-variant">
            Define a canonical skill for these before writing content — until the skill exists,
            learner demand for it cannot be recorded at all.
          </p>
        </section>
      )}

      {/* A third queue with its own action: these lessons are published, but no goal can reach
          them because they carry no skill. Tag them (lesson page, or the taxonomy's covers:). */}
      {untagged.length > 0 && (
        <section className="space-y-2" data-testid="untagged-lessons">
          <h2 className="text-sm font-bold text-on-surface">
            Untagged lessons <span className="font-normal text-on-surface-variant">· published, but no goal can reach them ({untaggedTotal})</span>
          </h2>
          <div className="rounded-xl border border-[#3a4a40]/20 divide-y divide-[#3a4a40]/10 overflow-hidden">
            {untagged.map((l) => (
              <Link key={l.id} href={`/admin/content/${l.id}`}
                className="flex items-center gap-3 px-4 py-2.5 bg-[#18221d]/40 hover:bg-[#1d2a23] transition-colors">
                <span className="flex-1 min-w-0 text-sm text-on-surface truncate">{l.title || l.slug}</span>
                <span className="text-[11px] text-on-surface-variant truncate">{l.technology} / {l.path}</span>
              </Link>
            ))}
          </div>
          <p className="text-[11px] text-on-surface-variant">
            Tag each to a skill. Until then a learner&apos;s goal never includes it, however relevant it is.
          </p>
        </section>
      )}

      <p className="text-[11px] text-on-surface-variant">
        Demand counts distinct learner goals, not page views. A goal that is archived or replaced
        stops counting immediately. <AlertTriangle className="w-3 h-3 inline text-amber-300" />{" "}
        Creating content for a skill here serves every learner who needs it — nothing is
        generated per learner.
      </p>

      {openSkill && (
        <SkillContentPanel
          skillId={openSkill.id}
          skillName={openSkill.name}
          onClose={() => setOpenSkill(null)}
          onChanged={load}
        />
      )}
    </div>
  )
}
