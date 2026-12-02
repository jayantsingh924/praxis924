/*
 * Praxis924 — admin: Learning Path → Grounding & Authoring (dedicated page).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useCallback, useEffect, useRef, useState } from "react"
import Link from "next/link"
import { useParams, useRouter } from "next/navigation"
import {
  ArrowLeft,
  ArrowRight,
  ChevronRight,
  Loader2,
} from "lucide-react"
import { useFrameworkLessons } from "../_hooks/useFrameworkLessons"
import { useDataSources } from "../_hooks/useDataSources"
import { useResearch } from "../_hooks/useResearch"
import { ResearchPanel } from "../_components/ResearchPanel"
import { DataSourcesPanel } from "../_components/DataSourcesPanel"
import { SyllabusGenerator } from "../_components/SyllabusGenerator"
import { LessonIngestForm } from "../_components/LessonIngestForm"
import { isRunInFlight } from "../_lib/research-state"

/**
 * A FULL PAGE, not a drawer.
 *
 * This started life as a slide-over holding four unrelated tools, which had two costs. The small
 * one: a drawer is a poor home for a multi-step decision with status, counters and uploaded-file
 * lists. The large one: an action finishing inside a drawer left the admin holding a panel with
 * no obvious next step, so a completed research build read as "did that do anything?".
 *
 * A page can be linked to, reloaded, and — crucially — can BE the result surface for the actions
 * it hosts. Grounding actions therefore resolve here (status and counters update in place, with a
 * banner naming the outcome), while authoring actions navigate to what they created: a planned
 * syllabus goes to the lesson list, a hand-created lesson goes to that lesson.
 *
 * No backend behaviour changes here. Every panel is the same component the drawer used, driven by
 * the same hooks and the same endpoints.
 */
const AUTHORING_CARDS = [
  {
    key: "syllabus" as const,
    icon: "\u2728",
    title: "Generate syllabus",
    blurb: "Create your lesson structure with AI",
  },
  {
    key: "manual" as const,
    icon: "\uFF0B",
    title: "Add lesson",
    blurb: "Create one manually or import JSON",
  },
]

