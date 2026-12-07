/*
 * Praxis924 — admin: what exists for a skill, and the cheapest way to close its gap.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * REUSE FIRST is the whole point of this panel's ordering. The backend already decides a
 * `recommended_action`, and this renders that decision rather than re-deriving it: publish a
 * draft that exists, or tag a published lesson that already covers the competency, before
 * anyone writes anything new. Generating is the LAST option because it is the only one that
 * costs authoring effort — and duplicate content on one skill is worse than no content, since
 * it splits the evidence learners produce.
 */
"use client"

import { useCallback, useEffect, useState } from "react"
import Link from "next/link"
import { CheckCircle2, ExternalLink, Loader2, Plus, Tag } from "lucide-react"
import { SidePanel } from "@/shared/ui/side-panel"
import { adminService } from "@/domains/curriculum/api/admin-service"
import { Framework, Technology } from "@/domains/curriculum/types"
import { extractError } from "@/shared/api/errors"
import { apiClient } from "@/shared/api/api-client"

interface LessonRow { id: string; title: string; status: string; framework_id: string }
interface SkillContent {
  skill: { id: string; slug: string; name: string }
  published: LessonRow[]
  drafts: LessonRow[]
  candidates: LessonRow[]
  recommended_action: "already_covered" | "publish_draft" | "tag_existing" | "generate"
}

const ACTION_COPY: Record<SkillContent["recommended_action"], string> = {
  already_covered: "This skill already has published content — nothing to do.",
  publish_draft: "A draft already exists. Review and publish it rather than writing another.",
  tag_existing: "A published lesson already covers this. Tag it — that closes the gap instantly.",
  generate: "Nothing covers this yet. Create a draft, then generate and review it as usual.",
}

