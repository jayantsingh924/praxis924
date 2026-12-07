/*
 * Praxis924 — admin: discussion. TWO tabs, because they answer different questions.
 *
 * "Reported" is the moderation QUEUE — what needs attention. It INNER JOINs reports, so a
 * comment nobody reported is invisible by construction. That is correct for a queue and was
 * the whole of this page until 2026-08-07, which is why the owner posted a comment in real
 * use and it never reached an admin: real, persisted, visible to learners, invisible here
 * (measured at the time: 1 comment, 0 reports, queue returned 0 rows).
 *
 * "All recent" is the INBOX — what learners are actually saying. Not a replacement for the
 * queue; the missing half of it (dogfood D20).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect, useState } from "react"
import { Loader2, MessageCircle, Flag, EyeOff, Eye, Trash2 } from "lucide-react"
import { adminService } from "@/domains/curriculum/api/admin-service"
import { ReportedCommentOut } from "@/domains/curriculum/types"

type Tab = "reported" | "recent"

export default function AdminDiscussionsPage() {
  const [items, setItems] = useState<ReportedCommentOut[]>([])
  const [loading, setLoading] = useState(true)
  const [acting, setActing] = useState<string | null>(null)
  const [tab, setTab] = useState<Tab>("recent")

  const load = () => {
    setLoading(true)
    const fetcher = tab === "reported"
      ? adminService.listDiscussionReports()
      : adminService.listRecentDiscussion()
    fetcher.then(setItems).finally(() => setLoading(false))
  }

  // Refetch when the tab changes — the two tabs are different endpoints, not a filter
  // over one list, because the queue's INNER JOIN cannot produce the inbox's rows.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(load, [tab])

  const hide = async (id: string) => {
    setActing(id)
    try {
      await adminService.hideComment(id)
      setItems((prev) => prev.map((c) => (c.id === id ? { ...c, is_hidden: true } : c)))
    } finally {
      setActing(null)
    }
  }

  const unhide = async (id: string) => {
    setActing(id)
    try {
      await adminService.unhideComment(id)
      setItems((prev) => prev.map((c) => (c.id === id ? { ...c, is_hidden: false } : c)))
    } finally {
      setActing(null)
    }
  }

  const remove = async (id: string) => {
    if (!confirm("Permanently delete this comment?")) return
    setActing(id)
    try {
      await adminService.deleteComment(id)
      setItems((prev) => prev.filter((c) => c.id !== id))
    } finally {
      setActing(null)
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-on-surface">Discussion</h1>
        <p className="text-on-surface-variant text-sm mt-1">
          {tab === "reported"
            ? "Lesson comments with at least one learner report."
            : "Everything learners have posted recently — reported or not."}
        </p>
      </div>

      {/* Two tabs, not a filter: they are different queries, and only one of them can show
          an unreported comment. "All recent" leads because the common need is seeing what
          learners said; the queue is for when something needs action. */}
      <div className="flex items-center gap-1 border-b border-[#3a4a40]/20">
        {([
          ["recent", "All recent"],
          ["reported", "Reported"],
        ] as [Tab, string][]).map(([key, label]) => (
          <button
            key={key}
            onClick={() => setTab(key)}
            className={`px-3 py-2 text-sm font-semibold -mb-px border-b-2 transition-colors ${
              tab === key
                ? "border-primary text-primary"
                : "border-transparent text-on-surface-variant hover:text-on-surface"
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="flex justify-center py-16"><Loader2 className="w-6 h-6 animate-spin text-primary" /></div>
      ) : items.length === 0 ? (
        <div className="text-center py-16 text-on-surface-variant">
          <MessageCircle className="w-10 h-10 mx-auto mb-3 opacity-50" />
          {tab === "reported" ? "No reported comments right now." : "No comments yet."}
        </div>
      ) : (
        <div className="space-y-3">
          {items.map((c) => (
            <div key={c.id} className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-4">
              <div className="flex items-center justify-between gap-2 mb-2">
                <span className="text-xs font-semibold text-on-surface">{c.author.full_name || "Learner"}</span>
                <span className="inline-flex items-center gap-1 text-[10px] uppercase tracking-wider px-2 py-0.5 rounded bg-red-500/10 text-red-300">
                  <Flag className="w-3 h-3" /> {c.report_count} report{c.report_count > 1 ? "s" : ""}
                </span>
              </div>
              <p className="text-sm text-on-surface whitespace-pre-wrap break-words">{c.content}</p>
              <p className="text-[10px] text-on-surface-variant mt-1">Reasons: {c.reasons.join(", ")}</p>
              <div className="flex items-center gap-2 mt-3">
                {c.is_hidden ? (
                  <button
                    onClick={() => unhide(c.id)}
                    disabled={acting === c.id}
                    className="inline-flex items-center gap-1.5 text-xs px-2.5 py-1.5 rounded-lg bg-primary/10 text-primary hover:bg-primary/20 disabled:opacity-50"
                  >
                    <Eye className="w-3.5 h-3.5" /> Unhide
                  </button>
                ) : (
                  <button
                    onClick={() => hide(c.id)}
                    disabled={acting === c.id}
                    className="inline-flex items-center gap-1.5 text-xs px-2.5 py-1.5 rounded-lg bg-amber-500/10 text-amber-300 hover:bg-amber-500/20 disabled:opacity-50"
                  >
                    <EyeOff className="w-3.5 h-3.5" /> Hide
                  </button>
                )}
                <button
                  onClick={() => remove(c.id)}
                  disabled={acting === c.id}
                  className="inline-flex items-center gap-1.5 text-xs px-2.5 py-1.5 rounded-lg text-on-surface-variant hover:text-red-300 hover:bg-red-500/10 disabled:opacity-50"
                >
                  <Trash2 className="w-3.5 h-3.5" /> Delete
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
