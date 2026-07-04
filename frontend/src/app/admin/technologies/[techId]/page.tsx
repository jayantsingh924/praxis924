/*
 * Praxis924 — admin: Frameworks for a technology.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
"use client"

import { useEffect, useState } from "react"
import { useParams, useRouter } from "next/navigation"
import Link from "next/link"
import { Plus, ChevronRight, ArrowLeft, Library } from "lucide-react"
import { adminService, extractError, Framework, Technology } from "../../../../services/admin-service"

export default function AdminFrameworksPage() {
  const router = useRouter()
  const params = useParams()
  const techId = params.techId as string

  const [tech, setTech] = useState<Technology | null>(null)
  const [items, setItems] = useState<Framework[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const [name, setName] = useState("")
  const [description, setDescription] = useState("")
  const [saving, setSaving] = useState(false)

  const load = async () => {
    setLoading(true)
    try {
      const [t, fws] = await Promise.all([
        adminService.getTechnology(techId),
        adminService.listFrameworks(techId),
      ])
      setTech(t)
      setItems(fws)
      setError(null)
    } catch (err) {
      setError(extractError(err, "Failed to load frameworks"))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [techId])

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!name.trim()) return
    setSaving(true)
    try {
      await adminService.createFramework(techId, {
        name: name.trim(),
        description: description.trim() || undefined,
      })
      setName("")
      setDescription("")
      await load()
    } catch (err) {
      setError(extractError(err, "Failed to create framework"))
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="space-y-8">
      <div className="flex items-center gap-2 text-sm text-on-surface-variant">
        <Link href="/admin" className="inline-flex items-center gap-1 hover:text-on-surface">
          <ArrowLeft className="w-4 h-4" /> Technologies
        </Link>
        <span>/</span>
        <span className="text-on-surface">{tech?.name || "…"}</span>
      </div>

      <div>
        <h1 className="text-2xl font-bold text-on-surface">{tech?.name} — Frameworks &amp; Libraries</h1>
        <p className="text-on-surface-variant text-sm mt-1">
          Add frameworks/libraries under this technology, then attach content to each.
        </p>
      </div>

      <form
        onSubmit={handleCreate}
        className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-5 flex flex-col md:flex-row gap-3 md:items-end"
      >
        <div className="flex-1 space-y-1.5">
          <label className="text-xs uppercase tracking-wider text-on-surface-variant">Framework / Library</label>
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="e.g. FastAPI"
            className="w-full h-11 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-4 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary"
          />
        </div>
        <div className="flex-1 space-y-1.5">
          <label className="text-xs uppercase tracking-wider text-on-surface-variant">Description (optional)</label>
          <input
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Short summary"
            className="w-full h-11 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-4 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary"
          />
        </div>
        <button
          type="submit"
          disabled={saving || !name.trim()}
          className="h-11 px-5 inline-flex items-center justify-center gap-2 bg-primary-container text-on-primary-container font-bold rounded-lg hover:bg-primary transition-all disabled:opacity-60"
        >
          <Plus className="w-4 h-4" /> Add
        </button>
      </form>

      {error && (
        <div className="rounded-lg bg-red-500/10 border border-red-500/20 p-3 text-sm text-red-400">{error}</div>
      )}

      {loading ? (
        <p className="text-on-surface-variant text-sm">Loading…</p>
      ) : items.length === 0 ? (
        <div className="text-center py-16 text-on-surface-variant">
          <Library className="w-10 h-10 mx-auto mb-3 opacity-50" />
          No frameworks yet. Add one above.
        </div>
      ) : (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {items.map((f) => (
            <button
              key={f.id}
              onClick={() => router.push(`/admin/frameworks/${f.id}`)}
              className="text-left bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-5 hover:border-primary/40 hover:bg-[#1d2a23] transition-all group"
            >
              <div className="flex items-center justify-between">
                <h3 className="font-bold text-on-surface">{f.name}</h3>
                <ChevronRight className="w-4 h-4 text-on-surface-variant group-hover:text-primary transition-colors" />
              </div>
              <p className="text-xs text-on-surface-variant mt-1 line-clamp-2">
                {f.description || "No description"}
              </p>
              <span className="mt-3 inline-block text-[10px] font-mono text-on-surface-variant bg-[#0f1714] px-2 py-0.5 rounded">
                {f.slug}
              </span>
            </button>
          ))}
        </div>
      )}
    </div>
  )
}