export function SkillContentPanel({
  skillId, skillName, onClose, onChanged,
}: {
  skillId: string
  skillName: string
  onClose: () => void
  onChanged: () => void
}) {
  const [data, setData] = useState<SkillContent | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState<string | null>(null)

  const [technologies, setTechnologies] = useState<Technology[]>([])
  const [frameworks, setFrameworks] = useState<Framework[]>([])
  const [techId, setTechId] = useState("")
  const [fwId, setFwId] = useState("")

  const load = useCallback(async () => {
    try {
      const { data: body } = await apiClient.get<SkillContent>(`/admin/skills/${skillId}/content`)
      setData(body)
      setError(null)
    } catch (err) {
      setError(extractError(err, "Could not load this skill's content"))
    }
  }, [skillId])

  useEffect(() => { load() }, [load])
  useEffect(() => { adminService.listTechnologies().then(setTechnologies).catch(() => {}) }, [])
  useEffect(() => {
    if (!techId) { setFrameworks([]); setFwId(""); return }
    adminService.listFrameworks(techId).then(setFrameworks).catch(() => setFrameworks([]))
  }, [techId])

  const tag = async (lessonId: string) => {
    setBusy(lessonId)
    setError(null)
    try {
      await apiClient.post(`/admin/content/${lessonId}/skills/${skillId}`)
      await load()
      onChanged()
    } catch (err) {
      setError(extractError(err, "Could not tag that lesson"))
    } finally {
      setBusy(null)
    }
  }

  const createDraft = async () => {
    if (!fwId) return
    setBusy("draft")
    setError(null)
    try {
      await apiClient.post(`/admin/skills/${skillId}/draft-lesson`, { framework_id: fwId })
      await load()
      onChanged()
    } catch (err) {
      setError(extractError(err, "Could not create the draft"))
    } finally {
      setBusy(null)
    }
  }

  const Row = ({ lesson, action }: { lesson: LessonRow; action?: "tag" }) => (
    <div className="flex items-center gap-2 px-3 py-2 rounded-lg border border-[#3a4a40]/25 bg-[#0f1714]">
      <span className="flex-1 min-w-0 text-sm text-on-surface truncate">{lesson.title}</span>
      <span className="text-[10px] uppercase tracking-wider text-on-surface-variant shrink-0">
        {lesson.status}
      </span>
      {action === "tag" ? (
        <button
          onClick={() => tag(lesson.id)}
          disabled={busy === lesson.id}
          className="shrink-0 inline-flex items-center gap-1 h-7 px-2 rounded-lg bg-primary-container text-on-primary-container text-xs font-bold hover:bg-primary transition-all disabled:opacity-50"
        >
          {busy === lesson.id ? <Loader2 className="w-3 h-3 animate-spin" /> : <Tag className="w-3 h-3" />}
          Tag
        </button>
      ) : (
        <Link
          href={`/admin/content/${lesson.id}`}
          className="shrink-0 inline-flex items-center gap-1 text-xs text-primary hover:underline"
        >
          Open <ExternalLink className="w-3 h-3" />
        </Link>
      )}
    </div>
  )

  return (
    <SidePanel open onClose={onClose} title={skillName} subtitle="What Praxis already has for this skill">
      <div className="space-y-4">
        {error && <p className="text-sm text-red-400">{error}</p>}
        {!data ? (
          <div className="flex justify-center py-10"><Loader2 className="w-5 h-5 animate-spin text-primary" /></div>
        ) : (
          <>
            {/* The backend's verdict, rendered — not re-derived here. */}
            <p className="text-[12px] text-on-surface-variant">{ACTION_COPY[data.recommended_action]}</p>

            {data.published.length > 0 && (
              <section className="space-y-2">
                <h3 className="text-xs font-bold uppercase tracking-wider text-emerald-300 flex items-center gap-1">
                  <CheckCircle2 className="w-3.5 h-3.5" /> Published · serving journeys
                </h3>
                {data.published.map((l) => <Row key={l.id} lesson={l} />)}
              </section>
            )}

            {data.drafts.length > 0 && (
              <section className="space-y-2">
                <h3 className="text-xs font-bold uppercase tracking-wider text-amber-300">
                  Drafts · tagged, not live yet
                </h3>
                {data.drafts.map((l) => <Row key={l.id} lesson={l} />)}
                <p className="text-[11px] text-on-surface-variant">
                  Generate and review these on the lesson page; publishing closes the gap.
                </p>
              </section>
            )}

            {data.candidates.length > 0 && (
              <section className="space-y-2">
                <h3 className="text-xs font-bold uppercase tracking-wider text-on-surface-variant">
                  Already published elsewhere · untagged
                </h3>
                {data.candidates.map((l) => <Row key={l.id} lesson={l} action="tag" />)}
                <p className="text-[11px] text-on-surface-variant">
                  Tagging costs nothing and serves every learner waiting on this skill.
                </p>
              </section>
            )}

            <section className="space-y-2 pt-2 border-t border-[#3a4a40]/20">
              <h3 className="text-xs font-bold uppercase tracking-wider text-on-surface-variant">
                Create a draft
              </h3>
              <p className="text-[11px] text-on-surface-variant">
                Canonical content lives in a learning path. The draft lands in the normal library —
                generate, review and publish it exactly like any other lesson.
              </p>
              <select
                value={techId}
                onChange={(e) => setTechId(e.target.value)}
                className="w-full bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-2.5 py-2 text-sm text-on-surface"
              >
                <option value="">Technology…</option>
                {technologies.map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}
              </select>
              <select
                value={fwId}
                onChange={(e) => setFwId(e.target.value)}
                disabled={!frameworks.length}
                className="w-full bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-2.5 py-2 text-sm text-on-surface disabled:opacity-50"
              >
                <option value="">Learning path…</option>
                {frameworks.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}
              </select>
              <button
                onClick={createDraft}
                disabled={!fwId || busy === "draft"}
                className="w-full h-9 inline-flex items-center justify-center gap-2 rounded-lg bg-primary-container text-on-primary-container text-sm font-bold hover:bg-primary transition-all disabled:opacity-50"
              >
                {busy === "draft" ? <Loader2 className="w-4 h-4 animate-spin" /> : <Plus className="w-4 h-4" />}
                Create draft for {data.skill.name}
              </button>
            </section>
          </>
        )}
      </div>
    </SidePanel>
  )
}
