/*
 * Praxis924 — admin: manual lesson ingestion (paste JSON / upload .json) — setup-panel section.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useRef, useState } from "react"
import { useRouter } from "next/navigation"
import { Upload, ClipboardPaste, FileJson, FilePlus2 } from "lucide-react"
import { adminService } from "@/domains/curriculum/api/admin-service"
import { LessonLevel } from "@/domains/curriculum/types"
import { extractError } from "@/shared/api/errors"

const inputCls =
  "h-11 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-4 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary"

export function LessonIngestForm({ fwId, onError }: { fwId: string; onError: (e: string | null) => void }) {
  const router = useRouter()
  const fileRef = useRef<HTMLInputElement>(null)

  const [mode, setMode] = useState<"paste" | "upload">("paste")
  const [title, setTitle] = useState("")
  const [topic, setTopic] = useState("")
  const [level, setLevel] = useState<LessonLevel>("basic")
  const [summary, setSummary] = useState("")
  const [jsonText, setJsonText] = useState("")
  const [saving, setSaving] = useState(false)

  const handlePasteCreate = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!title.trim() || !jsonText.trim()) return
    let parsed: unknown
    try {
      parsed = JSON.parse(jsonText)
    } catch {
      onError("The pasted content is not valid JSON.")
      return
    }
    setSaving(true)
    onError(null)
    try {
      const created = await adminService.createContent(fwId, {
        title: title.trim(),
        topic: topic.trim() || undefined,
        level,
        summary: summary.trim() || undefined,
        source: parsed,
      })
      router.push(`/admin/content/${created.id}`)
    } catch (err) {
      onError(extractError(err, "Failed to create content"))
      setSaving(false)
    }
  }

  const handleUpload = async (file: File) => {
    setSaving(true)
    onError(null)
    try {
      const fd = new FormData()
      fd.append("file", file)
      if (title.trim()) fd.append("title", title.trim())
      if (topic.trim()) fd.append("topic", topic.trim())
      fd.append("level", level)
      if (summary.trim()) fd.append("summary", summary.trim())
      const created = await adminService.uploadContent(fwId, fd)
      router.push(`/admin/content/${created.id}`)
    } catch (err) {
      onError(extractError(err, "Failed to upload content"))
      setSaving(false)
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-2">
        <FilePlus2 className="w-5 h-5 text-primary" />
        <h3 className="font-bold text-on-surface">Add a lesson</h3>
      </div>

      <div className="flex gap-2">
        <button
          onClick={() => setMode("paste")}
          className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-lg text-sm transition-colors ${
            mode === "paste" ? "bg-primary-container text-on-primary-container font-bold" : "text-on-surface-variant hover:bg-[#233029]"
          }`}
        >
          <ClipboardPaste className="w-4 h-4" /> Paste JSON
        </button>
        <button
          onClick={() => setMode("upload")}
          className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-lg text-sm transition-colors ${
            mode === "upload" ? "bg-primary-container text-on-primary-container font-bold" : "text-on-surface-variant hover:bg-[#233029]"
          }`}
        >
          <Upload className="w-4 h-4" /> Upload .json
        </button>
      </div>

      <div className="grid grid-cols-1 gap-3">
        <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Lesson title (e.g. Dependency Injection)" className={inputCls} />
        <input value={topic} onChange={(e) => setTopic(e.target.value)} placeholder="Topic (e.g. async/await)" className={inputCls} />
        <select value={level} onChange={(e) => setLevel(e.target.value as LessonLevel)} className={inputCls}>
          <option value="basic">Basic</option>
          <option value="intermediate">Intermediate</option>
          <option value="advanced">Advanced</option>
        </select>
        <input value={summary} onChange={(e) => setSummary(e.target.value)} placeholder="Summary (optional)" className={inputCls} />
      </div>

      {mode === "paste" ? (
        <form onSubmit={handlePasteCreate} className="space-y-3">
          <textarea
            value={jsonText}
            onChange={(e) => setJsonText(e.target.value)}
            placeholder='{ "topic": "DI", "points": ["..."] }'
            rows={8}
            className="w-full bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-4 py-3 font-mono text-sm text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary resize-y"
          />
          <button
            type="submit"
            disabled={saving || !title.trim() || !jsonText.trim()}
            className="h-11 px-5 inline-flex items-center gap-2 bg-primary-container text-on-primary-container font-bold rounded-lg hover:bg-primary transition-all disabled:opacity-60"
          >
            {saving ? "Saving…" : "Convert to YAML & save"}
          </button>
        </form>
      ) : (
        <div
          onClick={() => fileRef.current?.click()}
          className="border-2 border-dashed border-[#3a4a40]/40 rounded-lg p-8 text-center cursor-pointer hover:border-primary/50 hover:bg-[#0f1714]/40 transition-all"
        >
          <FileJson className="w-8 h-8 mx-auto mb-2 text-primary/70" />
          <p className="text-sm text-on-surface">{saving ? "Uploading…" : "Click to choose a .json file"}</p>
          <p className="text-xs text-on-surface-variant mt-1">It will be converted to YAML and saved as a draft.</p>
          <input
            ref={fileRef}
            type="file"
            accept="application/json,.json"
            className="hidden"
            onChange={(e) => {
              const file = e.target.files?.[0]
              if (file) handleUpload(file)
              e.target.value = ""
            }}
          />
        </div>
      )}
    </div>
  )
}
