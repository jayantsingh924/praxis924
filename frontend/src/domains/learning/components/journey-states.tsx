// Praxis924 — the Journey's loading, empty and error states. © 2026 Jayant Singh. Licensed under the MIT License; see LICENSE.
"use client"

/**
 * Three states this page previously handled with one centred spinner.
 *
 * The spinner was honest but uninformative: a learner whose roadmap has never been
 * built waited on it forever, and a failed fetch left the explorer rendering "0 of 0
 * lessons" — a number that reads like a fact about the learner when it is really a
 * fact about the request. Each state below says which of the three it is.
 *
 * Article V applies here as much as anywhere: an empty journey says it is empty and
 * offers the one action that fixes it. It never invents encouragement.
 */
import { RefreshCw, AlertCircle } from "lucide-react"

/** Skeleton for fold 2 — the story can render the moment learner state lands, so only
 *  the explorer waits on /roadmap. Mirrors the real row rhythm so nothing jumps. */
export function ExplorerSkeleton() {
  return (
    <div aria-hidden className="divide-y divide-track-dim">
      {[0, 1, 2, 3].map((i) => (
        <div key={i} className="flex items-start gap-3 py-3.5" style={{ opacity: 1 - i * 0.18 }}>
          <span className="mt-[3px] w-[18px] h-[18px] shrink-0 rounded-full bg-track j-shimmer" />
          <span className="flex-1 min-w-0">
            <span className="block h-[15px] w-[46%] rounded bg-track j-shimmer" />
            <span className="block h-[3px] w-[190px] rounded-full bg-track mt-3 j-shimmer" />
            <span className="block h-[11px] w-[62%] rounded bg-track-dim mt-3 j-shimmer" />
          </span>
        </div>
      ))}
      <style>{`
        .j-shimmer{animation:j-shimmer 1.6s ease-in-out infinite}
        @keyframes j-shimmer{0%,100%{opacity:.55}50%{opacity:.95}}
        @media (prefers-reduced-motion: reduce){.j-shimmer{animation:none}}
      `}</style>
    </div>
  )
}

/** No roadmap yet. Not a failure — a learner who has never had one built. */
export function ExplorerEmpty({ onBuild, busy }: { onBuild: () => void; busy: boolean }) {
  return (
    <div className="py-10 max-w-[46ch]">
      <p className="font-narrative text-[17px] text-on-surface m-0">Your road hasn&rsquo;t been mapped yet.</p>
      <p className="text-[14px] text-on-surface-variant/70 mt-2 leading-relaxed">
        Once it is, every path and lesson appears here — finished, current and still ahead.
      </p>
      <button
        onClick={onBuild}
        disabled={busy}
        className="inline-flex items-center gap-2 mt-5 text-[14px] text-primary font-medium
                   border-b border-primary/40 pb-0.5 hover:border-primary transition-colors
                   disabled:opacity-45 rounded-sm focus-visible:outline focus-visible:outline-1
                   focus-visible:outline-offset-4 focus-visible:outline-primary/60"
      >
        <RefreshCw className={`w-3.5 h-3.5 ${busy ? "animate-spin" : ""}`} aria-hidden />
        {busy ? "Mapping your road…" : "Map my road"}
      </button>
    </div>
  )
}

/** The request failed. Says so, and offers the retry — never silently shows zeros. */
export function ExplorerError({ onRetry, busy }: { onRetry: () => void; busy: boolean }) {
  return (
    <div role="alert" className="py-10 max-w-[46ch]">
      <p className="flex items-center gap-2 font-narrative text-[17px] text-on-surface m-0">
        <AlertCircle className="w-4 h-4 text-tertiary" aria-hidden />
        We couldn&rsquo;t load your road.
      </p>
      <p className="text-[14px] text-on-surface-variant/70 mt-2 leading-relaxed">
        Your progress is safe — this is only the view. Nothing here is missing from your record.
      </p>
      <button
        onClick={onRetry}
        disabled={busy}
        className="inline-flex items-center gap-2 mt-5 text-[14px] text-primary font-medium
                   border-b border-primary/40 pb-0.5 hover:border-primary transition-colors
                   disabled:opacity-45 rounded-sm focus-visible:outline focus-visible:outline-1
                   focus-visible:outline-offset-4 focus-visible:outline-primary/60"
      >
        <RefreshCw className={`w-3.5 h-3.5 ${busy ? "animate-spin" : ""}`} aria-hidden />
        {busy ? "Trying again…" : "Try again"}
      </button>
    </div>
  )
}

/** Fold 1 could not be built — learner state itself failed. The page has no story to
 *  tell, so it says that rather than spinning forever. */
export function StoryUnavailable({ onRetry }: { onRetry: () => void }) {
  return (
    <div role="alert" className="py-16 max-w-[48ch]">
      <p className="font-narrative text-[22px] text-on-surface m-0">Your journey is here — we just can&rsquo;t reach it.</p>
      <p className="text-[14.5px] text-on-surface-variant/70 mt-3 leading-relaxed">
        Nothing has been lost. Refresh, or try again in a moment.
      </p>
      <button
        onClick={onRetry}
        className="inline-flex items-center gap-2 mt-6 text-[15px] text-primary font-semibold
                   border-b border-primary/40 pb-0.5 hover:border-primary transition-colors rounded-sm
                   focus-visible:outline focus-visible:outline-1 focus-visible:outline-offset-4
                   focus-visible:outline-primary/60"
      >
        <RefreshCw className="w-4 h-4" aria-hidden />
        Try again
      </button>
    </div>
  )
}
