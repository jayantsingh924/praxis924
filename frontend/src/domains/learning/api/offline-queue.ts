/*
 * Praxis924 — IndexedDB-backed queue for exercise-attempt submissions made
 * while offline. Attempts are safe to replay unchanged later because the
 * client already computed `isCorrect` before the request was sent — the
 * server call is just persistence + achievement re-sync, not live grading.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import { useAuthStore } from "@/shared/session/use-auth-store"
import { progressService } from "./progress-service"

const DB_NAME = "praxis924-offline"
const DB_VERSION = 1
export const STORE_NAME = "exercise-attempts"
export const SYNC_TAG = "exercise-attempt-sync"

export interface QueuedAttempt {
  id: string
  exerciseId: string
  lessonId: string | null
  isCorrect: boolean
  answer: string | null
  /** Access token snapshotted at enqueue time, for the Background Sync replay
   * path (the service worker has no access to localStorage/the auth store).
   * If it's stale by replay time, the foreground flush — which goes through
   * the real apiClient and its refresh-token interceptor — is the fallback. */
  token: string | null
  queuedAt: number
}

function openDb(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open(DB_NAME, DB_VERSION)
    req.onupgradeneeded = () => {
      if (!req.result.objectStoreNames.contains(STORE_NAME)) {
        req.result.createObjectStore(STORE_NAME, { keyPath: "id" })
      }
    }
    req.onsuccess = () => resolve(req.result)
    req.onerror = () => reject(req.error)
  })
}

function dispatchQueueChanged() {
  window.dispatchEvent(new CustomEvent("offline-queue-changed"))
}

export async function enqueueAttempt(payload: {
  exerciseId: string
  lessonId: string | null
  isCorrect: boolean
  answer: string | null
}): Promise<void> {
  const db = await openDb()
  const entry: QueuedAttempt = {
    id: `${payload.exerciseId}-${Date.now()}-${Math.random().toString(36).slice(2)}`,
    ...payload,
    token: useAuthStore.getState().token,
    queuedAt: Date.now(),
  }
  await new Promise<void>((resolve, reject) => {
    const tx = db.transaction(STORE_NAME, "readwrite")
    tx.objectStore(STORE_NAME).put(entry)
    tx.oncomplete = () => resolve()
    tx.onerror = () => reject(tx.error)
  })
  dispatchQueueChanged()

  if ("serviceWorker" in navigator) {
    const registration = await navigator.serviceWorker.ready
    if ("sync" in registration) {
      try {
        // @ts-expect-error — SyncManager isn't in the default TS lib yet
        await registration.sync.register(SYNC_TAG)
      } catch {
        // Background Sync unsupported/unavailable — the foreground flush
        // (on "online"/focus) is the fallback replay path.
      }
    }
  }
}

export async function listQueuedAttempts(): Promise<QueuedAttempt[]> {
  const db = await openDb()
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE_NAME, "readonly")
    const req = tx.objectStore(STORE_NAME).getAll()
    req.onsuccess = () => resolve(req.result as QueuedAttempt[])
    req.onerror = () => reject(req.error)
  })
}

export async function removeQueuedAttempt(id: string): Promise<void> {
  const db = await openDb()
  await new Promise<void>((resolve, reject) => {
    const tx = db.transaction(STORE_NAME, "readwrite")
    tx.objectStore(STORE_NAME).delete(id)
    tx.oncomplete = () => resolve()
    tx.onerror = () => reject(tx.error)
  })
  dispatchQueueChanged()
}

export async function queueCount(): Promise<number> {
  return (await listQueuedAttempts()).length
}

/** Foreground replay path — used on the "online" event and on regaining focus,
 * for browsers without Background Sync (Safari/Firefox) and as a reliable
 * complement to it everywhere else (goes through the real apiClient, so a
 * stale snapshotted token gets refreshed automatically). */
export async function flushQueuedAttempts(): Promise<void> {
  const pending = await listQueuedAttempts()
  for (const attempt of pending) {
    try {
      await progressService.recordAttempt(attempt.exerciseId, attempt.isCorrect, attempt.lessonId ?? undefined, attempt.answer ?? undefined)
      await removeQueuedAttempt(attempt.id)
    } catch {
      // Still offline or a real server error — leave it queued and try again
      // on the next flush trigger.
    }
  }
}
