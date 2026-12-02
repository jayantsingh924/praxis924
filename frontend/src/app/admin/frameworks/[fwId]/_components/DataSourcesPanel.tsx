/*
 * Praxis924 — admin: RAG grounding data sources (setup-panel section).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useRef, useState } from "react"
import { Upload, Loader2, Database, Trash2, CheckCircle2, AlertCircle, Info } from "lucide-react"
import { Modal } from "../../../../../components/ui/modal"
import { DataSource } from "../../../../../services/admin-service"

export function DataSourcesPanel({
  dataSources,
  uploading,
  onUpload,
  onDelete,
}: {
  dataSources: DataSource[]
  uploading: boolean
  onUpload: (file: File) => void
  onDelete: (dsId: string) => void
}) {
  const fileRef = useRef<HTMLInputElement>(null)
  const [listOpen, setListOpen] = useState(false)

  // Facts for the meta line. `ready` drives the pill: an upload still indexing is not yet
  // usable for generation, and saying "ready" then would be a lie.
  const ready = dataSources.filter((d) => d.status === "ready").length
  const indexing = dataSources.filter((d) => d.status !== "ready").length
  const chunks = dataSources.reduce((n, d) => n + (d.chunk_count || 0), 0)

  return (
    <div className="flex h-full flex-col">
      <div className="flex items-start justify-between gap-2">
        <div className="flex items-center gap-2 min-w-0">
          <Database className="w-4 h-4 text-primary shrink-0" />
          <h3 className="text-sm font-bold text-on-surface truncate">Your materials</h3>
        </div>
        <span
          data-testid="materials-status"
          className={`text-[10px] uppercase tracking-wider px-2 py-1 rounded shrink-0 ${
            ready > 0
              ? "bg-emerald-500/15 text-emerald-300"
              : indexing > 0
                ? "bg-sky-500/15 text-sky-300"
                : "bg-[#0f1714] text-on-surface-variant"
          }`}
        >
          {ready > 0 ? "ready" : indexing > 0 ? "indexing" : "not added"}
        </span>
      </div>

      <p className="mt-2 text-xs text-on-surface-variant">
        Your own documents or datasets (JSON/JSONL).
      </p>

      {dataSources.length > 0 ? (
        <p data-testid="materials-meta" className="mt-2 text-xs font-mono text-primary/90">
          {dataSources.length} file{dataSources.length === 1 ? "" : "s"}
          {chunks > 0 ? ` · ${chunks} chunk${chunks === 1 ? "" : "s"}` : ""}
        </p>
      ) : (
        <p className="mt-2 text-xs text-on-surface-variant/80">
          Optional — documentation research alone is enough.
        </p>
      )}

      <div className="mt-auto pt-4 flex items-center gap-2 flex-wrap">
        <button
          onClick={() => fileRef.current?.click()}
          disabled={uploading}
          data-testid="upload-material"
          className="h-9 px-3 inline-flex items-center gap-1.5 bg-primary-container text-on-primary-container text-sm font-bold rounded-lg hover:bg-primary transition-all disabled:opacity-60"
        >
          {uploading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Upload className="w-4 h-4" />}
          {uploading ? "Uploading…" : "Upload"}
        </button>
        {dataSources.length > 0 && (
          <button
            onClick={() => setListOpen((o) => !o)}
            data-testid="materials-details-toggle"
            className="h-9 px-2.5 inline-flex items-center gap-1.5 text-xs text-on-surface-variant rounded-lg border border-[#3a4a40]/30 hover:text-primary hover:border-primary/40 transition-colors"
          >
            <Info className="w-3.5 h-3.5" /> Files
          </button>
        )}
        <input
          ref={fileRef}
          type="file"
          accept="application/json,.json,.jsonl"
          className="hidden"
          onChange={(e) => {
            const file = e.target.files?.[0]
            if (file) onUpload(file)
            e.target.value = ""
          }}
        />
      </div>

      {listOpen && (
        <Modal
          onClose={() => setListOpen(false)}
          title="Your materials"
          icon={<Database className="w-5 h-5 text-primary" />}
        >
          <div data-testid="materials-details" className="space-y-2">

          {dataSources.map((ds) => (
            <div
              key={ds.id}
              className="flex items-center justify-between gap-3 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-4 py-3"
            >
              <div className="min-w-0">
                <p className="font-medium text-on-surface truncate">{ds.name}</p>
                <p className="text-xs text-on-surface-variant mt-0.5">
                  {ds.chunk_count > 0 ? `${ds.chunk_count} chunks` : "—"}
                  {ds.embedded ? " · embedded" : ds.chunk_count > 0 ? " · keyword fallback" : ""}
                  {ds.error ? ` · ${ds.error}` : ""}
                </p>
              </div>
              <div className="flex items-center gap-2 shrink-0">
                {ds.status === "ready" ? (
                  <span className="inline-flex items-center gap-1 text-[10px] uppercase tracking-wider px-2 py-1 rounded bg-emerald-500/15 text-emerald-300">
                    <CheckCircle2 className="w-3 h-3" /> ready
                  </span>
                ) : ds.status === "failed" ? (
                  <span className="inline-flex items-center gap-1 text-[10px] uppercase tracking-wider px-2 py-1 rounded bg-red-500/15 text-red-300">
                    <AlertCircle className="w-3 h-3" /> failed
                  </span>
                ) : (
                  <span className="inline-flex items-center gap-1 text-[10px] uppercase tracking-wider px-2 py-1 rounded bg-sky-500/15 text-sky-300">
                    <Loader2 className="w-3 h-3 animate-spin" /> {ds.status}
                  </span>
                )}
                <button
                  onClick={() => onDelete(ds.id)}
                  className="p-1.5 rounded-lg text-on-surface-variant hover:text-red-400 hover:bg-red-500/10 transition-colors"
                  title="Delete data source"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </div>
          ))}
          </div>
        </Modal>
      )}
    </div>
  )
}
