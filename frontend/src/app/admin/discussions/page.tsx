/*
 * Praxis924 — admin: discussion moderation queue (reported comments).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
"use client"

import { useEffect, useState } from "react"
import { Loader2, MessageCircle, Flag, EyeOff, Eye, Trash2 } from "lucide-react"
import { adminService, ReportedCommentOut } from "../../../services/admin-service"

export default function AdminDiscussionsPage() {
  const [items, setItems] = useState<ReportedCommentOut[]>([])
  const [loading, setLoading] = useState(true)
  const [acting, setActing] = useState<string | null>(null)

  const load = () => {
    setLoading(true)
    adminService.listDiscussionReports().then(setItems).finally(() => setLoading(false))
  }

  useEffect(load, [])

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
        <h1 className="text-2xl font-bold text-on-surface">Discussion Moderation</h1>
        <p className="text-on-surface-variant text-sm mt-1">Lesson comments with at least one learner report.</p>
      </div>

      {loading ? (
        <div className="flex justify-center py-16"><Loader2 className="w-6 h-6 animate-spin text-primary" /></div>
      ) : items.length === 0 ? (
        <div className="text-center py-16 text-on-surface-variant">
          <MessageCircle className="w-10 h-10 mx-auto mb-3 opacity-50" />
          No reported comments right now.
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
