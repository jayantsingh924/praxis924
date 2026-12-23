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

import { useCallback, useEffect, useState, type ReactNode } from "react"
import Link from "next/link"
import {
  AlertTriangle, ArrowLeft, CheckCircle2, ChevronDown, ExternalLink, FileText, Info, Layers, Loader2, Plus,
  Sparkles, Tag, Trash2, Undo2,
} from "lucide-react"
import { SidePanel } from "@/shared/ui/side-panel"
import { adminService } from "@/domains/curriculum/api/admin-service"
import { Framework, PlannedLesson, Technology } from "@/domains/curriculum/types"
import { extractError } from "@/shared/api/errors"
import { apiClient } from "@/shared/api/api-client"

interface LessonRow {
  id: string
  title: string
  status: string
  /** pending | generating | generated | failed — drafts only need this. */
  generation_status?: string
  framework_id: string
  path: string | null
  technology: string | null
  summary: string
  /** The skill words found in this lesson's title/topic — why it was suggested. */
  matched: string[]
}
/** A whole technology or learning path whose name says it teaches the skill. */
interface CollectionRow {
  kind: "technology" | "path"
  id: string
  name: string
  technology: string
  sample: { title: string; status: string }[]
  lesson_count: number
  published_count: number
  untagged_count: number
}
interface SkillContent {
  skill: { id: string; slug: string; name: string }
  published: LessonRow[]
  drafts: LessonRow[]
  candidates: LessonRow[]
  collections: CollectionRow[]
  recommended_action: "already_covered" | "publish_draft" | "tag_existing" | "generate"
}

const STATUS: Record<SkillContent["recommended_action"], { tone: Tone; title: string; body: string }> = {
  already_covered: {
    tone: "success", title: "Covered",
    body: "Published lessons teach this skill. Learners can study it now — nothing to do.",
  },
  publish_draft: {
    tone: "warning", title: "A draft is waiting",
    body: "Publish the draft below to close this gap. No need to write another.",
  },
  tag_existing: {
    tone: "info", title: "Existing lessons can cover this",
    body: "Check the suggestions below and link the ones that fit — the gap closes instantly.",
  },
  generate: {
    tone: "warning", title: "Nothing teaches this yet",
    body: "Learners are waiting. Create a lesson for it below.",
  },
}

const NEW = "__new__"

/** AI-proposed lessons for this skill, before anything is created. */
interface BuildPlan {
  technology: string
  path: string
  new_technology: boolean
  new_path: boolean
  lessons: PlannedLesson[]
  count_warning?: string | null
  existing_lessons: string[]
}
interface BuildResult {
  technology_id: string
  technology: string
  path: string
  lesson_ids: string[]
  skipped: string[]
  needs_roadmap: boolean
}

