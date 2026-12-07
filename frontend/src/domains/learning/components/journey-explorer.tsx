// Praxis924 — The Journey Explorer (fold 2, ADR 0031 Am.3/Am.4). © 2026 Jayant Singh. Licensed under the MIT License; see LICENSE.
"use client"

/**
 * Fold 2: the whole road, start to end.
 *
 * Fold 1 answers "where am I becoming better?" in six stops. This answers everything a
 * learner actually means when they open a page called Your Journey — what I finished,
 * what is next, how much is left, can I jump anywhere, what does a milestone prove.
 * ADR 0031 Am.3: a responsibility split is not automatically a workflow split.
 *
 * Rules it is bound by:
 * - EXHAUSTIVE by design. The story's caps (CL-4) govern fold 1 ONLY (Am.3 R4).
 * - Progress bars are NAVIGATION METADATA here, never motivation (Am.3 R3), so
 *   single-home IA survives: no percentage ever appears in the hero.
 * - A milestone is the owner-authored identity line — the capability the path proves.
 *   No line ⇒ no milestone. Never an invented label like "Foundation Complete".
 * - Motion is subtle and purposeful: it shows structure changing, it never decorates.
 *   All of it is off under `prefers-reduced-motion`.
 */
import { useCallback, useEffect, useMemo, useRef, useState } from "react"
import Link from "next/link"
import { ChevronRight, Check, Lock } from "lucide-react"
import { PathNode, LessonNode } from "../lib/journey-explorer-model"

function LessonRow({ lesson, dim }: { lesson: LessonNode; dim: boolean }) {
  const body = (
    <>
      <span className={`w-4 shrink-0 text-[11px] ${lesson.completed ? "text-primary" : "text-on-surface-variant/40"}`}>
        {lesson.completed ? "✓" : "○"}
      </span>
      <span className={`flex-1 ${lesson.completed ? "text-on-surface-variant/70" : "text-on-surface/90"}`}>
        {lesson.title}
      </span>
      {lesson.tag && (
        <span className="hidden sm:inline text-[10px] uppercase tracking-wider text-on-surface-variant/40 shrink-0">
          {lesson.tag}
        </span>
      )}
    </>
  )
  const cls = "flex items-baseline gap-3 py-[7px] text-[14px] leading-snug transition-colors"
  // Every published lesson is a link, including one in a path the learner has not
  // reached. The lock marker states SEQUENCE — "this is not where you are" — it does
  // not forbid navigation, and the product has no such restriction anyway: the Library
  // opens any published lesson. An earlier version made these plain text, which
  // invented a rule that does not exist and broke "can I jump to another chapter".
  // Only a lesson with no id is unlinkable, because there is genuinely nothing to open.
  if (!lesson.lessonId) return <div className={`${cls} opacity-60`}>{body}</div>
  return (
    <Link href={`/learn/lessons/${lesson.lessonId}`}
          className={`${cls} hover:text-primary rounded-sm focus-visible:outline focus-visible:outline-1 focus-visible:outline-primary/60 ${dim ? "opacity-70 hover:opacity-100" : ""}`}>
      {body}
    </Link>
  )
}

