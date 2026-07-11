/*
 * Praxis924 — dashboard header notification bell (new-follower events for now).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
"use client"

import { useCallback, useEffect, useRef, useState } from "react"
import Link from "next/link"
import { Bell, UserPlus } from "lucide-react"
import { notificationService, Notification } from "../services/notification-service"

// Matches the dashboard shell's activity heartbeat cadence — frequent enough to
// feel live without hammering the endpoint.
const POLL_INTERVAL_MS = 30_000

function timeAgo(iso: string): string {
  const seconds = Math.max(0, (Date.now() - new Date(iso).getTime()) / 1000)
  if (seconds < 60) return "just now"
  if (seconds < 3600) return `${Math.floor(seconds / 60)}m ago`
  if (seconds < 86400) return `${Math.floor(seconds / 3600)}h ago`
  return `${Math.floor(seconds / 86400)}d ago`
}

export function NotificationBell() {
  const [items, setItems] = useState<Notification[]>([])
  const [unreadCount, setUnreadCount] = useState(0)
  const [open, setOpen] = useState(false)
  const containerRef = useRef<HTMLDivElement>(null)

  const load = useCallback(async () => {
    try {
      const res = await notificationService.list()
      setItems(res.items)
      setUnreadCount(res.unread_count)
    } catch {
      // Silent — a failed notification poll shouldn't disrupt the rest of the app.
    }
  }, [])

  useEffect(() => {
    load()
    const interval = setInterval(load, POLL_INTERVAL_MS)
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

  const markAllRead = async () => {
    setUnreadCount(0)
    setItems((prev) => prev.map((n) => ({ ...n, read_at: n.read_at || new Date().toISOString() })))
    try {
      await notificationService.markAllRead()
    } catch {
      load()
    }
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
          <span className="absolute -top-0.5 -right-0.5 min-w-[16px] h-4 px-1 rounded-full bg-primary text-on-primary text-[10px] font-bold flex items-center justify-center">
            {unreadCount > 9 ? "9+" : unreadCount}
          </span>
        )}
      </button>

      {/* `right-0` below is relative to this narrow (button-sized) wrapper,
          not the viewport — on mobile the bell usually isn't flush against
          the screen edge, so a plain `right-0` panel can render partly
          off-screen to the left. Below `sm` we anchor to the viewport via
          `fixed inset-x-4` instead; at `sm+` the original edge-anchored
          dropdown is fine since there's more header room either side. */}
      {open && (
        <div className="fixed inset-x-4 top-16 sm:absolute sm:inset-x-auto sm:top-auto sm:right-0 sm:mt-2 w-auto sm:w-80 max-h-96 overflow-y-auto bg-[#18221d] border border-[#3a4a40]/30 rounded-xl shadow-lg z-50">
          <div className="flex items-center justify-between px-4 py-3 border-b border-[#3a4a40]/20">
            <span className="text-sm font-bold text-on-surface">Notifications</span>
            {unreadCount > 0 && (
              <button onClick={markAllRead} className="text-xs text-primary hover:underline">
                Mark all read
              </button>
            )}
          </div>
          {items.length === 0 ? (
            <div className="px-4 py-8 text-center text-sm text-on-surface-variant">No notifications yet.</div>
          ) : (
            <ul>
              {items.map((n) => (
                <li key={n.id} className={`px-4 py-3 border-b border-[#3a4a40]/10 ${n.read_at ? "" : "bg-primary/5"}`}>
                  {n.type === "follow" ? (
                    <Link
                      href={n.actor_id ? `/people/${n.actor_id}` : "/people"}
                      onClick={() => setOpen(false)}
                      className="flex items-start gap-2 text-sm text-on-surface hover:text-primary transition-colors"
                    >
                      <UserPlus className="w-4 h-4 mt-0.5 text-primary shrink-0" />
                      <span>
                        <span className="font-medium">{String(n.payload.actor_name || "Someone")}</span> started
                        following you
                        <div className="text-xs text-on-surface-variant mt-0.5">{timeAgo(n.created_at)}</div>
                      </span>
                    </Link>
                  ) : (
                    <div className="text-sm text-on-surface-variant">{n.type}</div>
                  )}
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  )
}