const sameName = (a: string, b: string) => a.trim().toLowerCase() === b.trim().toLowerCase()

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
  // Tagging a whole technology puts EVERY one of its lessons on every journey needing this
  // skill, so it takes a second, explicit click.
  const [confirming, setConfirming] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  // null = follow the recommendation; the admin can open "write new" any time.
  const [showCreate, setShowCreate] = useState<boolean | null>(null)
  // Set when the new draft landed in a technology with no roadmap around it.
  const [roadmapHint, setRoadmapHint] = useState<{ id: string; name: string } | null>(null)

  const [technologies, setTechnologies] = useState<Technology[]>([])
  const [frameworks, setFrameworks] = useState<Framework[]>([])
  const [techId, setTechId] = useState("")          // an id, NEW, or "" (nothing chosen)
  const [newTech, setNewTech] = useState("")
  const [fwId, setFwId] = useState("")
  const [newPath, setNewPath] = useState("")
  const [notes, setNotes] = useState("")
  const [plan, setPlan] = useState<BuildPlan | null>(null)
  const [droppedLessons, setDroppedLessons] = useState<Set<number>>(new Set())

  const load = useCallback(async () => {
    try {
      const { data: body } = await apiClient.get<SkillContent>(`/admin/skills/${skillId}/content`)
      setData(body)
      setError(null)
    } catch (err) {
      setError(extractError(err, "Could not load this skill's content"))
    }
  }, [skillId])

  const loadTechnologies = useCallback(
    () => adminService.listTechnologies().then(setTechnologies).catch(() => {}), [],
  )

  useEffect(() => { load() }, [load])
  // While any linked draft is generating, refresh so its status updates on its own.
  const generating = data?.drafts.some((d) => d.generation_status === "generating") ?? false
  useEffect(() => {
    if (!generating) return
    const t = setInterval(load, 8000)
    return () => clearInterval(t)
  }, [generating, load])
  useEffect(() => { loadTechnologies() }, [loadTechnologies])
  useEffect(() => {
    setFwId("")
    if (!techId || techId === NEW) { setFrameworks([]); return }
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
      setError(extractError(err, "Could not link that lesson"))
    } finally {
      setBusy(null)
    }
  }

  const tagCollection = async (c: CollectionRow) => {
    setBusy(c.id)
    setError(null)
    setNotice(null)
    try {
      const { data: res } = await apiClient.post<{ tagged: number; published_now_serving: number }>(
        `/admin/skills/${skillId}/tag-collection`,
        c.kind === "technology" ? { technology_id: c.id } : { framework_id: c.id },
      )
      setNotice(`Linked ${res.tagged} lesson${res.tagged === 1 ? "" : "s"} from ${c.name}. `
        + `${res.published_now_serving} published ${res.published_now_serving === 1 ? "lesson is" : "lessons are"} now serving learners.`)
      setConfirming(null)
      await load()
      onChanged()
    } catch (err) {
      setError(extractError(err, `Could not link ${c.name}`))
    } finally {
      setBusy(null)
    }
  }

  // Where the draft will land. A new technology always means a new path in it.
  const creatingTech = techId === NEW
  const creatingPath = creatingTech || fwId === NEW
  const techLabel = creatingTech ? newTech.trim() : technologies.find((t) => t.id === techId)?.name ?? ""
  const pathLabel = creatingPath ? newPath.trim() : frameworks.find((f) => f.id === fwId)?.name ?? ""
  const canCreate = Boolean(techLabel && pathLabel)
  const targetPayload = (): Record<string, string> => (creatingTech
    ? { new_technology_name: newTech.trim(), new_path_name: newPath.trim() }
    : creatingPath
      ? { technology_id: techId, new_path_name: newPath.trim() }
      : { framework_id: fwId })
  const resetTarget = async () => {
    if (creatingPath) await loadTechnologies()
    setTechId(""); setNewTech(""); setNewPath(""); setNotes("")
  }

  const planLessons = async () => {
    if (!canCreate) return
    setBusy("plan")
    setError(null)
    setNotice(null)
    try {
      const { data: res } = await apiClient.post<BuildPlan>(
        `/admin/skills/${skillId}/plan-build`, { ...targetPayload(), notes: notes.trim() || undefined },
      )
      setPlan(res)
      setDroppedLessons(new Set())
    } catch (err) {
      setError(extractError(err, "Could not plan lessons"))
    } finally {
      setBusy(null)
    }
  }

  const keptLessons = plan ? plan.lessons.filter((_, i) => !droppedLessons.has(i)) : []

  const applyBuild = async (generate: boolean) => {
    if (!plan || keptLessons.length === 0) return
    setBusy(generate ? "apply-generate" : "apply")
    setError(null)
    try {
      const { data: res } = await apiClient.post<BuildResult>(
        `/admin/skills/${skillId}/apply-build`, { ...targetPayload(), lessons: keptLessons },
      )
      let queued = 0
      if (generate && res.lesson_ids.length) {
        const { data: batch } = await apiClient.post<{ queued: string[] }>(
          "/admin/content/generate-batch", { lesson_ids: res.lesson_ids },
        )
        queued = batch.queued.length
      }
      const n = res.lesson_ids.length
      setNotice(
        `${n} lesson${n === 1 ? "" : "s"} created in ${res.technology} › ${res.path} and linked to this skill. `
        + (generate ? `${queued} generating now — review and publish each when it's ready.` : "Generate them when you're ready.")
        + (res.skipped.length ? ` Skipped ${res.skipped.length} (already in the path).` : ""),
      )
      setRoadmapHint(res.needs_roadmap ? { id: res.technology_id, name: res.technology } : null)
      setPlan(null)
      await resetTarget()
      setShowCreate(false)
      await load()
      onChanged()
    } catch (err) {
      setError(extractError(err, "Could not create the lessons"))
    } finally {
      setBusy(null)
    }
  }

  const createDraft = async () => {
    if (!canCreate) return
    setBusy("draft")
    setError(null)
    setNotice(null)
    try {
      const payload = targetPayload()
      const { data: res } = await apiClient.post<{
        technology_id: string; technology: string; needs_roadmap: boolean
      }>(`/admin/skills/${skillId}/draft-lesson`, payload)
      setRoadmapHint(res.needs_roadmap ? { id: res.technology_id, name: res.technology } : null)
      setNotice(`Draft created in ${techLabel} › ${pathLabel} and linked to this skill. `
        + "Open it to generate, review and publish.")
      await resetTarget()
      setShowCreate(false)
      await load()
      onChanged()
    } catch (err) {
      setError(extractError(err, "Could not create the draft"))
    } finally {
      setBusy(null)
    }
  }

  const linked = data ? [...data.published, ...data.drafts] : []
  const reuseCount = data ? data.collections.length + data.candidates.length : 0
  // Writing is the last resort: closed while something reusable exists, open when nothing does.
  const createOpen = data?.recommended_action !== "already_covered"
    && (showCreate ?? (data?.recommended_action === "generate"))

  const primaryBtn = "w-full h-10 inline-flex items-center justify-center gap-2 rounded-lg bg-primary-container text-on-primary-container text-sm font-bold hover:bg-primary transition-all disabled:opacity-50"
  const secondaryBtn = "text-xs text-on-surface-variant hover:text-primary underline-offset-2 hover:underline disabled:opacity-50"

  const footer = !data || !createOpen ? undefined : plan ? (
    <div className="p-4 space-y-2">
      <button onClick={() => applyBuild(true)} disabled={busy !== null || keptLessons.length === 0} className={primaryBtn}>
        {busy === "apply-generate" ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
        Approve &amp; generate {keptLessons.length} lesson{keptLessons.length === 1 ? "" : "s"}
      </button>
      <p className="text-[11px] text-center text-on-surface-variant">
        <button onClick={() => applyBuild(false)} disabled={busy !== null || keptLessons.length === 0} className={secondaryBtn}>
          {busy === "apply" ? "Creating…" : "Create drafts only"}
        </button>
        {" · "}nothing goes live until you publish
      </p>
    </div>
  ) : (
    <div className="p-4 space-y-2">
      <button onClick={planLessons} disabled={!canCreate || busy !== null} className={primaryBtn}>
        {busy === "plan" ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
        {busy === "plan" ? "Planning lessons…" : "Plan lessons with AI"}
      </button>
      <p className="text-[11px] text-center text-on-surface-variant">
        {canCreate ? (
          <>
            In <span className="text-on-surface">{techLabel} › {pathLabel}</span>
            {creatingTech ? " (new)" : creatingPath ? " (new path)" : ""} ·{" "}
            <button onClick={createDraft} disabled={busy !== null} className={secondaryBtn}>
              {busy === "draft" ? "Creating…" : "or create one empty draft"}
            </button>
          </>
        ) : "Choose where the lessons live above."}
      </p>
    </div>
  )

  return (
    <SidePanel
      open
      onClose={onClose}
      title={skillName}
      subtitle="Close this gap for every learner waiting on it"
      widthClass="sm:w-[28rem]"
      footer={footer}
    >
      <div className="p-4 space-y-5">
        {error && <Callout tone="danger">{error}</Callout>}
        {notice && <Callout tone="success">{notice}</Callout>}
        {roadmapHint && data && (
          <div className="rounded-xl border border-amber-400/30 bg-amber-400/[0.07] px-3 py-2.5 space-y-2">
            <p className="text-sm font-semibold text-amber-200">{roadmapHint.name} has no roadmap yet</p>
            <p className="text-[12px] text-amber-200/85">
              This lesson works for learners now, but it stands alone. Plan the {roadmapHint.name} curriculum
              so it sits in the right place — this path keeps its lessons and moves into its domain.
            </p>
            <Link
              href={`/admin/technologies/${roadmapHint.id}?plan=1&intent=${encodeURIComponent(
                `The ${roadmapHint.name} curriculum a working engineer needs, including ${data.skill.name}.`,
              )}`}
              className="inline-flex items-center gap-1.5 h-8 px-3 rounded-lg bg-primary-container text-on-primary-container text-xs font-bold hover:bg-primary transition-all"
            >
              ✨ Plan the {roadmapHint.name} roadmap
            </Link>
          </div>
        )}
        {!data ? (
          <div className="flex justify-center py-10"><Loader2 className="w-5 h-5 animate-spin text-primary" /></div>
        ) : (
          <>
            {/* The backend's verdict, rendered — not re-derived here. */}
            <Callout tone={STATUS[data.recommended_action].tone} title={STATUS[data.recommended_action].title}>
              {STATUS[data.recommended_action].body}
            </Callout>

            {linked.length > 0 && (
              <section className="space-y-2">
                <SectionTitle>Linked to this skill</SectionTitle>
                {linked.map((l) => (
                  <div key={l.id} className="flex items-center gap-2 px-3 py-2.5 rounded-lg border border-[#3a4a40]/25 bg-white/[0.025]">
                    <div className="flex-1 min-w-0">
                      <p className="text-sm text-on-surface truncate" title={l.title}>{l.title}</p>
                      {l.path && <p className="text-[11px] text-on-surface-variant truncate">{l.technology} › {l.path}</p>}
                    </div>
                    {l.status === "published" ? <StatusPill status={l.status} /> : <GenerationPill status={l.generation_status} />}
                    <Link
                      href={`/admin/content/${l.id}`}
                      className="shrink-0 inline-flex items-center gap-1 text-xs text-primary hover:underline"
                    >
                      Open <ExternalLink className="w-3 h-3" />
                    </Link>
                  </div>
                ))}
                {data.drafts.length > 0 && (
                  <p className="text-[11px] text-on-surface-variant">
                    Drafts don&apos;t reach learners. Generate, review and publish them on the lesson page.
                  </p>
                )}
              </section>
            )}

            {reuseCount > 0 && (
              <OptionCard
                step={1}
                title="Reuse existing lessons"
                hint="Free and instant. Expand a suggestion to check it fits before linking."
                recommended={data.recommended_action === "tag_existing"}
              >
                {data.collections.map((c) => (
                  <CollectionCard
                    key={`${c.kind}-${c.id}`}
                    c={c}
                    skillName={data.skill.name}
                    confirming={confirming === c.id}
                    busy={busy}
                    onAsk={() => { setConfirming(c.id); setNotice(null) }}
                    onCancel={() => setConfirming(null)}
                    onConfirm={() => tagCollection(c)}
                  />
                ))}
                {data.candidates.map((l) => (
                  <LessonCard key={l.id} lesson={l} busy={busy} onLink={() => tag(l.id)} />
                ))}
              </OptionCard>
            )}

            {data.recommended_action !== "already_covered" && (
              <OptionCard
                step={reuseCount > 0 ? 2 : 1}
                title={plan ? "Review the proposed lessons" : "Create new lessons"}
                hint={reuseCount > 0 ? "Only if nothing above fits." : "Nothing on Praxis covers this yet."}
                recommended={data.recommended_action === "generate"}
              >
                {!createOpen ? (
                  <button
                    onClick={() => setShowCreate(true)}
                    className="w-full h-9 inline-flex items-center justify-center gap-2 rounded-lg border border-[#3a4a40]/40 text-sm text-on-surface-variant hover:text-on-surface hover:border-primary/40 transition-colors"
                  >
                    <Plus className="w-4 h-4" /> Write a new lesson instead
                  </button>
                ) : plan ? (
                  <PlanReview
                    plan={plan}
                    dropped={droppedLessons}
                    onToggle={(i) => setDroppedLessons((prev) => {
                      const next = new Set(prev)
                      if (next.has(i)) next.delete(i)
                      else next.add(i)
                      return next
                    })}
                    onBack={() => setPlan(null)}
                    busy={busy !== null}
                  />
                ) : (
                  <div className="space-y-3">
                    <Field label="Technology">
                      <select
                        value={techId}
                        onChange={(e) => setTechId(e.target.value)}
                        className={INPUT}
                      >
                        <option value="">Choose a technology…</option>
                        {technologies.map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}
                        <option value={NEW}>+ New technology…</option>
                      </select>
                      {creatingTech && (
                        <input
                          autoFocus
                          value={newTech}
                          onChange={(e) => setNewTech(e.target.value)}
                          placeholder="e.g. Agentic AI"
                          className={`${INPUT} mt-2`}
                        />
                      )}
                    </Field>

                    {techId && (
                      <Field label="Learning path">
                        {!creatingTech && (
                          <select
                            value={fwId}
                            onChange={(e) => setFwId(e.target.value)}
                            className={INPUT}
                          >
                            <option value="">Choose a path…</option>
                            {frameworks.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}
                            <option value={NEW}>+ New learning path…</option>
                          </select>
                        )}
                        {creatingPath && (
                          <input
                            autoFocus={!creatingTech}
                            value={newPath}
                            onChange={(e) => setNewPath(e.target.value)}
                            placeholder={`e.g. ${data.skill.name} Foundations`}
                            className={`${INPUT} ${creatingTech ? "" : "mt-2"}`}
                          />
                        )}
                      </Field>
                    )}
                    {canCreate && (
                      <Field label="Anything the lessons must cover? (optional)">
                        <textarea
                          value={notes}
                          onChange={(e) => setNotes(e.target.value)}
                          rows={2}
                          placeholder="e.g. focus on Knowledge Bases and Agents; learners already know Python"
                          className={INPUT}
                        />
                      </Field>
                    )}
                    {techLabel && sameName(techLabel, data.skill.name) && (
                      <p className="text-[11px] text-sky-200/90 rounded-lg border border-sky-400/25 bg-sky-400/[0.06] px-2.5 py-2">
                        {data.skill.name} is a whole technology. Plan lessons for this one path here, then use
                        {" "}<span className="font-semibold">Plan roadmap</span> on the technology to lay out the rest.
                      </p>
                    )}
                    <p className="text-[11px] text-on-surface-variant">
                      AI proposes the lessons this skill needs. Nothing is created until you approve them.
                    </p>
                  </div>
                )}
              </OptionCard>
            )}
          </>
        )}
      </div>
    </SidePanel>
  )
}

function PlanReview({ plan, dropped, onToggle, onBack, busy }: {
  plan: BuildPlan
  dropped: Set<number>
  onToggle: (i: number) => void
  onBack: () => void
  busy: boolean
}) {
  return (
    <div className="space-y-2.5">
      <div className="flex items-start justify-between gap-2">
        <p className="text-[12px] text-on-surface-variant">
          In <span className="text-on-surface">{plan.technology} › {plan.path}</span>
          {plan.new_technology ? " — new technology and path" : plan.new_path ? " — new path" : ""}.
          Remove any lesson you don&apos;t want.
        </p>
        <button
          onClick={onBack}
          disabled={busy}
          className="shrink-0 inline-flex items-center gap-1 text-[11px] text-on-surface-variant hover:text-primary"
        >
          <ArrowLeft className="w-3 h-3" /> Change
        </button>
      </div>
      {plan.count_warning && (
        <p className="text-[11px] text-amber-300">⚠ {plan.count_warning}</p>
      )}
      <ol className="space-y-1.5">
        {plan.lessons.map((l, i) => {
          const off = dropped.has(i)
          return (
            <li
              key={`${l.title}-${i}`}
              className={`flex items-start gap-2 rounded-lg border border-[#3a4a40]/25 bg-white/[0.025] px-3 py-2 ${off ? "opacity-40" : ""}`}
            >
              <span className="shrink-0 w-5 text-[11px] font-mono text-on-surface-variant pt-0.5">{i + 1}.</span>
              <div className="flex-1 min-w-0">
                <p className={`text-sm text-on-surface ${off ? "line-through" : ""}`}>{l.title}</p>
                {l.objective && <p className="text-[11px] text-on-surface-variant">{l.objective}</p>}
                {l.review_flag && <p className="text-[11px] text-amber-300 mt-0.5">⚠ {l.review_flag}</p>}
              </div>
              <span className="shrink-0 text-[10px] uppercase tracking-wider text-on-surface-variant pt-0.5">{l.level}</span>
              <button
                onClick={() => onToggle(i)}
                disabled={busy}
                aria-label={`${off ? "Keep" : "Remove"} lesson ${l.title}`}
                className="shrink-0 p-0.5 text-on-surface-variant hover:text-red-400"
              >
                {off ? <Undo2 className="w-3.5 h-3.5" /> : <Trash2 className="w-3.5 h-3.5" />}
              </button>
            </li>
          )
        })}
      </ol>
      {plan.existing_lessons.length > 0 && (
        <p className="text-[11px] text-on-surface-variant">
          Already in this path: {plan.existing_lessons.join(" · ")}
        </p>
      )}
    </div>
  )
}

const GENERATION: Record<string, { label: string; cls: string }> = {
  pending: { label: "Not generated", cls: "bg-white/5 text-on-surface-variant" },
  generating: { label: "Generating", cls: "bg-sky-400/10 text-sky-300" },
  generated: { label: "Ready to review", cls: "bg-amber-400/10 text-amber-300" },
  failed: { label: "Failed", cls: "bg-red-400/10 text-red-300" },
}

function GenerationPill({ status }: { status?: string }) {
  const g = GENERATION[status ?? ""] ?? { label: "Draft", cls: "bg-amber-400/10 text-amber-300" }
  return (
    <span className={`shrink-0 inline-flex items-center gap-1 text-[10px] font-bold uppercase tracking-wider px-1.5 py-0.5 rounded ${g.cls}`}>
      {status === "generating" && <Loader2 className="w-2.5 h-2.5 animate-spin" />}
      {g.label}
    </span>
  )
}

const INPUT =
  "w-full bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-2.5 py-2 text-sm text-on-surface placeholder:text-on-surface-variant/60 focus:outline-none focus:border-primary/50"

function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="space-y-1">
      <span className="block text-[11px] text-on-surface-variant">{label}</span>
      {children}
    </div>
  )
}

