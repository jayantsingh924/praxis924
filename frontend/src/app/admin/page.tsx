/*
 * Praxis924 — admin: Technologies management.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
"use client"

import { useEffect, useRef, useState } from "react"
import { useRouter } from "next/navigation"
import { Plus, ChevronRight, Boxes, Download, Upload, Inbox, Sparkles, Edit, Trash2, X, GitBranch } from "lucide-react"
import { defaultDomainId } from "./_components/DomainPicker"
import SyncPanel from "./_components/SyncPanel"
import { Modal } from "../../components/ui/modal"
import { adminService, extractError, Technology, PoolScan, TaxonomyClassifyResult } from "../../services/admin-service"

export default function AdminTechnologiesPage() {
  const router = useRouter()
  const [items, setItems] = useState<Technology[]>([])
  const [loading, setLoading] = useState(true)
  // Reported by SyncPanel (backend is the authority; this is display-only).
  const [pendingSync, setPendingSync] = useState<number | null>(null)
  const [error, setError] = useState<string | null>(null)

  const [name, setName] = useState("")
  const [description, setDescription] = useState("")
  const [saving, setSaving] = useState(false)
  // Advisory taxonomy check: when the typed name looks like a Framework, hold the
  // create and offer to nest it under the suggested Technology instead.
  const [suggestion, setSuggestion] = useState<TaxonomyClassifyResult | null>(null)
  const [nesting, setNesting] = useState(false)
  const [exporting, setExporting] = useState(false)
  const [importing, setImporting] = useState(false)
  const [scan, setScan] = useState<PoolScan | null>(null)
  const [importingDir, setImportingDir] = useState(false)
  const fileInputRef = useRef<HTMLInputElement>(null)

  // Edit/Delete states
  const [showCreate, setShowCreate] = useState(false)
  const [editingTech, setEditingTech] = useState<Technology | null>(null)
  const [editName, setEditName] = useState("")
  const [editDescription, setEditDescription] = useState("")
  const [updating, setUpdating] = useState(false)
  const [deletingTech, setDeletingTech] = useState<Technology | null>(null)

  const refreshScan = async () => {
    try {
      setScan(await adminService.scanPool())
    } catch {
      setScan(null) // scan is best-effort; never block the page on it
    }
  }

  const handleImportDir = async () => {
    setImportingDir(true)
    try {
      const stats = await adminService.importPoolDir()
      await load()
      await refreshScan()
      alert(`Imported from content pool: ${stats.lessons} lessons, ${stats.exercises} exercises (${stats.skipped} skipped).`)
    } catch (err) {
      setError(extractError(err, "Failed to import from content pool"))
    } finally {
      setImportingDir(false)
    }
  }

  const handleImportPool = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (file) e.target.value = ""
    if (!file) return
    setImporting(true)
    try {
      const stats = await adminService.importPool(file)
      await load()
      await refreshScan()
      alert(`Imported: ${stats.lessons} lessons, ${stats.exercises} exercises (${stats.skipped} skipped).`)
    } catch (err) {
      setError(extractError(err, "Failed to import content pool"))
    } finally {
      setImporting(false)
    }
  }

  const handleExportPool = async () => {
    setExporting(true)
    try {
      const blob = await adminService.exportPool()
      const url = URL.createObjectURL(blob)
      const a = document.createElement("a")
      a.href = url
      a.download = "content_pool.zip"
      document.body.appendChild(a)
      a.click()
      a.remove()
      URL.revokeObjectURL(url)
    } catch (err) {
      setError(extractError(err, "Failed to export content pool"))
    } finally {
      setExporting(false)
    }
  }

  const load = async () => {
    setLoading(true)
    try {
      setItems(await adminService.listTechnologies())
      setError(null)
    } catch (err) {
      setError(extractError(err, "Failed to load technologies"))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
    refreshScan()
  }, [])

  /** The actual create-Technology call (also the "dismiss the suggestion" path). */
  const createTechnologyNow = async () => {
    setSaving(true)
    setSuggestion(null)
    try {
      await adminService.createTechnology({ name: name.trim(), description: description.trim() || undefined })
      setName("")
      setDescription("")
      setShowCreate(false)
      await load()
    } catch (err) {
      setError(extractError(err, "Failed to create technology"))
    } finally {
      setSaving(false)
    }
  }

  /** Classify first (advisory): if the name looks like a Framework under an existing
   * Technology, surface a confirmation step instead of creating straight away. The
   * check never blocks — a classifier error falls through to the normal create. */
  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!name.trim()) return
    setError(null)
    setSaving(true)
    try {
      const result = await adminService.classifyTechnology({
        name: name.trim(),
        description: description.trim() || undefined,
      })
      if (result.suggest_framework && result.parent_technology_id) {
        setSuggestion(result)
        setSaving(false)
        return
      }
    } catch {
      // Classifier unavailable — proceed with the plain create rather than block.
    }
    setSaving(false)
    await createTechnologyNow()
  }

  /** Accept the suggestion: create it as a Framework under the suggested Technology
   * (the existing create-Framework flow), then open that Technology. */
  const handleAcceptSuggestion = async () => {
    if (!suggestion?.parent_technology_id) return
    setNesting(true)
    try {
      // V2: a learning path lands in a Domain, never on the Technology directly.
      // The classifier only suggests a technology, so resolve that technology's
      // default (Core) domain here rather than reintroducing a technology-scoped
      // create. The admin can drag it elsewhere afterwards (C4).
      const domains = await adminService.listAllDomains(suggestion.parent_technology_id)
      const domainId = defaultDomainId(domains)
      if (!domainId) {
        setError("That technology has no domains yet — open it and create one first.")
        setNesting(false)
        return
      }
      await adminService.createFrameworkInDomain(domainId, {
        name: name.trim(),
        description: description.trim() || undefined,
      })
      const techId = suggestion.parent_technology_id
      setName("")
      setDescription("")
      setSuggestion(null)
      setShowCreate(false)
      router.push(`/admin/technologies/${techId}`)
    } catch (err) {
      setError(extractError(err, "Failed to create the framework"))
    } finally {
      setNesting(false)
    }
  }

  const handleStartEdit = (t: Technology) => {
    setEditingTech(t)
    setEditName(t.name)
    setEditDescription(t.description || "")
  }

  const handleUpdate = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!editingTech || !editName.trim()) return
    setUpdating(true)
    try {
      await adminService.updateTechnology(editingTech.id, {
        name: editName.trim(),
        description: editDescription.trim() || null,
      })
      setEditingTech(null)
      await load()
    } catch (err) {
      setError(extractError(err, "Failed to update technology"))
    } finally {
      setUpdating(false)
    }
  }

  const handleDelete = async () => {
    if (!deletingTech) return
    try {
      await adminService.deleteTechnology(deletingTech.id)
      setDeletingTech(null)
      await load()
    } catch (err) {
      setError(extractError(err, "Failed to delete technology"))
    }
  }

  return (
    <div className="space-y-8">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-on-surface">Technologies</h1>
          <p className="text-on-surface-variant text-sm mt-1">
            Pick a technology to manage its learning paths and learning content.
          </p>
          {/* Ecosystem size at a glance. Lessons/paths are summed from the same counts
              the cards show; pending comes from the sync panel (the backend is the
              authority — this only re-displays what it reported). */}
          {!loading && items.length > 0 && (
            <div className="mt-2 flex flex-wrap items-center gap-1.5">
              <span className="text-[11px] text-on-surface-variant bg-[#0f1714] border border-[#3a4a40]/25 px-2 py-0.5 rounded">
                <b className="text-on-surface">{items.length}</b> technologies
              </span>
              <span className="text-[11px] text-on-surface-variant bg-[#0f1714] border border-[#3a4a40]/25 px-2 py-0.5 rounded">
                <b className="text-on-surface">{items.reduce((n, t) => n + (t.lesson_count ?? 0), 0)}</b> lessons
              </span>
              <span className="text-[11px] text-on-surface-variant bg-[#0f1714] border border-[#3a4a40]/25 px-2 py-0.5 rounded">
                <b className="text-on-surface">{items.reduce((n, t) => n + (t.path_count ?? 0), 0)}</b> paths
              </span>
              {pendingSync != null && (
                <span
                  className={`text-[11px] px-2 py-0.5 rounded border ${
                    pendingSync > 0
                      ? "text-amber-300 border-amber-400/30 bg-amber-400/10"
                      : "text-on-surface-variant border-[#3a4a40]/25 bg-[#0f1714]"
                  }`}
                >
                  <b className={pendingSync > 0 ? "" : "text-on-surface"}>{pendingSync}</b> pending sync
                </span>
              )}
            </div>
          )}
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <input ref={fileInputRef} type="file" accept=".zip" className="hidden" onChange={handleImportPool} />
          <button
            onClick={() => fileInputRef.current?.click()}
            disabled={importing}
            title="Import a content library zip (from Export content or another instance)"
            className="h-10 px-4 inline-flex items-center justify-center gap-2 rounded-lg border border-[#3a4a40]/30 text-on-surface hover:border-primary/40 hover:bg-[#1d2a23] transition-all disabled:opacity-60 w-fit"
          >
            <Upload className="w-4 h-4" /> {importing ? "Importing…" : "Import content"}
          </button>
          <button
            onClick={handleExportPool}
            disabled={exporting}
            title="Export all published lessons as a shareable content library (zip)"
            className="h-10 px-4 inline-flex items-center justify-center gap-2 rounded-lg border border-[#3a4a40]/30 text-on-surface hover:border-primary/40 hover:bg-[#1d2a23] transition-all disabled:opacity-60 w-fit"
          >
            <Download className="w-4 h-4" /> {exporting ? "Exporting…" : "Export content"}
          </button>
          <button
            onClick={() => { setShowCreate(true); setError(null) }}
            className="h-10 px-4 inline-flex items-center justify-center gap-2 bg-primary-container text-on-primary-container font-bold rounded-lg hover:bg-primary transition-all w-fit"
          >
            <Plus className="w-4 h-4" /> Add technology
          </button>
        </div>
      </div>

      {scan && scan.total_new > 0 && (
        <div className="rounded-xl border border-primary/40 bg-primary/10 p-5">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
            <div className="flex gap-3">
              <Inbox className="w-5 h-5 text-primary shrink-0 mt-0.5" />
              <div>
                <p className="font-bold text-on-surface">
                  {scan.total_new} new lesson{scan.total_new === 1 ? "" : "s"} waiting in the content pool
                </p>
                <p className="text-sm text-on-surface-variant mt-0.5">
                  Files were dropped into <span className="font-mono text-xs">content_pool/</span>. Import them to
                  create technologies, learning paths & draft lessons — then refine, arrange and publish.
                </p>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {scan.frameworks
                    .filter((f) => f.new > 0)
                    .map((f) => (
                      <span
                        key={`${f.technology}/${f.framework}`}
                        className="text-[11px] text-on-surface bg-[#0f1714] border border-[#3a4a40]/30 px-2 py-0.5 rounded"
                        title={f.new_lessons.join(", ")}
                      >
                        {f.technology_name} › {f.framework_name}
                        <span className="text-primary font-semibold"> +{f.new}</span>
                      </span>
                    ))}
                </div>
              </div>
            </div>
            <button
              onClick={handleImportDir}
              disabled={importingDir}
              className="h-10 px-4 inline-flex items-center justify-center gap-2 bg-primary-container text-on-primary-container font-bold rounded-lg hover:bg-primary transition-all disabled:opacity-60 w-fit shrink-0"
            >
              <Sparkles className="w-4 h-4" /> {importingDir ? "Importing…" : "Bring into workspace"}
            </button>
          </div>
        </div>
      )}

      {showCreate && (
        <Modal
          title="Add technology"
          icon={<Plus className="w-5 h-5" />}
          onClose={() => {
            setShowCreate(false)
            setSuggestion(null)
          }}
          maxWidthClass="max-w-lg"
        >
          <form onSubmit={handleCreate} className="space-y-4">
        <div className="flex-1 space-y-1.5">
          <label className="text-xs uppercase tracking-wider text-on-surface-variant">Technology name</label>
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="e.g. Python"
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
          className="w-full h-11 px-5 inline-flex items-center justify-center gap-2 bg-primary-container text-on-primary-container font-bold rounded-lg hover:bg-primary transition-all disabled:opacity-60"
        >
          <Plus className="w-4 h-4" /> {saving ? "Checking…" : "Add"}
        </button>
      </form>

      {/* Advisory taxonomy suggestion — never blocks; the admin decides. */}
      {suggestion && (
        <div className="rounded-xl border border-amber-500/30 bg-amber-500/5 p-4 space-y-3">
          <div className="flex items-start gap-2">
            <GitBranch className="w-4 h-4 text-amber-300 mt-0.5 shrink-0" />
            <div className="min-w-0 text-sm">
              <p className="text-amber-200 font-medium">
                <strong>{name.trim()}</strong> looks like a {suggestion.kind} under{" "}
                <strong>{suggestion.parent_name}</strong> — not a top-level Technology.
              </p>
              {suggestion.reason && <p className="text-on-surface-variant mt-1">{suggestion.reason}</p>}
              <p className="text-on-surface-variant/60 text-xs mt-1">
                {suggestion.source === "table" ? "Matched the curated taxonomy" : "AI suggestion"}
                {suggestion.source === "llm" && ` · ${Math.round(suggestion.confidence * 100)}% confidence`}
              </p>
            </div>
          </div>
          <div className="flex flex-wrap gap-2">
            <button
              onClick={handleAcceptSuggestion}
              disabled={nesting}
              className="h-9 px-4 inline-flex items-center gap-1.5 rounded-lg bg-primary-container text-on-primary-container text-sm font-bold hover:bg-primary transition-all disabled:opacity-60"
            >
              <GitBranch className="w-3.5 h-3.5" />
              {nesting ? "Adding…" : `Add under ${suggestion.parent_name}`}
            </button>
            <button
              onClick={createTechnologyNow}
              disabled={nesting || saving}
              className="h-9 px-4 inline-flex items-center gap-1.5 rounded-lg border border-[#3a4a40]/40 text-on-surface-variant text-sm font-bold hover:text-on-surface transition-all disabled:opacity-60"
            >
              Create as Technology anyway
            </button>
            <button
              onClick={() => setSuggestion(null)}
              disabled={nesting}
              className="h-9 px-3 inline-flex items-center rounded-lg text-on-surface-variant hover:text-on-surface text-sm transition-colors disabled:opacity-60"
            >
              Cancel
            </button>
          </div>
        </div>
      )}

          {error && (
            <div className="rounded-lg bg-red-500/10 border border-red-500/20 p-3 text-sm text-red-400">{error}</div>
          )}
        </Modal>
      )}

      {error && !showCreate && (
        <div className="rounded-lg bg-red-500/10 border border-red-500/20 p-3 text-sm text-red-400">{error}</div>
      )}

      {loading ? (
        <p className="text-on-surface-variant text-sm">Loading…</p>
      ) : items.length === 0 ? (
        <div className="text-center py-16 text-on-surface-variant">
          <Boxes className="w-10 h-10 mx-auto mb-3 opacity-50" />
          No technologies yet. Use <span className="text-on-surface font-medium">Add technology</span> to create your first one.
        </div>
      ) : (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {items.map((t) => (
            <button
              key={t.id}
              onClick={() => router.push(`/admin/technologies/${t.id}`)}
              className="text-left bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-5 hover:border-primary/40 hover:bg-[#1d2a23] transition-all group"
            >
              <div className="flex items-center justify-between">
                <h3 className="font-bold text-on-surface">{t.name}</h3>
                <div className="flex items-center gap-2" onClick={(e) => e.stopPropagation()}>
                  <button
                    onClick={() => handleStartEdit(t)}
                    className="p-1 text-on-surface-variant hover:text-primary transition-colors"
                    title="Edit Technology"
                  >
                    <Edit className="w-4 h-4" />
                  </button>
                  <button
                    onClick={() => setDeletingTech(t)}
                    className="p-1 text-on-surface-variant hover:text-red-400 transition-colors"
                    title="Delete Technology"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                  <ChevronRight className="w-4 h-4 text-on-surface-variant group-hover:text-primary transition-colors ml-1" />
                </div>
              </div>
              <p className="text-xs text-on-surface-variant mt-1 line-clamp-2">
                {t.description || "No description"}
              </p>
              <div className="mt-3 flex items-center justify-between gap-2">
                <div className="flex items-center gap-2 min-w-0">
                  <span className="text-[10px] font-mono text-on-surface-variant bg-[#0f1714] px-2 py-0.5 rounded truncate">
                    {t.slug}
                  </span>
                  {!t.is_active && (
                    <span className="text-[10px] text-amber-300 bg-amber-500/10 px-2 py-0.5 rounded shrink-0">inactive</span>
                  )}
                </div>
                {/* What actually lives here. `undefined` means the route didn't compute
                    counts — show nothing rather than a misleading zero. */}
                {t.lesson_count != null && (
                  <span className="text-[11px] text-on-surface-variant shrink-0">
                    <b className="text-on-surface">{t.lesson_count}</b> lessons
                    <span className="opacity-50"> · </span>
                    <b className="text-on-surface">{t.path_count ?? 0}</b> paths
                  </span>
                )}
              </div>
            </button>
          ))}
        </div>
      )}

      {/* CCSS — Canonical Content Synchronization (ADR 0016). It sits BELOW the
          technologies: managing technologies is the page's primary task, syncing is
          occasional maintenance, and it collapses to one row until needed. */}
      <SyncPanel onPending={setPendingSync} />

      {editingTech && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          {/* max-h + internal scroll so the Save/Cancel row stays reachable on a
              short phone viewport with the keyboard open. */}
          <div className="bg-[#18221d] border border-[#3a4a40]/30 rounded-xl p-6 w-full max-w-md max-h-[90vh] overflow-y-auto space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-bold text-on-surface">Edit Technology</h3>
              <button onClick={() => setEditingTech(null)} className="text-on-surface-variant hover:text-on-surface">
                <X className="w-5 h-5" />
              </button>
            </div>
            <form onSubmit={handleUpdate} className="space-y-4">
              <div className="space-y-1.5">
                <label className="text-xs uppercase tracking-wider text-on-surface-variant font-medium">Name</label>
                <input
                  value={editName}
                  onChange={(e) => setEditName(e.target.value)}
                  className="w-full h-11 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-4 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary"
                  required
                />
              </div>
              <div className="space-y-1.5">
                <label className="text-xs uppercase tracking-wider text-on-surface-variant font-medium">Description</label>
                <textarea
                  value={editDescription}
                  onChange={(e) => setEditDescription(e.target.value)}
                  rows={3}
                  className="w-full bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg p-3 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary resize-none text-sm"
                />
              </div>
              <div className="flex justify-end gap-3 pt-2">
                <button
                  type="button"
                  onClick={() => setEditingTech(null)}
                  className="px-4 py-2 border border-[#3a4a40]/30 rounded-lg text-on-surface hover:bg-[#1d2a23] transition-colors"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={updating || !editName.trim()}
                  className="px-4 py-2 bg-primary-container text-on-primary-container font-bold rounded-lg hover:bg-primary transition-colors disabled:opacity-60"
                >
                  {updating ? "Saving…" : "Save Changes"}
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
              Are you sure you want to delete <span className="font-semibold text-on-surface">{deletingTech.name}</span>? 
              This will permanently remove all associated learning paths, lessons, and content.
            </p>
            <div className="flex justify-end gap-3 pt-2">
              <button
                type="button"
                onClick={() => setDeletingTech(null)}
                className="px-4 py-2 border border-[#3a4a40]/30 rounded-lg text-on-surface hover:bg-[#1d2a23] transition-colors"
              >
                Cancel
              </button>
              <button
                onClick={handleDelete}
                className="px-4 py-2 bg-red-500/20 text-red-400 font-bold rounded-lg hover:bg-red-500 hover:text-white transition-colors"
              >
                Delete
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