export default function GroundingAndAuthoringPage() {
  const params = useParams()
  const router = useRouter()
  const fwId = params.fwId as string

  const lessons = useFrameworkLessons(fwId)
  const ds = useDataSources(fwId)
  const research = useResearch(fwId)

  const [notice, setNotice] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  // Which authoring tool is revealed. Null = the page opens as two choices, not two forms.
  const [authoring, setAuthoring] = useState<"syllabus" | "manual" | null>(null)

  const report = useCallback((message: string) => {
    setNotice(message)
    // The result lives further down this page; scrolling to the top is where the banner is.
    window.scrollTo({ top: 0, behavior: "smooth" })
  }, [])

  // Same surface as `report`, but into the red error banner — a failed build is not a success
  // notice with different colouring, it needs the admin's attention and a reason.
  const reportError = useCallback((message: string) => {
    setError(message)
    window.scrollTo({ top: 0, behavior: "smooth" })
  }, [])

  // ── Research completion ───────────────────────────────────────────────────
  // Keyed off the RUN ID reaching a terminal status, not off observing a `building` state: a
  // build that finishes between two poll ticks would never be seen, and the admin would get
  // silence — the exact failure this page exists to remove.
  const pendingBuild = useRef<{ runIdAtClick: string | null } | null>(null)

  useEffect(() => {
    const pending = pendingBuild.current
    if (!pending) return
    const run = research.research?.latest_run
    if (!run || isRunInFlight(run.status)) return
    if (run.id === pending.runIdAtClick) return
    pendingBuild.current = null
    if (run.status === "failed") {
      // Surface the run's own error when the backend recorded one — "the build failed" with
      // no reason forces the admin to open Details and hunt through counters for a clue that
      // may not even be there (a network/provider failure shows up in `error`, not counters).
      reportError(run.error ? `Research build failed — ${run.error}` : "The research build failed — the run counters below show where it stopped.")
      return
    }
    const pack = research.verdict.pack
    const chunks = pack?.chunk_count ?? run.chunks_stored ?? 0
    report(
      `Research pack ready${pack?.pinned_version ? ` (pinned to ${pack.pinned_version})` : ""} — ` +
        `${chunks} evidence ${chunks === 1 ? "chunk" : "chunks"} available. ` +
        `Generate lessons from research below, or from the lesson list.`,
    )
  }, [research.research, research.verdict.pack, report, reportError])

  // ── Material completion ───────────────────────────────────────────────────
  // Fires when a source finishes INDEXING, not when the upload POST returns. "Uploaded" is not
  // the outcome an admin cares about; "usable for generation" is.
  const readyIds = useRef<Set<string> | null>(null)
  useEffect(() => {
    const ready = new Set(
      ds.dataSources
        .filter((d) => d.kind !== "research" && d.status === "ready")
        .map((d) => d.id),
    )
    if (readyIds.current === null) {
      readyIds.current = ready // first render is a baseline, never a completion
      return
    }
    const fresh = Array.from(ready).filter((id) => !readyIds.current!.has(id))
    readyIds.current = ready
    if (fresh.length === 0) return
    const src = ds.dataSources.find((d) => d.id === fresh[0])
    report(
      `Course material ready — “${src?.name ?? "upload"}” indexed with ${src?.chunk_count ?? 0} ` +
        `chunks and available for lesson generation.`,
    )
  }, [ds.dataSources, report])

  const buildWithReporting = useCallback(
    async (version?: string) => {
      pendingBuild.current = { runIdAtClick: research.research?.latest_run?.id ?? null }
      const run = await research.build(version)
      // Persist-once: a rebuild at the SAME version on a path that already has a ready pack
      // returns that pack's finished run and spends no provider quota (deliberate — it protects
      // Tavily/Jina spend). Nothing new will complete, so waiting for a completion would hang
      // silently. Say what happened instead.
      if (run && !isRunInFlight(run.status)) {
        pendingBuild.current = null
        const chunks = research.verdict.pack?.chunk_count ?? run.chunks_stored ?? 0
        report(
          `Research pack is already up to date — ${chunks} evidence ` +
            `${chunks === 1 ? "chunk" : "chunks"}. Nothing was rebuilt; pin a different version ` +
            `to build again.`,
        )
      }
      return run
    },
    [research, report],
  )

  // `/datasources` returns research packs alongside admin uploads, so this surface MUST filter:
  // listing a research pack under "Your course materials" claims the admin uploaded it, and the
  // panel would offer to delete it from there.
  const uploads = ds.dataSources.filter((d) => d.kind !== "research")

  const pathHref = `/admin/frameworks/${fwId}`
  const researchReady = research.verdict.state === "usable"
  const materialsReady = uploads.some((d) => d.status === "ready")

  // The whole grounding concept as ONE derived fact. Three states, each with its own strip —
  // this replaces the paragraphs that enumerated the combinations, and unlike prose it describes
  // THIS path rather than the feature in general.
  const flow = researchReady && materialsReady
    ? { chain: ["\ud83d\udcda Docs", "\ud83d\udcc1 Your materials"], out: "Combined grounding", tone: "text-emerald-300" }
    : researchReady
      ? { chain: ["\ud83d\udcda Docs"], out: "Research grounding", tone: "text-violet-300" }
      : materialsReady
        ? { chain: ["\ud83d\udcc1 Your materials"], out: "Your-material grounding", tone: "text-primary" }
        : { chain: [], out: "Standard generation", tone: "text-on-surface-variant" }

  return (
    <div className="max-w-3xl">
      <nav className="flex items-center gap-1.5 text-xs text-on-surface-variant">
        <Link href="/admin" className="hover:text-primary transition-colors">
          Content Library
        </Link>
        <ChevronRight className="w-3 h-3" />
        <Link href={pathHref} className="hover:text-primary transition-colors truncate max-w-[220px]">
          {lessons.framework?.name || "Learning Path"}
        </Link>
        <ChevronRight className="w-3 h-3" />
        <span className="text-on-surface">AI sources</span>
      </nav>

      <div className="mt-3 flex items-start justify-between gap-3 flex-wrap">
        <div className="min-w-0">
          <h1 className="text-2xl font-bold text-on-surface">AI sources</h1>
          <p className="mt-1 text-sm text-on-surface-variant">
            Choose what the AI can use when creating lessons.
          </p>
        </div>
        <Link
          href={pathHref}
          data-testid="back-to-path"
          className="h-10 px-4 inline-flex items-center gap-2 rounded-lg border border-[#3a4a40]/40 text-on-surface text-sm font-bold hover:border-primary/40 transition-all"
        >
          <ArrowLeft className="w-4 h-4" /> Back to lessons
        </Link>
      </div>

      {notice && (
        <div
          data-testid="grounding-notice"
          className="mt-4 rounded-lg bg-emerald-500/10 border border-emerald-500/20 p-3 text-sm text-emerald-200 flex items-start justify-between gap-3"
        >
          <span>{notice}</span>
          <button
            onClick={() => setNotice(null)}
            className="shrink-0 text-emerald-300/70 hover:text-emerald-200"
          >
            &#10005;
          </button>
        </div>
      )}
      {(error || ds.error || research.error) && (
        <div className="mt-4 rounded-lg bg-red-500/10 border border-red-500/20 p-3 text-sm text-red-300">
          {error || ds.error || research.error}
        </div>
      )}

      {/* Two source cards, side by side. Peers, because they are two optional inputs to one
          decision — stacking them full-width made each look like a workflow of its own. */}
      <div className="mt-6 grid gap-4 sm:grid-cols-2">
        <section
          data-testid="setup-research-section"
          className="rounded-xl border border-violet-500/20 bg-[#18221d] p-4"
        >
          <ResearchPanel research={{ ...research, build: buildWithReporting }} />
        </section>
        <section
          data-testid="setup-materials-section"
          className="rounded-xl border border-primary/20 bg-[#18221d] p-4"
        >
          <DataSourcesPanel
            dataSources={uploads}
            uploading={ds.uploading}
            onUpload={ds.upload}
            onDelete={ds.remove}
          />
        </section>
      </div>

      {/* What those two cards ADD UP TO, shown rather than explained. */}
      <div
        data-testid="grounding-both-together"
        className="mt-4 rounded-xl border border-[#3a4a40]/25 bg-[#141d19] px-4 py-3.5"
      >
        <div className="flex items-center gap-3 flex-wrap text-sm">
          {flow.chain.length > 0 ? (
            flow.chain.map((part, i) => (
              <span key={part} className="flex items-center gap-3">
                {i > 0 && <span className="text-on-surface-variant">&#65291;</span>}
                <span className="text-on-surface">{part}</span>
              </span>
            ))
          ) : (
            <span className="text-on-surface">&#129302; No sources</span>
          )}
          <ArrowRight className="w-4 h-4 text-on-surface-variant" />
          <span data-testid="grounding-outcome" className={`font-bold ${flow.tone}`}>
            {flow.out}
          </span>
          <ArrowRight className="w-4 h-4 text-on-surface-variant" />
          <span className="text-on-surface-variant">&#10024; Lesson</span>
        </div>
        {researchReady && materialsReady && (
          <p className="mt-2 text-xs text-on-surface-variant">
            Official documentation takes priority where the two disagree.
          </p>
        )}
      </div>

      <hr className="mt-8 border-[#3a4a40]/25" />

      {/* Authoring: two action cards. Each reveals its tool on click, so the page opens as two
          choices rather than two forms. */}
      <section data-testid="setup-authoring-section" className="mt-6">
        <h2 className="text-xl font-bold text-on-surface">Create lessons</h2>
        <p className="mt-1 text-sm text-on-surface-variant">
          Build this path&apos;s lesson structure. Content is generated later, from the sources
          above.
        </p>

        <div className="mt-4 grid gap-4 sm:grid-cols-2">
          {AUTHORING_CARDS.map((card) => (
            <button
              key={card.key}
              onClick={() => setAuthoring((cur) => (cur === card.key ? null : card.key))}
              data-testid={`authoring-card-${card.key}`}
              aria-expanded={authoring === card.key}
              className={`rounded-xl border p-4 text-left transition-all ${
                authoring === card.key
                  ? "border-primary/60 bg-[#1d2a23]"
                  : "border-[#3a4a40]/25 bg-[#18221d] hover:border-primary/40"
              }`}
            >
              <p className="text-lg">{card.icon}</p>
              <p className="mt-1 text-sm font-bold text-on-surface">{card.title}</p>
              <p className="mt-0.5 text-xs text-on-surface-variant">{card.blurb}</p>
            </button>
          ))}
        </div>

        {authoring === "syllabus" && (
          <div className="mt-4 rounded-xl border border-primary/25 bg-[#18221d] p-5">
            <SyllabusGenerator
              frameworkName={lessons.framework?.name}
              onGenerate={async (payload) => {
                await lessons.generateSyllabus(payload)
                router.push(pathHref)
              }}
            />
          </div>
        )}
        {authoring === "manual" && (
          <div className="mt-4 rounded-xl border border-[#3a4a40]/25 bg-[#18221d] p-5">
            <LessonIngestForm fwId={fwId} onError={setError} />
          </div>
        )}
      </section>

      {(lessons.loading || research.loading) && (
        <div className="mt-6 flex justify-center">
          <Loader2 className="w-5 h-5 animate-spin text-primary" />
        </div>
      )}
    </div>
  )
}