/** One reusable lesson: collapsed to a line, expanded to what it covers and why it was offered. */
function LessonCard({ lesson, busy, onLink }: { lesson: LessonRow; busy: string | null; onLink: () => void }) {
  const [open, setOpen] = useState(false)
  return (
    <div className="rounded-lg border border-[#3a4a40]/25 bg-white/[0.025]">
      <div className="flex items-center gap-2 px-3 py-2.5">
        <button
          onClick={() => setOpen(!open)}
          aria-expanded={open}
          className="flex-1 min-w-0 flex items-center gap-2 text-left group"
        >
          <FileText className="w-4 h-4 shrink-0 text-on-surface-variant" />
          <span className="min-w-0">
            <span className="block text-sm text-on-surface truncate group-hover:text-primary" title={lesson.title}>
              {lesson.title}
            </span>
            <span className="block text-[11px] text-on-surface-variant truncate">
              Lesson{lesson.path ? ` · ${lesson.technology} › ${lesson.path}` : ""}
            </span>
          </span>
          <ChevronDown className={`w-4 h-4 shrink-0 text-on-surface-variant transition-transform ${open ? "rotate-180" : ""}`} />
        </button>
        <LinkButton onClick={onLink} disabled={busy === lesson.id} busy={busy === lesson.id}>Link</LinkButton>
      </div>
      {open && (
        <div className="px-3 pb-3 pt-0.5 space-y-2 border-t border-[#3a4a40]/20">
          <p className="pt-2 text-[12px] text-on-surface-variant leading-relaxed">
            {lesson.summary || "No summary written for this lesson."}
          </p>
          {lesson.matched.length > 0 && (
            <p className="text-[11px] text-on-surface-variant">
              Suggested because it mentions{" "}
              {lesson.matched.map((m) => (
                <span key={m} className="mx-0.5 px-1.5 py-0.5 rounded bg-primary/10 text-primary">{m}</span>
              ))}
            </p>
          )}
          <Link
            href={`/admin/content/${lesson.id}`}
            target="_blank"
            className="inline-flex items-center gap-1 text-xs text-primary hover:underline"
          >
            Open full lesson <ExternalLink className="w-3 h-3" />
          </Link>
        </div>
      )}
    </div>
  )
}

