/*
 * Praxis924 — shared person row (avatar + name + optional action).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * One row used across the messaging social hub: search results, discover roster,
 * and a profile's followers/following lists. Replaces the previously triplicated
 * user-row markup (People page, follow-list-modal, messaging search).
 */
"use client"

import type { ReactNode } from "react"
import { ChatAvatar } from "@/shared/ui/chat-avatar"

export function PersonRow({
  name, avatarUrl, subtitle, online = false, size = 44, onClick, action,
}: {
  name: string
  avatarUrl?: string | null
  subtitle?: string | null
  online?: boolean
  size?: number
  onClick?: () => void
  action?: ReactNode
}) {
  return (
    <div className="w-full flex items-center gap-3 px-3 py-2.5 rounded-xl hover:bg-[#22302a]/40 transition-colors">
      <button
        type="button"
        onClick={onClick}
        disabled={!onClick}
        className="flex items-center gap-3 flex-1 min-w-0 text-left disabled:cursor-default"
      >
        <ChatAvatar name={name} url={avatarUrl} size={size} online={online} />
        <div className="min-w-0">
          <span className="font-semibold block truncate">{name}</span>
          {subtitle && <span className="block text-xs text-on-surface-variant truncate">{subtitle}</span>}
        </div>
      </button>
      {action && <div className="shrink-0">{action}</div>}
    </div>
  )
}
