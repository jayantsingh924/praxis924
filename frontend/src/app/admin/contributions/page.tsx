/*
 * Praxis924 — admin: lesson contribution review queue.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect, useState } from "react"
import { CheckCircle2, XCircle, Loader2, Eye, EyeOff, ChevronDown, AlertCircle } from "lucide-react"
import { contributionService, ContributionDetailOut } from "@/domains/community/api/contribution-service"
// Admin surface → admin endpoints only: the learner listing now hides technologies with no
// published lessons, which would wrongly hide valid unpublished approval targets here.
import { adminService } from "@/domains/curriculum/api/admin-service"
import type { Technology, Framework } from "@/domains/curriculum/types"

const STATUS_TABS = ["pending", "approved", "rejected", "all"] as const
type StatusTab = (typeof STATUS_TABS)[number]

export default function AdminContributionsPage() {
  const [tab, setTab] = useState<StatusTab>("pending")
  const [items, setItems] = useState<ContributionDetailOut[]>([])
  const [loading, setLoading] = useState(true)
  const [expanded, setExpanded] = useState<string | null>(null)
  const [acting, setActing] = useState<string | null>(null)
  const [feedback, setFeedback] = useState<Record<string, string>>({})
  // Per-item framework lists: a single shared list meant picking a technology
  // on one contribution silently replaced every other row's dropdown options.
  const [frameworks, setFrameworks] = useState<Record<string, Framework[]>>({})
  const [approveTarget, setApproveTarget] = useState<Record<string, string>>({})
  const [techs, setTechs] = useState<Technology[]>([])
  const [techFilter, setTechFilter] = useState<Record<string, string>>({})
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    // active flag: a slow earlier tab's response must not overwrite the
    // currently selected tab's list.
    let active = true
    setLoading(true)
    contributionService
      .listAll(tab)
      .then((data) => { if (active) { setItems(data); setError(null) } })
      .catch(() => { if (active) setError("Failed to load.") })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [tab])
  useEffect(() => { adminService.listTechnologies().then(setTechs).catch(() => {}) }, [])

  const loadFrameworks = async (techId: string, id: string) => {
    // Changing technology invalidates the previously chosen framework.
    setTechFilter((prev) => ({ ...prev, [id]: techId }))
    setApproveTarget((prev) => ({ ...prev, [id]: "" }))
    const fws = await adminService.listFrameworks(techId).catch(() => [] as Framework[])
    setFrameworks((prev) => ({ ...prev, [id]: fws }))
  }

  const approve = async (id: string) => {
    const fwId = approveTarget[id]
    if (!fwId) { setError("Please select a framework before approving."); return }
    setActing(id); setError(null)
    try {
      const updated = await contributionService.approve(id, fwId, feedback[id])
      setItems((prev) => prev.map((i) => i.id === id ? { ...i, ...updated } : i))
    } catch { setError("Approval failed.") } finally { setActing(null) }
  }

  const reject = async (id: string) => {
    setActing(id); setError(null)
    try {
      const updated = await contributionService.reject(id, feedback[id])
      setItems((prev) => prev.map((i) => i.id === id ? { ...i, ...updated } : i))
    } catch { setError("Rejection failed.") } finally { setActing(null) }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-on-surface">Lesson Contributions</h1>
        <p className="text-on-surface-variant text-sm mt-1">Review community-submitted lessons and approve or reject them.</p>
      </div>

      {/* Status tabs */}
      <div className="flex gap-1 bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-1 w-fit">
        {STATUS_TABS.map((s) => (
          <button
            key={s}
            onClick={() => setTab(s)}
            className={`px-4 py-1.5 rounded-lg text-sm font-bold capitalize transition-colors ${
              tab === s ? "bg-primary/20 text-primary" : "text-on-surface-variant hover:text-on-surface"
            }`}
          >
            {s}
          </button>
        ))}
      </div>

      {error && (
        <div className="flex items-center gap-2 rounded-lg bg-red-500/10 border border-red-500/20 p-3 text-sm text-red-400">
          <AlertCircle className="w-4 h-4 shrink-0" /> {error}
        </div>
      )}

      {loading ? (
        <div className="flex justify-center py-16"><Loader2 className="w-6 h-6 animate-spin text-primary" /></div>
      ) : items.length === 0 ? (
        <p className="text-center py-12 text-on-surface-variant text-sm">No {tab} contributions.</p>
      ) : (
        <div className="space-y-3">
          {items.map((item) => {
            const isExpanded = expanded === item.id
            const isPending = item.status === "pending"
            return (
              <div key={item.id} className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl overflow-hidden">
                {/* Header */}
                <div className="p-4 flex items-start justify-between gap-3">
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center gap-2 flex-wrap">
                      <h3 className="font-bold text-on-surface">{item.title}</h3>
                      <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full capitalize ${
                        item.status === "approved" ? "bg-emerald-500/10 text-emerald-300" :
                        item.status === "rejected" ? "bg-red-500/10 text-red-400" :
                        "bg-amber-500/10 text-amber-300"
                      }`}>{item.status}</span>
                      <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-primary/10 text-primary capitalize">{item.level}</span>
                    </div>
                    {item.topic && <p className="text-xs text-on-surface-variant mt-0.5">{item.topic}</p>}
                    <p className="text-xs text-on-surface-variant mt-1">
                      Submitted {new Date(item.created_at).toLocaleDateString()}
                      {item.review_feedback && ` · Feedback: ${item.review_feedback}`}
                    </p>
                  </div>
                  <button
                    onClick={() => setExpanded(isExpanded ? null : item.id)}
                    className="shrink-0 p-2 rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-[#233029] transition-colors"
                    title={isExpanded ? "Collapse" : "Preview content"}
                  >
                    {isExpanded ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                  </button>
                </div>

                {/* Content preview */}
                {isExpanded && (
                  <div className="border-t border-[#3a4a40]/20 px-4 py-3">
                    <pre className="text-xs text-on-surface-variant whitespace-pre-wrap font-mono max-h-64 overflow-y-auto">
                      {item.content_markdown}
                    </pre>
                    {item.notes && (
                      <p className="text-xs text-on-surface-variant mt-2 italic">Notes: {item.notes}</p>
                    )}
                  </div>
                )}

                {/* Admin actions (pending only) */}
                {isPending && (
                  <div className="border-t border-[#3a4a40]/20 px-4 py-3 space-y-3">
                    <textarea
                      value={feedback[item.id] || ""}
                      onChange={(e) => setFeedback((prev) => ({ ...prev, [item.id]: e.target.value }))}
                      rows={2}
                      placeholder="Feedback for the submitter (optional)…"
                      className="w-full bg-[#1a2820] border border-[#3a4a40]/30 rounded-lg px-3 py-2 text-sm text-on-surface placeholder:text-on-surface-variant focus:outline-none focus:border-primary/60 transition-colors resize-none"
                    />
                    <div className="flex flex-wrap items-center gap-3">
                      {/* Tech + Framework selector for approve */}
                      <div className="flex items-center gap-2">
                        <div className="relative">
                          <select
                            value={techFilter[item.id] || ""}
                            onChange={(e) => loadFrameworks(e.target.value, item.id)}
                            className="appearance-none bg-[#1a2820] border border-[#3a4a40]/30 rounded-lg px-3 py-1.5 pr-7 text-sm text-on-surface focus:outline-none focus:border-primary/60 transition-colors"
                          >
                            <option value="">Technology…</option>
                            {techs.map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}
                          </select>
                          <ChevronDown className="absolute right-2 top-1/2 -translate-y-1/2 w-3 h-3 text-on-surface-variant pointer-events-none" />
                        </div>
                        <div className="relative">
                          <select
                            value={approveTarget[item.id] || ""}
                            onChange={(e) => setApproveTarget((prev) => ({ ...prev, [item.id]: e.target.value }))}
                            disabled={!techFilter[item.id]}
                            className="appearance-none bg-[#1a2820] border border-[#3a4a40]/30 rounded-lg px-3 py-1.5 pr-7 text-sm text-on-surface focus:outline-none focus:border-primary/60 transition-colors disabled:opacity-50"
                          >
                            <option value="">Framework…</option>
                            {(frameworks[item.id] || []).map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}
                          </select>
                          <ChevronDown className="absolute right-2 top-1/2 -translate-y-1/2 w-3 h-3 text-on-surface-variant pointer-events-none" />
                        </div>
                      </div>
                      <div className="flex gap-2 ml-auto">
                        <button
                          disabled={acting === item.id}
                          onClick={() => reject(item.id)}
                          className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-bold border border-red-500/20 text-red-400 hover:bg-red-500/10 transition-colors disabled:opacity-50"
                        >
                          {acting === item.id ? <Loader2 className="w-4 h-4 animate-spin" /> : <XCircle className="w-4 h-4" />}
                          Reject
                        </button>
                        <button
                          disabled={acting === item.id || !approveTarget[item.id]}
                          onClick={() => approve(item.id)}
                          className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-bold bg-primary/10 text-primary hover:bg-primary/20 transition-colors disabled:opacity-50"
                        >
                          {acting === item.id ? <Loader2 className="w-4 h-4 animate-spin" /> : <CheckCircle2 className="w-4 h-4" />}
                          Approve
                        </button>
                      </div>
                    </div>
                  </div>
                )}
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}
