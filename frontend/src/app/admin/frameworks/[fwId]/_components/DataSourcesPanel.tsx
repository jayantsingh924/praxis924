/*
 * Praxis924 — admin: RAG grounding data sources (setup-panel section).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
"use client"

import { useRef } from "react"
import { Upload, Loader2, Database, Trash2, CheckCircle2, AlertCircle } from "lucide-react"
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

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between gap-2 flex-wrap">
        <div className="flex items-center gap-2">
          <Database className="w-5 h-5 text-primary" />
          <h3 className="font-bold text-on-surface">Grounding data sources</h3>
        </div>
        <button
          onClick={() => fileRef.current?.click()}
          disabled={uploading}
          className="h-9 px-4 inline-flex items-center gap-2 bg-primary-container text-on-primary-container text-sm font-bold rounded-lg hover:bg-primary transition-all disabled:opacity-60"
        >
          {uploading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Upload className="w-4 h-4" />}
          {uploading ? "Uploading…" : "Upload dataset"}
        </button>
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
      <p className="text-xs text-on-surface-variant">
        Upload a JSON/JSONL dataset to ground this framework&apos;s lessons. It is chunked and embedded into a
        vector index, then retrieved as source material during generation.
      </p>

      {dataSources.length === 0 ? (
        <p className="text-sm text-on-surface-variant">No data sources yet — generation runs without grounding.</p>
      ) : (
        <div className="space-y-2">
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
      )}
    </div>
  )
}
