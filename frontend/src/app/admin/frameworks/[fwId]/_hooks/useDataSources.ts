/*
 * Praxis924 — admin: framework grounding data-source state (load, poll, upload, delete).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
"use client"

import { useCallback, useEffect, useState } from "react"
import { adminService, extractError, DataSource } from "../../../../../services/admin-service"

export interface UseDataSources {
  dataSources: DataSource[]
  uploading: boolean
  error: string | null
  setError: (e: string | null) => void
  upload: (file: File) => Promise<void>
  remove: (dsId: string) => Promise<void>
}

export function useDataSources(fwId: string): UseDataSources {
  const [dataSources, setDataSources] = useState<DataSource[]>([])
  const [uploading, setUploading] = useState(false)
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
    setError(null)
    try {
      await adminService.deleteDataSource(dsId)
      setDataSources((prev) => prev.filter((d) => d.id !== dsId))
    } catch (err) {
      setError(extractError(err, "Failed to delete data source"))
    }
  }, [])

  return { dataSources, uploading, error, setError, upload, remove }
}
