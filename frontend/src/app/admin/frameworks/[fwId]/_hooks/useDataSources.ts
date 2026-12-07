/*
 * Praxis924 — admin: framework grounding data-source state (load, poll, upload, delete).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useCallback, useEffect, useRef, useState } from "react"
import { adminService } from "@/domains/curriculum/api/admin-service"
import { DataSource } from "@/domains/curriculum/types"
import { extractError } from "@/shared/api/errors"

export interface UseDataSources {
  dataSources: DataSource[]
  uploading: boolean
  deletingId: string | null
  error: string | null
  setError: (e: string | null) => void
  upload: (file: File) => Promise<void>
  remove: (dsId: string) => Promise<void>
}

export function useDataSources(fwId: string): UseDataSources {
  const [dataSources, setDataSources] = useState<DataSource[]>([])
  const [uploading, setUploading] = useState(false)
  const [deletingId, setDeletingId] = useState<string | null>(null)
  const deletingRef = useRef<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const refresh = useCallback(async () => {
    setDataSources(await adminService.listDataSources(fwId))
  }, [fwId])

  useEffect(() => {
    refresh().catch((err) => setError(extractError(err, "Failed to load data sources")))
  }, [refresh])

  // Poll while any source is still indexing.
  const indexing = dataSources.some((d) => d.status === "pending" || d.status === "indexing")
  useEffect(() => {
    if (!indexing) return
    const t = setInterval(() => {
      refresh().catch(() => {
        /* ignore transient errors */
      })
    }, 4000)
    return () => clearInterval(t)
  }, [indexing, refresh])

  const upload = useCallback(
    async (file: File) => {
      setUploading(true)
      setError(null)
      try {
        const fd = new FormData()
        fd.append("file", file)
        fd.append("name", file.name)
        await adminService.uploadDataSource(fwId, fd)
        await refresh()
      } catch (err) {
        setError(extractError(err, "Failed to upload data source"))
      } finally {
        setUploading(false)
      }
    },
    [fwId, refresh],
  )

  const remove = useCallback(async (dsId: string) => {
    // Guard double-clicks: the second DELETE hit a now-missing resource and
    // surfaced a spurious "Failed to delete" error.
    if (deletingRef.current) return
    deletingRef.current = dsId
    setDeletingId(dsId)
    setError(null)
    try {
      await adminService.deleteDataSource(dsId)
      setDataSources((prev) => prev.filter((d) => d.id !== dsId))
    } catch (err) {
      setError(extractError(err, "Failed to delete data source"))
    } finally {
      deletingRef.current = null
      setDeletingId(null)
    }
  }, [])

  return { dataSources, uploading, deletingId, error, setError, upload, remove }
}