function PathRow({ node, expanded, onToggle }: { node: PathNode; expanded: boolean; onToggle: () => void }) {
  const bodyRef = useRef<HTMLDivElement>(null)
  const [h, setH] = useState(0)
  // Height is measured so the expand transition animates to the real content height —
  // `auto` cannot be transitioned, and a fixed max-height either clips a long path or
  // makes a short one feel slow.
  useEffect(() => {
    if (bodyRef.current) setH(bodyRef.current.scrollHeight)
  }, [expanded, node.lessons.length])

  const pct = node.total ? Math.round((node.done / node.total) * 100) : 0
  const isCurrent = node.state === "current"
  const isDone = node.state === "completed"
  const isLocked = node.state === "locked"

  return (
    <div id={`path-${node.slug}`} data-explorer-path={node.slug} data-state={node.state} className="scroll-mt-24">
      {/* A disclosure, spelled out: the button owns the panel, and the path name is a
          real heading so the explorer is navigable by heading rather than by tabbing
          through every lesson link. */}
      <h3 className="m-0 font-normal">
      <button
        onClick={onToggle}
        aria-expanded={expanded}
        aria-controls={`panel-${node.slug}`}
        className={`w-full text-left flex items-start gap-3 py-3.5 group transition-colors rounded-sm
                    focus-visible:outline focus-visible:outline-1 focus-visible:outline-offset-2
                    focus-visible:outline-primary/60
                    ${isLocked ? "opacity-70 hover:opacity-100" : ""}`}
      >
        <span
          className={`mt-[3px] w-[18px] h-[18px] shrink-0 rounded-full flex items-center justify-center transition-all
                      ${isDone ? "bg-progress-done text-on-progress-done"
                        : isCurrent ? "bg-primary text-on-progress-done j-pulse"
                        : "border border-on-surface-variant/35 text-on-surface-variant/50"}`}
        >
          {isDone ? <Check size={11} strokeWidth={3} aria-hidden /> : isLocked ? <Lock size={9} aria-hidden /> : null}
          <span className="sr-only">{isDone ? "Completed. " : isCurrent ? "Current. " : "Not reached yet. "}</span>
        </span>

        <span className="flex-1 min-w-0">
          <span className="flex items-baseline gap-2 flex-wrap">
            <span className={`font-narrative text-[17px] leading-tight ${isCurrent ? "text-on-surface" : "text-on-surface/85"}`}>
              {node.name}
            </span>
            {isCurrent && (
              <span className="text-[10px] uppercase tracking-[0.16em] text-primary/90">you are here</span>
            )}
          </span>

          {/* Navigation metadata: where this path stands, so the learner can choose. */}
          <span className="flex items-center gap-2.5 mt-2">
            <span className="h-[3px] flex-1 max-w-[190px] rounded-full bg-track overflow-hidden">
              <span
                className={`block h-full rounded-full transition-[width] duration-700 ease-out
                            ${isDone ? "bg-progress-done" : "bg-primary/80"}`}
                style={{ width: `${pct}%` }}
              />
            </span>
            <span aria-hidden className="text-[11px] tabular-nums text-on-surface-variant/50 shrink-0">
              {node.done}/{node.total}
            </span>
            <span className="sr-only">{node.done} of {node.total} lessons done.</span>
          </span>

          {/* The milestone this path proves — owner-authored, or silence. */}
          {node.milestone && isDone && (
            <span className="flex items-baseline gap-2 mt-2 text-[12.5px] text-primary/75">
              <span aria-hidden>★</span><span className="sr-only">Milestone: </span>
              <span className="font-narrative italic">{node.milestone}</span>
            </span>
          )}
          {!isDone && node.identityFuture && (
            <span className="block mt-1.5 font-narrative text-[13px] text-on-surface-variant/55">{node.identityFuture}</span>
          )}
        </span>

        <ChevronRight
          size={15}
          aria-hidden
          className={`mt-1.5 shrink-0 text-on-surface-variant/45 transition-transform duration-300
                      ${expanded ? "rotate-90" : ""} group-hover:text-on-surface-variant/80`}
        />
      </button>
      </h3>

      <div
        id={`panel-${node.slug}`}
        role="region"
        aria-label={`Lessons in ${node.name}`}
        // `inert`, not `hidden`. `hidden` applies display:none, which both kills the
        // height transition (you cannot animate out of display:none) and makes
        // scrollHeight measure 0, so the panel would expand to nothing. `inert` takes
        // the collapsed lessons out of the tab order and the accessibility tree while
        // leaving them measurable and animatable.
        inert={!expanded}
        className="overflow-hidden transition-[height,opacity] duration-300 ease-out"
        style={{ height: expanded ? h : 0, opacity: expanded ? 1 : 0 }}
      >
        <div ref={bodyRef} className="pl-[30px] pb-3 border-l border-track ml-[8px]">
          {node.lessons.length === 0 ? (
            <p className="text-[13px] text-on-surface-variant/45 py-2">No lessons published here yet.</p>
          ) : (
            node.lessons.map((l) => <LessonRow key={l.id} lesson={l} dim={isLocked} />)
          )}
        </div>
      </div>
    </div>
  )
}