/** A whole technology / path: expanded, it lists what linking it would actually add. */
function CollectionCard({ c, skillName, confirming, busy, onAsk, onCancel, onConfirm }: {
  c: CollectionRow
  skillName: string
  confirming: boolean
  busy: string | null
  onAsk: () => void
  onCancel: () => void
  onConfirm: () => void
}) {
  const [open, setOpen] = useState(false)
  const more = c.lesson_count - c.sample.length
  return (
    <div className="rounded-lg border border-[#3a4a40]/25 bg-white/[0.025]">
      <div className="flex items-center gap-2 px-3 py-2.5">
        <button
          onClick={() => setOpen(!open)}
          aria-expanded={open}
          className="flex-1 min-w-0 flex items-center gap-2 text-left group"
        >
          <Layers className="w-4 h-4 shrink-0 text-on-surface-variant" />
          <span className="min-w-0">
            <span className="block text-sm text-on-surface truncate group-hover:text-primary">{c.name}</span>
            <span className="block text-[11px] text-on-surface-variant truncate">
              {c.kind === "technology" ? "Whole technology" : `Path in ${c.technology}`}
              {" · "}{c.lesson_count} lesson{c.lesson_count === 1 ? "" : "s"}
              {" · "}{c.published_count} published
            </span>
          </span>
          <ChevronDown className={`w-4 h-4 shrink-0 text-on-surface-variant transition-transform ${open ? "rotate-180" : ""}`} />
        </button>
        {!confirming && <LinkButton onClick={onAsk} disabled={busy !== null}>Link all</LinkButton>}
      </div>
      {(open || confirming) && (
        <div className="px-3 pb-3 pt-2 space-y-1.5 border-t border-[#3a4a40]/20">
          {c.sample.map((s) => (
            <div key={s.title} className="flex items-center gap-2">
              <span className="flex-1 min-w-0 text-[12px] text-on-surface-variant truncate">{s.title}</span>
              <StatusPill status={s.status} />
            </div>
          ))}
          {more > 0 && <p className="text-[11px] text-on-surface-variant">+ {more} more</p>}
        </div>
      )}
      {confirming && (
        <div className="mx-3 mb-3 rounded-md border border-amber-400/30 bg-amber-400/[0.06] p-2.5 space-y-2">
          <p className="text-[12px] text-amber-200">
            Link all {c.untagged_count} lesson{c.untagged_count === 1 ? "" : "s"} in {c.name} to {skillName}?
            Only do this if every lesson in it teaches this skill.
          </p>
          <div className="flex gap-2">
            <LinkButton onClick={onConfirm} disabled={busy === c.id} busy={busy === c.id}>
              Yes, link {c.untagged_count}
            </LinkButton>
            <button
              onClick={onCancel}
              disabled={busy === c.id}
              className="h-7 px-2.5 rounded-lg text-xs text-on-surface-variant hover:text-on-surface"
            >
              Cancel
            </button>
          </div>
        </div>
      )}
    </div>
  )
}

