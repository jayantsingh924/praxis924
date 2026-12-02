/*
 * Praxis924 — general notification center (follows, achievements, etc.).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Messages are NOT shown here — they live in the messaging surface (dock + toast +
 * /messages unread). This bell is the general notification center: paginated
 * (latest + "Load more"), clearable per-item and in bulk.
 */
"use client"

import { useCallback, useEffect, useRef, useState } from "react"
import { Bell, UserPlus, X } from "lucide-react"
import { notificationService, Notification } from "../services/notification-service"
import { useChatDockStore } from "../store/use-chat-dock-store"

const POLL_INTERVAL_MS = 30_000

function timeAgo(iso: string): string {
  const seconds = Math.max(0, (Date.now() - new Date(iso).getTime()) / 1000)
  if (seconds < 60) return "just now"
  if (seconds < 3600) return `${Math.floor(seconds / 60)}m ago`
  if (seconds < 86400) return `${Math.floor(seconds / 3600)}h ago`
  return `${Math.floor(seconds / 86400)}d ago`
}

function actorName(n: Notification): string {
  return n.actor_name || String(n.payload.actor_name || "Someone")
}

export function NotificationBell() {
  const [items, setItems] = useState<Notification[]>([])
  const [unreadCount, setUnreadCount] = useState(0)
  const [open, setOpen] = useState(false)
  const [nextBefore, setNextBefore] = useState<string | null>(null)
  const [loadingMore, setLoadingMore] = useState(false)
  const containerRef = useRef<HTMLDivElement>(null)
  // People live inside messaging: a follow notification opens the app-wide profile
  // side panel for the actor, rather than navigating to a /people route.
  const openProfile = useChatDockStore((s) => s.openProfile)

  const load = useCallback(async () => {
    try {
      const res = await notificationService.list()
      setItems(res.items)
      setUnreadCount(res.unread_count)
      setNextBefore(res.next_before)
    } catch {
      // Silent — a failed poll shouldn't disrupt the app.
    }
  }, [])

  // Skip the list-replacing poll while the dropdown is open, or it would collapse
  // any "Load more" pages the user has expanded (and reset scroll).
  const openRef = useRef(false)
  useEffect(() => { openRef.current = open }, [open])
  useEffect(() => {
    load()
    const interval = setInterval(() => { if (!openRef.current) load() }, POLL_INTERVAL_MS)
    return () => clearInterval(interval)
  }, [load])

  useEffect(() => {
    if (!open) return
    const onClickOutside = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) setOpen(false)
    }
    document.addEventListener("mousedown", onClickOutside)
    return () => document.removeEventListener("mousedown", onClickOutside)
  }, [open])

  const loadMore = async () => {
    if (!nextBefore || loadingMore) return
    setLoadingMore(true)
    try {
      const res = await notificationService.list({ before: nextBefore })
      setItems((prev) => {
        const seen = new Set(prev.map((n) => n.id))
        return [...prev, ...res.items.filter((n) => !seen.has(n.id))]
      })
      setNextBefore(res.next_before)
    } catch {
      /* ignore */
    } finally {
      setLoadingMore(false)
    }
  }

  const markAllRead = async () => {
    setUnreadCount(0)
    setItems((prev) => prev.map((n) => ({ ...n, read_at: n.read_at || new Date().toISOString() })))
    try { await notificationService.markAllRead() } catch { load() }
  }

  const dismiss = async (id: string, wasUnread: boolean) => {
    setItems((prev) => prev.filter((n) => n.id !== id))
    if (wasUnread) setUnreadCount((c) => Math.max(0, c - 1))
    try { await notificationService.dismiss(id) } catch { load() }
  }

  const clearAll = async () => {
    setItems([])
    setUnreadCount(0)
    setNextBefore(null)
    try { await notificationService.clearAll() } catch { load() }
  }

  return (
    <div ref={containerRef} className="relative">
      <button
        onClick={() => setOpen((v) => !v)}
        title="Notifications"
        aria-label="Notifications"
        className="relative w-8 h-8 flex items-center justify-center rounded-full text-on-surface-variant hover:text-on-surface hover:bg-[#233029] transition-colors"
      >
        <Bell className="w-4 h-4" />
        {unreadCount > 0 && (
          <>
            <span className="absolute -top-1 -right-1 w-4 h-4 rounded-full bg-primary/60 animate-ping" />
            <span className="absolute -top-0.5 -right-0.5 min-w-[16px] h-4 px-1 rounded-full bg-primary text-on-primary text-[10px] font-bold flex items-center justify-center">
              {unreadCount > 9 ? "9+" : unreadCount}
            </span>
          </>
        )}
      </button>

      {open && (
        <div className="fixed inset-x-4 top-16 sm:absolute sm:inset-x-auto sm:top-auto sm:right-0 sm:mt-2 w-auto sm:w-80 max-h-96 overflow-y-auto bg-[#18221d] border border-[#3a4a40]/30 rounded-xl shadow-lg z-50">
          <div className="flex items-center justify-between px-4 py-3 border-b border-[#3a4a40]/20 sticky top-0 bg-[#18221d]">
            <span className="text-sm font-bold text-on-surface">Notifications</span>
            <div className="flex items-center gap-3">
              {unreadCount > 0 && (
                <button onClick={markAllRead} className="text-xs text-primary hover:underline">Mark all read</button>
              )}
              {items.length > 0 && (
                <button onClick={clearAll} className="text-xs text-on-surface-variant hover:text-red-300">Clear all</button>
              )}
            </div>
          </div>
          {items.length === 0 ? (
            <div className="px-4 py-8 text-center text-sm text-on-surface-variant">No notifications yet.</div>
          ) : (
            <ul>
              {items.map((n) => (
                <li key={n.id} className={`group relative px-4 py-3 border-b border-[#3a4a40]/10 ${n.read_at ? "" : "bg-primary/5"}`}>
                  {n.type === "follow" ? (
                    <button
                      onClick={() => { setOpen(false); if (n.actor_id) openProfile(n.actor_id) }}
                      className="flex items-start gap-2 text-left w-full text-sm text-on-surface hover:text-primary transition-colors pr-5"
                    >
                      <UserPlus className="w-4 h-4 mt-0.5 text-primary shrink-0" />
                      <span>
                        <span className="font-medium">{actorName(n)}</span> started following you
                        <div className="text-xs text-on-surface-variant mt-0.5">{timeAgo(n.created_at)}</div>
                      </span>
                    </button>
                  ) : (
                    <div className="flex items-start gap-2 text-sm text-on-surface pr-5">
                      <Bell className="w-4 h-4 mt-0.5 text-primary shrink-0" />
                      <span>
                        {n.actor_name ? <span className="font-medium">{n.actor_name} </span> : null}
                        {n.type.replace(/_/g, " ")}
                        <div className="text-xs text-on-surface-variant mt-0.5">{timeAgo(n.created_at)}</div>
                      </span>
                    </div>
                  )}
                  <button
                    onClick={() => dismiss(n.id, !n.read_at)}
                    className="absolute top-2 right-2 text-on-surface-variant hover:text-on-surface opacity-0 group-hover:opacity-100 transition-opacity"
                    aria-label="Dismiss"
                  >
                    <X className="w-3.5 h-3.5" />
                  </button>
                </li>
              ))}
              {nextBefore && (
                <li className="px-4 py-3 text-center">
                  <button onClick={loadMore} disabled={loadingMore} className="text-xs text-primary hover:underline disabled:opacity-50">
                    {loadingMore ? "Loading…" : "Load more"}
                  </button>
                </li>
              )}
            </ul>
          )}
        </div>
      )}
    </div>
  )
}
