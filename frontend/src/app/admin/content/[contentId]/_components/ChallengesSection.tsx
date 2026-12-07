/*
 * Praxis924 — admin: coding-challenge review + regenerate (persist-once, admin-triggered refresh).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useState } from "react"
import { RotateCw, ChevronDown, ChevronUp, Loader2, Code2 } from "lucide-react"
import { adminService } from "@/domains/curriculum/api/admin-service"
import { ChallengeSummary, ChallengeFull } from "@/domains/curriculum/types"
import { extractError } from "@/shared/api/errors"

const DIFFICULTY_STYLES: Record<string, string> = {
  Easy: "bg-emerald-500/10 text-emerald-300",
  Medium: "bg-amber-500/10 text-amber-300",
  Hard: "bg-rose-500/10 text-rose-300",
}

function DifficultyPill({ difficulty }: { difficulty: string }) {
  return (
    <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${DIFFICULTY_STYLES[difficulty] || "bg-[#233029] text-on-surface-variant"}`}>
      {difficulty}
    </span>
  )
}

export function ChallengesSection({ anchorId, contentId }: { anchorId: string; contentId: string }) {
  const [loaded, setLoaded] = useState(false)
  const [loading, setLoading] = useState(false)
  const [challenges, setChallenges] = useState<ChallengeSummary[]>([])
  const [error, setError] = useState<string | null>(null)
  const [regenAllBusy, setRegenAllBusy] = useState(false)
  const [expandedId, setExpandedId] = useState<string | null>(null)
  const [fullById, setFullById] = useState<Record<string, ChallengeFull>>({})
  const [rowBusy, setRowBusy] = useState<Record<string, "load" | "regen" | undefined>>({})

  const load = async () => {
    setLoading(true)
    setError(null)
    try {
      const rows = await adminService.listChallenges(contentId)
      setChallenges(rows)
      setLoaded(true)
    } catch (err) {
      setError(extractError(err, "Could not load coding challenges"))
    } finally {
      setLoading(false)
    }
  }

  const toggleExpand = async (challengeId: string) => {
    if (expandedId === challengeId) {
      setExpandedId(null)
      return
    }
    setExpandedId(challengeId)
    if (fullById[challengeId]) return
    setRowBusy((b) => ({ ...b, [challengeId]: "load" }))
    setError(null)
    try {
      const full = await adminService.getChallenge(contentId, challengeId)
      setFullById((m) => ({ ...m, [challengeId]: full }))
    } catch (err) {
      setError(extractError(err, "Could not load the full problem"))
    } finally {
      setRowBusy((b) => ({ ...b, [challengeId]: undefined }))
    }
  }

  const regenerateAll = async () => {
    if (!confirm("Regenerate the entire challenge list? This deletes the current questions and any learner attempts against them.")) return
    setRegenAllBusy(true)
    setError(null)
    try {
      const rows = await adminService.regenerateChallenges(contentId)
      setChallenges(rows)
      setFullById({})
      setExpandedId(null)
    } catch (err) {
      setError(extractError(err, "Could not regenerate the challenge list"))
    } finally {
      setRegenAllBusy(false)
    }
  }

  const regenerateOne = async (challengeId: string) => {
    setRowBusy((b) => ({ ...b, [challengeId]: "regen" }))
    setError(null)
    try {
      const full = await adminService.regenerateChallenge(contentId, challengeId)
      setFullById((m) => ({ ...m, [challengeId]: full }))
      setChallenges((prev) =>
        prev.map((c) => (c.id === challengeId ? { ...c, title: full.title, difficulty: full.difficulty, topics: full.topics, blurb: full.blurb } : c)),
      )
      setExpandedId(challengeId)
    } catch (err) {
      setError(extractError(err, "Could not regenerate this challenge"))
    } finally {
      setRowBusy((b) => ({ ...b, [challengeId]: undefined }))
    }
  }

  return (
    <section id={anchorId} className="scroll-mt-32 space-y-4">
      <div className="flex items-center justify-between gap-3 flex-wrap">
        <h2 className="text-lg font-bold text-on-surface flex items-center gap-2">
          <Code2 className="w-4.5 h-4.5" /> Coding Challenges{loaded ? ` (${challenges.length})` : ""}
        </h2>
        <div className="flex items-center gap-2">
          {!loaded && (
            <button
              onClick={load}
              disabled={loading}
              className="h-9 px-3 inline-flex items-center gap-1.5 rounded-lg bg-primary-container text-on-primary-container text-sm font-bold hover:bg-primary transition-all disabled:opacity-60"
            >
              {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Code2 className="w-4 h-4" />}
              {loading ? "Loading…" : "Load challenges"}
            </button>
          )}
          {loaded && challenges.length > 0 && (
            <button
              onClick={regenerateAll}
              disabled={regenAllBusy}
              className="h-9 px-3 inline-flex items-center gap-1.5 rounded-lg border border-[#3a4a40]/30 text-on-surface-variant text-sm font-bold hover:text-primary hover:border-primary/40 transition-all disabled:opacity-60"
              title="Discard the whole list and generate a fresh one"
            >
              {regenAllBusy ? <Loader2 className="w-4 h-4 animate-spin" /> : <RotateCw className="w-4 h-4" />}
              {regenAllBusy ? "Regenerating…" : "Regenerate all"}
            </button>
          )}
        </div>
      </div>

      {!loaded && !loading && (
        <p className="text-sm text-on-surface-variant">
          Loaded on demand — first load generates the question list with AI (persisted; free on every later view).
        </p>
      )}

      {error && <div className="rounded-lg bg-red-500/10 border border-red-500/20 p-3 text-sm text-red-400">{error}</div>}

      {loaded && challenges.length === 0 && !error && (
        <p className="text-sm text-on-surface-variant">No challenges were generated for this lesson.</p>
      )}

      {loaded && challenges.length > 0 && (
        <div className="space-y-3">
          {challenges.map((c) => {
            const expanded = expandedId === c.id
            const busy = rowBusy[c.id]
            const full = fullById[c.id]
            return (
              <div key={c.id} className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-4">
                <div className="flex items-start justify-between gap-2">
                  <button onClick={() => toggleExpand(c.id)} className="flex-1 min-w-0 text-left">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-sm font-semibold text-on-surface">{c.title}</span>
                      <DifficultyPill difficulty={c.difficulty} />
                      {c.topics.map((t) => (
                        <span key={t} className="text-[10px] px-2 py-0.5 rounded-full bg-[#233029] text-on-surface-variant">{t}</span>
                      ))}
                    </div>
                    <p className="mt-1.5 text-xs text-on-surface-variant">{c.blurb}</p>
                  </button>
                  <div className="flex items-center gap-1 shrink-0">
                    <button
                      onClick={() => regenerateOne(c.id)}
                      disabled={busy !== undefined}
                      className="p-1.5 rounded-lg text-on-surface-variant hover:text-primary hover:bg-primary/10 transition-colors disabled:opacity-50"
                      title="Regenerate this challenge"
                    >
                      {busy === "regen" ? <Loader2 className="w-4 h-4 animate-spin" /> : <RotateCw className="w-4 h-4" />}
                    </button>
                    <button
                      onClick={() => toggleExpand(c.id)}
                      className="p-1.5 rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-[#233029] transition-colors"
                      title={expanded ? "Collapse" : "View full problem"}
                    >
                      {expanded ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                    </button>
                  </div>
                </div>

                {expanded && (
                  <div className="mt-3 pt-3 border-t border-[#3a4a40]/20">
                    {busy === "load" && !full && (
                      <div className="flex items-center gap-2 text-sm text-on-surface-variant">
                        <Loader2 className="w-4 h-4 animate-spin" /> Generating the full problem…
                      </div>
                    )}
                    {full && (
                      <div className="space-y-2 text-sm">
                        <p className="text-on-surface whitespace-pre-wrap">{full.description}</p>
                        {full.examples.length > 0 && (
                          <div className="space-y-1">
                            {full.examples.map((ex, i) => (
                              <p key={i} className="text-xs text-on-surface-variant font-mono">
                                Input: {ex.input} → Output: {ex.output}{ex.explanation ? ` (${ex.explanation})` : ""}
                              </p>
                            ))}
                          </div>
                        )}
                        {full.constraints.length > 0 && (
                          <p className="text-xs text-on-surface-variant">Constraints: {full.constraints.join("; ")}</p>
                        )}
                        {full.starting_code && (
                          <pre className="p-3 bg-[#0f1714] border border-[#3a4a40]/20 rounded-lg text-xs font-mono text-on-surface-variant whitespace-pre-wrap overflow-auto">
                            {full.starting_code}
                          </pre>
                        )}
                      </div>
                    )}
                  </div>
                )}
              </div>
            )
          })}
        </div>
      )}
    </section>
  )
}