type Tone = "success" | "warning" | "info" | "danger"

const TONE: Record<Tone, string> = {
  success: "border-emerald-400/30 bg-emerald-400/[0.07] text-emerald-200",
  warning: "border-amber-400/30 bg-amber-400/[0.07] text-amber-200",
  info: "border-primary/30 bg-primary/[0.07] text-on-surface",
  danger: "border-red-400/30 bg-red-400/[0.07] text-red-200",
}
const TONE_ICON: Record<Tone, typeof Info> = {
  success: CheckCircle2, warning: AlertTriangle, info: Info, danger: AlertTriangle,
}

function Callout({ tone, title, children }: { tone: Tone; title?: string; children: ReactNode }) {
  const Icon = TONE_ICON[tone]
  return (
    <div role="status" className={`flex gap-2.5 rounded-xl border px-3 py-2.5 ${TONE[tone]}`}>
      <Icon className="w-4 h-4 shrink-0 mt-0.5" />
      <div className="space-y-0.5">
        {title && <p className="text-sm font-semibold">{title}</p>}
        <p className="text-[12px] opacity-90">{children}</p>
      </div>
    </div>
  )
}

function SectionTitle({ children }: { children: ReactNode }) {
  return <h3 className="text-[11px] font-bold uppercase tracking-wider text-on-surface-variant">{children}</h3>
}

