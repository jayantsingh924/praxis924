/*
 * Praxis924 — admin: Frameworks for a technology.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
"use client"

import { useEffect, useState } from "react"
import { useParams, useRouter } from "next/navigation"
import Link from "next/link"
import { Plus, ChevronRight, ArrowLeft, Library, Edit, Trash2, X, ArrowUp, ArrowDown, Move } from "lucide-react"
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

  // Technology edit/delete states
  const [editingTech, setEditingTech] = useState<boolean>(false)
  const [editTechName, setEditTechName] = useState("")
  const [editTechDesc, setEditTechDesc] = useState("")
  const [updatingTech, setUpdatingTech] = useState(false)
  const [deletingTech, setDeletingTech] = useState(false)

  // Framework edit/delete states
  const [editingFw, setEditingFw] = useState<Framework | null>(null)
  const [editFwName, setEditFwName] = useState("")
  const [editFwDesc, setEditFwDesc] = useState("")
  const [updatingFw, setUpdatingFw] = useState(false)
  const [deletingFw, setDeletingFw] = useState<Framework | null>(null)

  // Reordering states
  const [isReordering, setIsReordering] = useState(false)
  const [orderItems, setOrderItems] = useState<Framework[]>([])
  const [savingOrder, setSavingOrder] = useState(false)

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

  // Technology handlers
  const handleStartEditTech = () => {
    if (!tech) return
    setEditTechName(tech.name)
    setEditTechDesc(tech.description || "")
    setEditingTech(true)
  }

  const handleUpdateTech = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!tech || !editTechName.trim()) return
    setUpdatingTech(true)
    try {
      await adminService.updateTechnology(tech.id, {
        name: editTechName.trim(),
        description: editTechDesc.trim() || null,
      })
      setEditingTech(false)
      await load()
    } catch (err) {
      setError(extractError(err, "Failed to update technology"))
    } finally {
      setUpdatingTech(false)
    }
  }

  const handleDeleteTech = async () => {
    if (!tech) return
    try {
      await adminService.deleteTechnology(tech.id)
      setDeletingTech(false)
      router.push("/admin")
    } catch (err) {
      setError(extractError(err, "Failed to delete technology"))
    }
  }

  // Framework handlers
  const handleStartEditFw = (fw: Framework) => {
    setEditingFw(fw)
    setEditFwName(fw.name)
    setEditFwDesc(fw.description || "")
  }

  const handleUpdateFw = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!editingFw || !editFwName.trim()) return
    setUpdatingFw(true)
    try {
      await adminService.updateFramework(editingFw.id, {
        name: editFwName.trim(),
        description: editFwDesc.trim() || null,
      })
      setEditingFw(null)
      await load()
    } catch (err) {
      setError(extractError(err, "Failed to update framework"))
    } finally {
      setUpdatingFw(false)
    }
  }

  const handleDeleteFw = async () => {
    if (!deletingFw) return
    try {
      await adminService.deleteFramework(deletingFw.id)
      setDeletingFw(null)
      await load()
    } catch (err) {
      setError(extractError(err, "Failed to delete framework"))
    }
  }

  // Reorder handlers
  const handleStartReorder = () => {
    setOrderItems([...items])
    setIsReordering(true)
  }

  const handleMoveFw = (index: number, direction: "up" | "down") => {
    const nextIndex = direction === "up" ? index - 1 : index + 1
    if (nextIndex < 0 || nextIndex >= orderItems.length) return
    const updated = [...orderItems]
    const temp = updated[index]
    updated[index] = updated[nextIndex]
    updated[nextIndex] = temp
    setOrderItems(updated)
  }

  const handleSaveOrder = async () => {
    setSavingOrder(true)
    try {
      await adminService.reorderFrameworks(techId, orderItems.map((f) => f.id))
      setIsReordering(false)
      await load()
    } catch (err) {
      setError(extractError(err, "Failed to save framework order"))
    } finally {
      setSavingOrder(false)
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

      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-bold text-on-surface">{tech?.name} — Frameworks &amp; Libraries</h1>
            {tech && (
              <div className="flex items-center gap-1.5 shrink-0">
                <button
                  onClick={handleStartEditTech}
                  className="p-1.5 text-on-surface-variant hover:text-primary transition-colors"
                  title="Edit Technology"
                >
                  <Edit className="w-4 h-4" />
                </button>
                <button
                  onClick={() => setDeletingTech(true)}
                  className="p-1.5 text-on-surface-variant hover:text-red-400 transition-colors"
                  title="Delete Technology"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            )}
          </div>
          <p className="text-on-surface-variant text-sm mt-1">
            Add frameworks/libraries under this technology, then attach content to each.
          </p>
        </div>
        {items.length > 1 && (
          <button
            onClick={handleStartReorder}
            className="h-10 px-4 inline-flex items-center justify-center gap-2 rounded-lg border border-[#3a4a40]/30 text-on-surface hover:border-primary/40 hover:bg-[#1d2a23] transition-all w-fit font-semibold"
          >
            <Move className="w-4 h-4" /> Arrange Order
          </button>
        )}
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
                <div className="flex items-center gap-2" onClick={(e) => e.stopPropagation()}>
                  <button
                    onClick={() => handleStartEditFw(f)}
                    className="p-1 text-on-surface-variant hover:text-primary transition-colors"
                    title="Edit Framework"
                  >
                    <Edit className="w-4 h-4" />
                  </button>
                  <button
                    onClick={() => setDeletingFw(f)}
                    className="p-1 text-on-surface-variant hover:text-red-400 transition-colors"
                    title="Delete Framework"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                  <ChevronRight className="w-4 h-4 text-on-surface-variant group-hover:text-primary transition-colors ml-1" />
                </div>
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

      {editingTech && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-[#18221d] border border-[#3a4a40]/30 rounded-xl p-6 w-full max-w-md space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-bold text-on-surface">Edit Technology</h3>
              <button onClick={() => setEditingTech(false)} className="text-on-surface-variant hover:text-on-surface">
                <X className="w-5 h-5" />
              </button>
            </div>
            <form onSubmit={handleUpdateTech} className="space-y-4">
              <div className="space-y-1.5">
                <label className="text-xs uppercase tracking-wider text-on-surface-variant font-medium">Name</label>
                <input
                  value={editTechName}
                  onChange={(e) => setEditTechName(e.target.value)}
                  className="w-full h-11 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-4 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary"
                  required
                />
              </div>
              <div className="space-y-1.5">
                <label className="text-xs uppercase tracking-wider text-on-surface-variant font-medium">Description</label>
                <textarea
                  value={editTechDesc}
                  onChange={(e) => setEditTechDesc(e.target.value)}
                  rows={3}
                  className="w-full bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg p-3 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary resize-none text-sm"
                />
              </div>
              <div className="flex justify-end gap-3 pt-2">
                <button
                  type="button"
                  onClick={() => setEditingTech(false)}
                  className="px-4 py-2 border border-[#3a4a40]/30 rounded-lg text-on-surface hover:bg-[#1d2a23] transition-colors"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={updatingTech || !editTechName.trim()}
                  className="px-4 py-2 bg-primary-container text-on-primary-container font-bold rounded-lg hover:bg-primary transition-colors disabled:opacity-60"
                >
                  {updatingTech ? "Saving…" : "Save Changes"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {deletingTech && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-[#18221d] border border-[#3a4a40]/30 rounded-xl p-6 w-full max-w-sm space-y-4">
            <h3 className="text-lg font-bold text-on-surface">Delete Technology?</h3>
            <p className="text-sm text-on-surface-variant">
              Are you sure you want to delete <span className="font-semibold text-on-surface">{tech?.name}</span>? 
              This will permanently remove all associated frameworks, lessons, and content.
            </p>
            <div className="flex justify-end gap-3 pt-2">
              <button
                type="button"
                onClick={() => setDeletingTech(false)}
                className="px-4 py-2 border border-[#3a4a40]/30 rounded-lg text-on-surface hover:bg-[#1d2a23] transition-colors"
              >
                Cancel
              </button>
              <button
                onClick={handleDeleteTech}
                className="px-4 py-2 bg-red-500/20 text-red-400 font-bold rounded-lg hover:bg-red-500 hover:text-white transition-colors"
              >
                Delete
              </button>
            </div>
          </div>
        </div>
      )}

      {editingFw && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-[#18221d] border border-[#3a4a40]/30 rounded-xl p-6 w-full max-w-md space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-bold text-on-surface">Edit Framework / Library</h3>
              <button onClick={() => setEditingFw(null)} className="text-on-surface-variant hover:text-on-surface">
                <X className="w-5 h-5" />
              </button>
            </div>
            <form onSubmit={handleUpdateFw} className="space-y-4">
              <div className="space-y-1.5">
                <label className="text-xs uppercase tracking-wider text-on-surface-variant font-medium">Name</label>
                <input
                  value={editFwName}
                  onChange={(e) => setEditFwName(e.target.value)}
                  className="w-full h-11 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-4 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary"
                  required
                />
              </div>
              <div className="space-y-1.5">
                <label className="text-xs uppercase tracking-wider text-on-surface-variant font-medium">Description</label>
                <textarea
                  value={editFwDesc}
                  onChange={(e) => setEditFwDesc(e.target.value)}
                  rows={3}
                  className="w-full bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg p-3 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary resize-none text-sm"
                />
              </div>
              <div className="flex justify-end gap-3 pt-2">
                <button
                  type="button"
                  onClick={() => setEditingFw(null)}
                  className="px-4 py-2 border border-[#3a4a40]/30 rounded-lg text-on-surface hover:bg-[#1d2a23] transition-colors"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={updatingFw || !editFwName.trim()}
                  className="px-4 py-2 bg-primary-container text-on-primary-container font-bold rounded-lg hover:bg-primary transition-colors disabled:opacity-60"
                >
                  {updatingFw ? "Saving…" : "Save Changes"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {deletingFw && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-[#18221d] border border-[#3a4a40]/30 rounded-xl p-6 w-full max-w-sm space-y-4">
            <h3 className="text-lg font-bold text-on-surface">Delete Framework?</h3>
            <p className="text-sm text-on-surface-variant">
              Are you sure you want to delete <span className="font-semibold text-on-surface">{deletingFw.name}</span>? 
              This will permanently remove all associated lessons and content.
            </p>
            <div className="flex justify-end gap-3 pt-2">
              <button
                type="button"
                onClick={() => setDeletingFw(null)}
                className="px-4 py-2 border border-[#3a4a40]/30 rounded-lg text-on-surface hover:bg-[#1d2a23] transition-colors"
              >
                Cancel
              </button>
              <button
                onClick={handleDeleteFw}
                className="px-4 py-2 bg-red-500/20 text-red-400 font-bold rounded-lg hover:bg-red-500 hover:text-white transition-colors"
              >
                Delete
              </button>
            </div>
          </div>
        </div>
      )}

      {isReordering && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-[#18221d] border border-[#3a4a40]/30 rounded-xl p-6 w-full max-w-md space-y-4">
            <div className="flex items-center justify-between border-b border-[#3a4a40]/20 pb-3">
              <h3 className="text-lg font-bold text-on-surface">Arrange Framework Order</h3>
              <button onClick={() => setIsReordering(false)} className="text-on-surface-variant hover:text-on-surface">
                <X className="w-5 h-5" />
              </button>
            </div>
            <p className="text-xs text-on-surface-variant">
              Use the Up and Down arrows to arrange the order of frameworks/libraries.
            </p>
            <div className="max-h-60 overflow-y-auto space-y-2 pr-1">
              {orderItems.map((item, idx) => (
                <div
                  key={item.id}
                  className="flex items-center justify-between bg-[#0f1714] border border-[#3a4a40]/20 rounded-lg px-4 py-3"
                >
                  <span className="text-sm font-semibold text-on-surface">{item.name}</span>
                  <div className="flex items-center gap-1">
                    <button
                      type="button"
                      onClick={() => handleMoveFw(idx, "up")}
                      disabled={idx === 0}
                      className="p-1.5 text-on-surface-variant hover:text-primary hover:bg-[#18221d] rounded disabled:opacity-30 disabled:hover:text-on-surface-variant disabled:hover:bg-transparent"
                    >
                      <ArrowUp className="w-4 h-4" />
                    </button>
                    <button
                      type="button"
                      onClick={() => handleMoveFw(idx, "down")}
                      disabled={idx === orderItems.length - 1}
                      className="p-1.5 text-on-surface-variant hover:text-primary hover:bg-[#18221d] rounded disabled:opacity-30 disabled:hover:text-on-surface-variant disabled:hover:bg-transparent"
                    >
                      <ArrowDown className="w-4 h-4" />
                    </button>
                  </div>
                </div>
              ))}
            </div>
            <div className="flex justify-end gap-3 pt-3 border-t border-[#3a4a40]/20">
              <button
                type="button"
                onClick={() => setIsReordering(false)}
                className="px-4 py-2 border border-[#3a4a40]/30 rounded-lg text-on-surface hover:bg-[#1d2a23] transition-colors"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={handleSaveOrder}
                disabled={savingOrder}
                className="px-4 py-2 bg-primary text-[#0f1714] font-bold rounded-lg hover:bg-primary/95 transition-colors disabled:opacity-60"
              >
                {savingOrder ? "Saving Order…" : "Save Order"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