export function JourneyExplorer({
  nodes,
  focusSlug,
  onFocusHandled,
}: {
  nodes: PathNode[]
  /** A slug the calendar asked us to reveal — expand it and scroll it into view. */
  focusSlug?: string | null
  onFocusHandled?: () => void
}) {
  // The current path opens by default. Everything else stays shut: an explorer that
  // dumps every lesson on arrival is the syllabus wall this page already escaped once.
  const currentSlug = useMemo(() => nodes.find((n) => n.state === "current")?.slug, [nodes])
  const [open, setOpen] = useState<Set<string>>(() => new Set(currentSlug ? [currentSlug] : []))

  // The current path opens ONCE, the first time we know which one it is. The previous
  // version re-opened it whenever the set was empty — so a learner who deliberately
  // collapsed their current chapter had it spring back open on the next update. A
  // default is a starting state; re-applying it is overriding the learner.
  const defaultApplied = useRef(false)
  useEffect(() => {
    if (defaultApplied.current || !currentSlug) return
    defaultApplied.current = true
    setOpen((s) => (s.has(currentSlug) ? s : new Set(s).add(currentSlug)))
  }, [currentSlug])

  const toggle = useCallback((slug: string) => {
    setOpen((s) => {
      const next = new Set(s)
      if (next.has(slug)) next.delete(slug)
      else next.add(slug)
      return next
    })
  }, [])

  // Deep link: /journey#path-<slug> opens that path and scrolls to it. Every path row
  // carries a stable id, so a link into a specific chapter is shareable — otherwise the
  // anchor lands on a collapsed row and looks broken.
  //
  // It listens for `hashchange` as well as running on mount, because those are two
  // different journeys to the same URL. Arriving fresh remounts the component; following
  // a link while already ON the page changes only the hash, so nothing remounts and a
  // mount-only effect silently does nothing. Production acceptance caught exactly that:
  // the deep link worked from a new tab and not from the page itself.
  useEffect(() => {
    let timer = 0
    const reveal = () => {
      const hash = window.location.hash
      if (!hash.startsWith("#path-")) return
      const slug = decodeURIComponent(hash.slice(6))
      if (!nodes.some((n) => n.slug === slug)) return
      setOpen((s) => new Set(s).add(slug))
      window.clearTimeout(timer)
      timer = window.setTimeout(() => {
        const el = document.getElementById(`path-${slug}`)
        const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches
        el?.scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "center" })
      }, 120)
    }
    reveal()
    window.addEventListener("hashchange", reveal)
    return () => { window.clearTimeout(timer); window.removeEventListener("hashchange", reveal) }
  }, [nodes])

  // Calendar → explorer navigation (Am.3 R2: the calendar is navigation, not decoration).
  useEffect(() => {
    if (!focusSlug) return
    setOpen((s) => new Set(s).add(focusSlug))
    const el = document.getElementById(`path-${focusSlug}`)
    if (el) {
      const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches
      el.scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "center" })
      el.classList.add("j-flash")
      window.setTimeout(() => el.classList.remove("j-flash"), 1400)
      // Move focus too, not only the scroll position. A keyboard user who selects a
      // date would otherwise be scrolled somewhere while their focus stayed behind in
      // the calendar, and their next Tab would jump back up the page.
      el.querySelector<HTMLButtonElement>("button")?.focus({ preventScroll: true })
    }
    onFocusHandled?.()
  }, [focusSlug, onFocusHandled])

  return (
    <section aria-label="The whole journey" className="divide-y divide-track-dim">
      {nodes.map((n) => (
        <PathRow key={n.slug} node={n} expanded={open.has(n.slug)} onToggle={() => toggle(n.slug)} />
      ))}
      <style>{`
        .j-pulse { animation: j-pulse 3.6s ease-in-out infinite; }
        @keyframes j-pulse {
          0%,100% { box-shadow: 0 0 0 0 rgba(16,224,160,.30); }
          50%     { box-shadow: 0 0 0 6px rgba(16,224,160,0); }
        }
        .j-flash { animation: j-flash 1.4s ease-out; }
        @keyframes j-flash {
          0%   { background: rgba(16,224,160,.10); }
          100% { background: transparent; }
        }
        @media (prefers-reduced-motion: reduce) {
          .j-pulse, .j-flash { animation: none; }
        }
      `}</style>
    </section>
  )
}