function OptionCard({ step, title, hint, recommended, children }: {
  step: number; title: string; hint: string; recommended: boolean; children: ReactNode
}) {
  return (
    <section
      className={`rounded-xl border p-3.5 space-y-3 ${
        recommended ? "border-primary/40 bg-primary/[0.04]" : "border-[#3a4a40]/30"
      }`}
    >
      <header className="flex items-start gap-2.5">
        <span className="shrink-0 w-6 h-6 rounded-full bg-[#0f1714] border border-[#3a4a40]/40 text-[11px] font-bold text-on-surface flex items-center justify-center">
          {step}
        </span>
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2">
            <h3 className="text-sm font-semibold text-on-surface">{title}</h3>
            {recommended && (
              <span className="text-[10px] font-bold uppercase tracking-wider px-1.5 py-0.5 rounded bg-primary/15 text-primary">
                Recommended
              </span>
            )}
          </div>
          <p className="text-[11px] text-on-surface-variant">{hint}</p>
        </div>
      </header>
      <div className="space-y-2">{children}</div>
    </section>
  )
}

function StatusPill({ status }: { status: string }) {
  const live = status === "published"
  return (
    <span
      className={`shrink-0 text-[10px] font-bold uppercase tracking-wider px-1.5 py-0.5 rounded ${
        live ? "bg-emerald-400/10 text-emerald-300" : "bg-amber-400/10 text-amber-300"
      }`}
    >
      {live ? "Live" : "Draft"}
    </span>
  )
}

function LinkButton({ onClick, disabled, busy, children }: {
  onClick: () => void; disabled?: boolean; busy?: boolean; children: ReactNode
}) {
  return (
    <button
      onClick={onClick}
      disabled={disabled}
      className="shrink-0 inline-flex items-center gap-1 h-7 px-2.5 rounded-lg bg-primary-container text-on-primary-container text-xs font-bold hover:bg-primary transition-all disabled:opacity-50"
    >
      {busy ? <Loader2 className="w-3 h-3 animate-spin" /> : <Tag className="w-3 h-3" />}
      {children}
    </button>
  )
}
