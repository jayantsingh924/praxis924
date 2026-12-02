/*
 * Praxis924 — Instagram-style followers/following modal: search + list + follow/remove.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect, useMemo, useState } from "react"
import { X, Search, Loader2, UserPlus, UserCheck } from "lucide-react"
import { PublicUser } from "../services/social-service"
import { useChatDockStore } from "../store/use-chat-dock-store"

export function FollowListModal({
  title,
  users,
  loading,
  onClose,
  onToggleFollow,
  onRemove,
  emptyLabel,
}: {
  title: string
  users: PublicUser[] | null
  loading: boolean
  onClose: () => void
  onToggleFollow: (user: PublicUser) => void
  onRemove?: (user: PublicUser) => void
  emptyLabel: string
}) {
  const [query, setQuery] = useState("")
  // People now live inside messaging: clicking a row opens the app-wide profile
  // side panel (via the chat-dock store) instead of navigating to a /people route.
  const openProfile = useChatDockStore((s) => s.openProfile)

  // Lock background scroll while the modal is open.
  useEffect(() => {
    const prev = document.body.style.overflow
    document.body.style.overflow = "hidden"
    return () => { document.body.style.overflow = prev }
  }, [])

  const filtered = useMemo(() => {
    if (!users) return null
    const q = query.trim().toLowerCase()
    if (!q) return users
    return users.filter((u) => u.full_name.toLowerCase().includes(q))
  }, [users, query])

  return (
    <div className="fixed inset-0 z-[100] flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm" onClick={onClose}>
      <div
        className="w-full max-w-md max-h-[80vh] flex flex-col bg-[#18221d] border border-[#3a4a40]/30 rounded-2xl shadow-2xl overflow-hidden"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between px-4 h-14 border-b border-[#3a4a40]/20 shrink-0">
          <h2 className="text-sm font-bold text-on-surface">{title}</h2>
          <button onClick={onClose} className="w-8 h-8 grid place-items-center rounded-full text-on-surface-variant hover:text-on-surface hover:bg-[#233029] transition-colors">
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="p-3 border-b border-[#3a4a40]/20 shrink-0">
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-on-surface-variant" />
            <input
              autoFocus
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search"
              className="w-full h-9 pl-9 pr-3 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg text-sm text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary"
            />
          </div>
        </div>

        <div className="flex-1 overflow-y-auto p-2">
          {loading || filtered === null ? (
            <div className="flex justify-center py-10"><Loader2 className="w-5 h-5 animate-spin text-primary" /></div>
          ) : filtered.length === 0 ? (
            <p className="text-sm text-on-surface-variant text-center py-8">{query ? "No matches." : emptyLabel}</p>
          ) : (
            filtered.map((u) => (
              <div key={u.id} className="flex items-center gap-3 p-2 rounded-xl hover:bg-[#0f1714]/60 transition-colors">
                <button onClick={() => { onClose(); openProfile(u.id) }} className="flex items-center gap-3 flex-1 min-w-0 text-left">
                  <div className="w-10 h-10 rounded-full bg-[#115e4a]/20 flex items-center justify-center border border-primary/20 shrink-0 overflow-hidden">
                    {u.avatar_url ? (
                      // eslint-disable-next-line @next/next/no-img-element
                      <img src={u.avatar_url} alt="" className="w-full h-full object-cover" />
                    ) : (
                      <span className="text-sm font-bold text-primary">{u.full_name.charAt(0).toUpperCase()}</span>
                    )}
                  </div>
                  <div className="min-w-0">
                    <p className="text-sm font-semibold text-on-surface truncate">{u.full_name}</p>
                    {u.target_role && <p className="text-xs text-on-surface-variant truncate">{u.target_role}</p>}
                  </div>
                </button>
                <div className="flex items-center gap-1.5 shrink-0">
                  <button
                    onClick={() => onToggleFollow(u)}
                    title={u.is_following ? "Following" : "Follow"}
                    className={`h-8 px-2 sm:px-3 inline-flex items-center gap-1.5 rounded-lg text-xs font-bold transition-all ${
                      u.is_following
                        ? "border border-[#3a4a40]/30 text-on-surface-variant hover:text-red-300 hover:border-red-500/30"
                        : "bg-primary-container text-on-primary-container hover:bg-primary"
                    }`}
                  >
                    {u.is_following ? <UserCheck className="w-3.5 h-3.5" /> : <UserPlus className="w-3.5 h-3.5" />}
                    {/* Text hides on very narrow screens (esp. when the Remove
                        button is also shown) so the learner's name isn't
                        squeezed down to a few characters. */}
                    <span className="hidden sm:inline">{u.is_following ? "Following" : "Follow"}</span>
                  </button>
                  {onRemove && (
                    <button
                      onClick={() => onRemove(u)}
                      className="h-8 px-2 sm:px-3 rounded-lg text-xs font-bold border border-[#3a4a40]/30 text-on-surface-variant hover:text-red-300 hover:border-red-500/30 transition-all whitespace-nowrap"
                    >
                      Remove
                    </button>
                  )}
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  )
}
