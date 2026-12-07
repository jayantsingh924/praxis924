/*
 * Praxis924 — lite social profile in a right-side drawer (the messaging social hub).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Opened via useChatDockStore.openProfile(userId) from any PersonRow. Shows
 * identity + follow/unfollow + follower/following counts (openable in-panel) +
 * Message (enabled only on mutual follow → opens the chat inline on /messages).
 * Followers/following render as views WITHIN this one panel (replace-in-place).
 */
"use client"

import { useCallback, useEffect, useState } from "react"
import { ArrowLeft, MessageCircle } from "lucide-react"

import { SidePanel } from "@/shared/ui/side-panel"
import { PersonRow } from "./person-row"
import { ChatAvatar } from "@/shared/ui/chat-avatar"
import { useChatDockStore } from "../store/use-chat-dock-store"
import { socialService, type PublicUser, type FollowCounts } from "../api/social-service"
import { messagingService } from "../api/messaging-service"

type View = "main" | "followers" | "following"

export function ProfileSidePanel() {
  const userId = useChatDockStore((s) => s.profileUserId)
  const closeProfile = useChatDockStore((s) => s.closeProfile)
  const openProfile = useChatDockStore((s) => s.openProfile)
  const openConversation = useChatDockStore((s) => s.openConversation)

  const [profile, setProfile] = useState<PublicUser | null>(null)
  const [counts, setCounts] = useState<FollowCounts | null>(null)
  const [view, setView] = useState<View>("main")
  const [list, setList] = useState<PublicUser[] | null>(null)
  const [loadingList, setLoadingList] = useState(false)

  useEffect(() => {
    setView("main"); setList(null); setProfile(null); setCounts(null)
    if (!userId) return
    let alive = true
    Promise.all([socialService.getProfile(userId), socialService.getCounts(userId)])
      .then(([p, c]) => { if (alive) { setProfile(p); setCounts(c) } })
      .catch(() => undefined)
    return () => { alive = false }
  }, [userId])

  const loadList = useCallback(async (which: "followers" | "following") => {
    if (!userId) return
    setView(which); setList(null); setLoadingList(true)
    try {
      const rows = which === "followers"
        ? await socialService.listFollowers(userId)
        : await socialService.listFollowing(userId)
      setList(rows)
    } catch { setList([]) } finally { setLoadingList(false) }
  }, [userId])

  const toggleFollow = useCallback(async () => {
    if (!profile) return
    const prev = profile.is_following
    setProfile({ ...profile, is_following: !prev })
    try {
      if (prev) await socialService.unfollow(profile.id)
      else await socialService.follow(profile.id)
      if (userId) socialService.getCounts(userId).then(setCounts).catch(() => undefined)
    } catch {
      setProfile((p) => (p ? { ...p, is_following: prev } : p))
    }
  }, [profile, userId])

  const toggleFollowInList = useCallback(async (u: PublicUser) => {
    const next = !u.is_following
    setList((prev) => (prev ? prev.map((x) => (x.id === u.id ? { ...x, is_following: next } : x)) : prev))
    try { if (next) await socialService.follow(u.id); else await socialService.unfollow(u.id) } catch { /* ignore */ }
  }, [])

  const message = useCallback(async () => {
    if (!profile) return
    try {
      const conv = await messagingService.startDirect(profile.id)
      closeProfile()
      // Opens right here: the floating ChatDock on any page, inline on /messages.
      openConversation(conv)
    } catch { /* not mutual — button is disabled anyway */ }
  }, [profile, closeProfile, openConversation])

  const mutual = !!(profile?.is_following && profile?.follows_me)

  const footer = view === "main" && profile ? (
    <div className="p-3">
      <button
        onClick={message}
        disabled={!mutual}
        title={mutual ? "" : "You both need to follow each other to message"}
        className="w-full inline-flex items-center justify-center gap-2 rounded-lg bg-primary text-black font-semibold text-sm py-2.5 disabled:opacity-40 hover:opacity-90"
      >
        <MessageCircle className="w-4 h-4" /> {mutual ? "Message" : "Follow each other to message"}
      </button>
    </div>
  ) : undefined

  const title = view === "main" ? (profile?.full_name || "Profile") : view === "followers" ? "Followers" : "Following"

  return (
    <SidePanel open={!!userId} onClose={closeProfile} title={title} subtitle={view === "main" ? (profile?.target_role || undefined) : undefined} footer={footer}>
      {view === "main" ? (
        <div className="p-4">
          <div className="flex flex-col items-center text-center gap-2 pb-4 border-b border-[#3a4a40]/15">
            <ChatAvatar name={profile?.full_name || "?"} url={profile?.avatar_url} size={80} />
            <div>
              <p className="font-bold text-lg">{profile?.full_name || "…"}</p>
              {profile?.target_role && <p className="text-xs text-on-surface-variant">{profile.target_role}</p>}
            </div>
            {profile && (
              <button
                onClick={toggleFollow}
                className={`mt-1 text-sm font-bold rounded-lg px-6 py-1.5 transition-colors ${
                  profile.is_following ? "border border-[#3a4a40]/40 text-on-surface-variant hover:text-on-surface" : "bg-primary text-black hover:opacity-90"
                }`}
              >
                {profile.is_following ? "Following" : "Follow"}
              </button>
            )}
          </div>
          <div className="flex divide-x divide-[#3a4a40]/15 mt-3">
            <button onClick={() => loadList("followers")} className="flex-1 py-2 hover:bg-[#22302a]/40 rounded-l-lg">
              <span className="block font-bold">{counts?.followers ?? "–"}</span>
              <span className="block text-xs text-on-surface-variant">Followers</span>
            </button>
            <button onClick={() => loadList("following")} className="flex-1 py-2 hover:bg-[#22302a]/40 rounded-r-lg">
              <span className="block font-bold">{counts?.following ?? "–"}</span>
              <span className="block text-xs text-on-surface-variant">Following</span>
            </button>
          </div>
        </div>
      ) : (
        <div className="p-2">
          <button onClick={() => setView("main")} className="flex items-center gap-1 text-xs text-on-surface-variant hover:text-on-surface px-2 py-2">
            <ArrowLeft className="w-3.5 h-3.5" /> Back
          </button>
          {loadingList && <p className="p-4 text-sm text-on-surface-variant text-center">Loading…</p>}
          {!loadingList && list?.length === 0 && <p className="p-4 text-sm text-on-surface-variant text-center">Nobody here yet.</p>}
          {list?.map((u) => (
            <PersonRow
              key={u.id}
              name={u.full_name}
              avatarUrl={u.avatar_url}
              subtitle={u.target_role}
              onClick={() => openProfile(u.id)}
              action={
                <button
                  onClick={() => toggleFollowInList(u)}
                  className={`text-xs font-bold rounded-lg px-3 py-1.5 ${u.is_following ? "border border-[#3a4a40]/40 text-on-surface-variant" : "border border-primary/30 text-primary"}`}
                >
                  {u.is_following ? "Following" : "Follow"}
                </button>
              }
            />
          ))}
        </div>
      )}
    </SidePanel>
  )
}
