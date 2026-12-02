/*
 * Praxis924 — admin: right-side slide-over hosting syllabus / data-source / manual-add tools.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect } from "react"
import { X } from "lucide-react"
import { DataSource, Framework } from "../../../../../services/admin-service"
import { SyllabusGenerator } from "./SyllabusGenerator"
import { DataSourcesPanel } from "./DataSourcesPanel"
import { LessonIngestForm } from "./LessonIngestForm"

export function SetupPanel({
  open,
  onClose,
  fwId,
  framework,
  dataSources,
  dsUploading,
  onGenerateSyllabus,
  onUploadDataSource,
  onDeleteDataSource,
  onError,
}: {
  open: boolean
  onClose: () => void
  fwId: string
  framework: Framework | null
  dataSources: DataSource[]
  dsUploading: boolean
  onGenerateSyllabus: (payload: { subject?: string; notes?: string }) => Promise<void>
  onUploadDataSource: (file: File) => void
  onDeleteDataSource: (dsId: string) => void
  onError: (e: string | null) => void
}) {
  // Close on Escape; lock background scroll while open.
  useEffect(() => {
    if (!open) return
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose()
    }
    document.addEventListener("keydown", onKey)
    document.body.style.overflow = "hidden"
    return () => {
      document.removeEventListener("keydown", onKey)
      document.body.style.overflow = ""
    }
  }, [open, onClose])

  if (!open) return null

  return (
    <div className="fixed inset-0 z-[60]">
      <div className="absolute inset-0 bg-black/50 backdrop-blur-sm" onClick={onClose} aria-hidden />
      <aside
        className="absolute right-0 top-0 h-full w-full max-w-xl bg-[#0f1714] border-l border-[#3a4a40]/20 shadow-2xl overflow-y-auto"
        role="dialog"
        aria-modal="true"
        aria-label="Lesson setup and sources"
      >
        <header className="sticky top-0 z-10 flex items-center justify-between px-5 h-14 bg-[#0f1714]/90 backdrop-blur-xl border-b border-[#3a4a40]/20">
          <h2 className="font-bold text-on-surface">Setup &amp; sources</h2>
          <button
            onClick={onClose}
            className="h-9 w-9 inline-flex items-center justify-center rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-[#233029] transition-colors"
            aria-label="Close"
          >
            <X className="w-5 h-5" />
          </button>
        </header>

        <div className="p-5 space-y-5">
          <section className="bg-[#18221d] border border-primary/20 rounded-xl p-5">
            <SyllabusGenerator frameworkName={framework?.name} onGenerate={onGenerateSyllabus} />
          </section>

          <section className="bg-[#18221d] border border-primary/20 rounded-xl p-5">
            <DataSourcesPanel
              dataSources={dataSources}
              uploading={dsUploading}
              onUpload={onUploadDataSource}
              onDelete={onDeleteDataSource}
            />
          </section>

          <section className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-5">
            <LessonIngestForm fwId={fwId} onError={onError} />
          </section>
        </div>
      </aside>
    </div>
  )
}
