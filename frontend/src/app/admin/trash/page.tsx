/*
 * Praxis924 — admin: Trash (soft-deleted technologies/frameworks/lessons).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect, useState } from "react"
import { Loader2, Trash2, RotateCcw, AlertTriangle } from "lucide-react"
import { adminService } from "@/domains/curriculum/api/admin-service"
import { TrashItem } from "@/domains/curriculum/types"
import { extractError } from "@/shared/api/errors"

const KIND_LABELS: Record<string, string> = {
  technology: "Technology",
  framework: "Framework",
  content: "Lesson",
}

export default function AdminTrashPage() {
  const [items, setItems] = useState<TrashItem[]>([])
  const [loading, setLoading] = useState(true)
  const [acting, setActing] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const load = () => {
    setLoading(true)
    adminService.listTrash().then(setItems).catch((e) => setError(extractError(e))).finally(() => setLoading(false))
  }

  useEffect(load, [])

  const restore = async (item: TrashItem) => {
    setActing(item.id)
    setError(null)
    try {
      await adminService.restoreTrashItem(item.kind, item.id)
      setItems((prev) => prev.filter((i) => i.id !== item.id))
    } catch (e) {
      setError(extractError(e, "Restore failed"))
    } finally {
      setActing(null)
    }
  }

  const purge = async (item: TrashItem) => {
    if (!confirm(`Permanently delete "${item.name}"? This cannot be undone.`)) return
    setActing(item.id)
    setError(null)
    try {
      await adminService.purgeTrashItem(item.kind, item.id)
      setItems((prev) => prev.filter((i) => i.id !== item.id))
    } catch (e) {
      setError(extractError(e, "Permanent delete failed"))
    } finally {
      setActing(null)
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-on-surface">Trash</h1>
        <p className="text-on-surface-variant text-sm mt-1">
          Deleted technologies, frameworks, and lessons stay here and are recoverable before being permanently purged.
        </p>
      </div>

      {error && <div className="rounded-lg bg-red-500/10 border border-red-500/20 p-3 text-sm text-red-400">{error}</div>}

      {loading ? (
        <div className="flex justify-center py-16"><Loader2 className="w-6 h-6 animate-spin text-primary" /></div>
      ) : items.length === 0 ? (
        <div className="text-center py-16 text-on-surface-variant">
          <Trash2 className="w-10 h-10 mx-auto mb-3 opacity-50" />
          Trash is empty.
        </div>
      ) : (
        <div className="space-y-2">
          {items.map((item) => (
            <div key={`${item.kind}-${item.id}`} className="flex items-center justify-between gap-3 bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-4">
              <div className="min-w-0">
                <div className="flex items-center gap-2">
                  <span className="text-[10px] uppercase tracking-wider px-2 py-0.5 rounded bg-primary/10 text-primary">
                    {KIND_LABELS[item.kind] || item.kind}
                  </span>
                  <span className="font-semibold text-on-surface truncate">{item.name}</span>
                </div>
                <p className="text-xs text-on-surface-variant mt-1 flex items-center gap-1.5">
                  Deleted {new Date(item.deleted_at).toLocaleDateString()} —
                  {item.days_remaining > 0 ? (
                    <span>{item.days_remaining} day{item.days_remaining === 1 ? "" : "s"} until permanent deletion</span>
                  ) : (
                    <span className="inline-flex items-center gap-1 text-amber-300"><AlertTriangle className="w-3 h-3" /> due for permanent deletion</span>
                  )}
                </p>
              </div>
              <div className="flex items-center gap-2 shrink-0">
                <button
                  onClick={() => restore(item)}
                  disabled={acting === item.id}
                  className="inline-flex items-center gap-1.5 text-xs px-3 py-1.5 rounded-lg bg-primary/10 text-primary hover:bg-primary/20 disabled:opacity-50"
                >
                  <RotateCcw className="w-3.5 h-3.5" /> Restore
                </button>
                <button
                  onClick={() => purge(item)}
                  disabled={acting === item.id}
                  className="inline-flex items-center gap-1.5 text-xs px-3 py-1.5 rounded-lg text-on-surface-variant hover:text-red-300 hover:bg-red-500/10 disabled:opacity-50"
                >
                  <Trash2 className="w-3.5 h-3.5" /> Delete forever
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
