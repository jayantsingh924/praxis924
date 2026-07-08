/*
 * Praxis924 — a learner's public profile: course-wise progress, achievements,
 * and Instagram-style followers/following modals.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
"use client"

import { useEffect, useState } from "react"
import { useParams, useRouter } from "next/navigation"
import { ArrowLeft, Loader2, UserPlus, UserCheck, Flame, Target, BookOpen } from "lucide-react"
import { socialService, UserProgress, FollowCounts, Achievement, PublicUser } from "../../../../services/social-service"
import { extractError } from "../../../../services/admin-service"
import { AchievementGrid } from "../../../../components/achievement-badge"
import { FollowListModal } from "../../../../components/follow-list-modal"
import { useAuthStore } from "../../../../store/use-auth-store"

type ModalKind = "followers" | "following" | null

export default function PublicProfilePage() {
  const router = useRouter()
  const params = useParams()
  const userId = params.userId as string
  const myId = useAuthStore((s) => s.user?.id)
  const isSelf = myId === userId

  const [data, setData] = useState<UserProgress | null>(null)
  const [counts, setCounts] = useState<FollowCounts | null>(null)
  const [achievements, setAchievements] = useState<Achievement[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [followBusy, setFollowBusy] = useState(false)

  const [modal, setModal] = useState<ModalKind>(null)
  const [followers, setFollowers] = useState<PublicUser[] | null>(null)
  const [following, setFollowing] = useState<PublicUser[] | null>(null)
  const [listLoading, setListLoading] = useState(false)

  useEffect(() => {
    Promise.all([
      socialService.getProgress(userId),
      socialService.getCounts(userId),
      socialService.getAchievements(userId),
    ])
      .then(([progress, followCounts, ach]) => {
        setData(progress)
        setCounts(followCounts)
        setAchievements(ach)
      })
      .catch((err) => setError(extractError(err, "Could not load this profile")))
      .finally(() => setLoading(false))
  }, [userId])

  const openModal = (kind: ModalKind) => {
    setModal(kind)
    if (kind === "followers" && followers === null) {
      setListLoading(true)
      socialService.listFollowers(userId).then(setFollowers).catch((err) => setError(extractError(err))).finally(() => setListLoading(false))
    }
    if (kind === "following" && following === null) {
      setListLoading(true)
      socialService.listFollowing(userId).then(setFollowing).catch((err) => setError(extractError(err))).finally(() => setListLoading(false))
    }
  }

  const toggleFollow = async () => {
    if (!data) return
    setFollowBusy(true)
    try {
      const isFollowing = data.user.is_following
      const newCounts = isFollowing ? await socialService.unfollow(userId) : await socialService.follow(userId)
      setData({ ...data, user: { ...data.user, is_following: !isFollowing } })
      setCounts(newCounts)
    } catch (err) {
      setError(extractError(err, "Could not update follow status"))
    } finally {
      setFollowBusy(false)
    }
  }

  const toggleFollowInList = async (user: PublicUser, listSetter: typeof setFollowers) => {
    try {
      if (user.is_following) {
        await socialService.unfollow(user.id)
      } else {
        await socialService.follow(user.id)
      }
      listSetter((prev) => (prev ? prev.map((u) => (u.id === user.id ? { ...u, is_following: !u.is_following } : u)) : prev))
      // Keep header follow-state in sync if this is the profile being viewed.
      setData((prev) => (prev && prev.user.id === user.id ? { ...prev, user: { ...prev.user, is_following: !user.is_following } } : prev))
    } catch (err) {
      setError(extractError(err, "Could not update follow status"))
    }
  }

  const removeFollower = async (user: PublicUser) => {
    try {
      const newCounts = await socialService.removeFollower(user.id)
      setFollowers((prev) => (prev ? prev.filter((u) => u.id !== user.id) : prev))
      setCounts(newCounts)
    } catch (err) {
      setError(extractError(err, "Could not remove follower"))
    }
  }

  if (loading) return <div className="flex justify-center py-16"><Loader2 className="w-6 h-6 animate-spin text-primary" /></div>
  if (!data) return <p className="text-red-400 text-sm">{error || "User not found"}</p>

  const { user, overall, courses } = data

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <button onClick={() => router.back()} className="inline-flex items-center gap-1.5 text-sm text-on-surface-variant hover:text-on-surface">
        <ArrowLeft className="w-4 h-4" /> Back
      </button>

      {error && <div className="rounded-lg bg-red-500/10 border border-red-500/20 p-3 text-sm text-red-400">{error}</div>}

      <div className="bg-[#18221d] border border-[#3a4a40]/20 rounded-2xl p-5">
        <div className="flex items-center gap-4">
          <div className="w-16 h-16 rounded-full bg-[#115e4a]/20 flex items-center justify-center border border-primary/20 shrink-0 overflow-hidden">
            {user.avatar_url ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img src={user.avatar_url} alt="" className="w-full h-full object-cover" />
            ) : (
              <span className="text-xl font-bold text-primary">{user.full_name.charAt(0).toUpperCase()}</span>
            )}
          </div>
          <div className="flex-1 min-w-0">
            <h1 className="text-xl font-bold text-on-surface truncate">{user.full_name}{isSelf ? " (You)" : ""}</h1>
            {user.target_role && <p className="text-sm text-on-surface-variant truncate">{user.target_role}</p>}
          </div>
          {!isSelf && (
            <button
              onClick={toggleFollow}
              disabled={followBusy}
              className={`shrink-0 h-10 px-4 inline-flex items-center gap-1.5 rounded-lg text-sm font-bold transition-all disabled:opacity-60 ${
                user.is_following
                  ? "border border-[#3a4a40]/30 text-on-surface-variant hover:text-red-300 hover:border-red-500/30"
                  : "bg-primary-container text-on-primary-container hover:bg-primary"
              }`}
            >
              {followBusy ? <Loader2 className="w-4 h-4 animate-spin" /> : user.is_following ? <UserCheck className="w-4 h-4" /> : <UserPlus className="w-4 h-4" />}
              {user.is_following ? "Following" : "Follow"}
            </button>
          )}
        </div>

        {/* Instagram-style clickable counts — open a modal instead of switching tabs */}
        <div className="flex items-center gap-5 mt-4 pt-4 border-t border-[#3a4a40]/20">
          <button onClick={() => openModal("followers")} className="text-sm hover:text-primary transition-colors">
            <strong className="text-on-surface">{counts?.followers ?? 0}</strong>{" "}
            <span className="text-on-surface-variant">followers</span>
          </button>
          <button onClick={() => openModal("following")} className="text-sm hover:text-primary transition-colors">
            <strong className="text-on-surface">{counts?.following ?? 0}</strong>{" "}
            <span className="text-on-surface-variant">following</span>
          </button>
        </div>
      </div>

      <div className="grid grid-cols-3 gap-3">
        <StatTile icon={BookOpen} label="Lessons done" value={`${overall.lessons_completed}/${overall.lessons_total}`} />
        <StatTile icon={Target} label="Accuracy" value={`${overall.accuracy_pct}%`} />
        <StatTile icon={Flame} label="Streak" value={`${overall.streak_days}d`} />
      </div>

      <div className="space-y-3">
        <h2 className="text-lg font-bold text-on-surface">Course progress</h2>
        {courses.length === 0 ? (
          <p className="text-sm text-on-surface-variant">No published courses have lessons yet.</p>
        ) : (
          courses.map((c) => (
            <div key={c.framework_id} className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-4">
              <div className="flex items-center justify-between gap-2 mb-2">
                <div className="min-w-0">
                  <p className="text-sm font-semibold text-on-surface truncate">{c.framework_name}</p>
                  <p className="text-xs text-on-surface-variant truncate">{c.technology_name}</p>
                </div>
                <span className="text-xs font-bold text-primary shrink-0">
                  {c.lessons_completed}/{c.lessons_total} · {c.completion_pct}%
                </span>
              </div>
              <div className="h-2 rounded-full bg-[#233029] overflow-hidden">
                <div className="h-full bg-primary rounded-full transition-all" style={{ width: `${c.completion_pct}%` }} />
              </div>
            </div>
          ))
        )}
      </div>

      <div className="bg-[#18221d] border border-[#3a4a40]/20 rounded-2xl p-6">
        <AchievementGrid achievements={achievements} />
      </div>

      {modal === "followers" && (
        <FollowListModal
          title="Followers"
          users={followers}
          loading={listLoading}
          onClose={() => setModal(null)}
          onToggleFollow={(u) => toggleFollowInList(u, setFollowers)}
          onRemove={isSelf ? removeFollower : undefined}
          emptyLabel="No followers yet."
        />
      )}
      {modal === "following" && (
        <FollowListModal
          title="Following"
          users={following}
          loading={listLoading}
          onClose={() => setModal(null)}
          onToggleFollow={(u) => toggleFollowInList(u, setFollowing)}
          emptyLabel="Not following anyone yet."
        />
      )}
    </div>
  )
}

function StatTile({ icon: Icon, label, value }: { icon: typeof BookOpen; label: string; value: string }) {
  return (
    <div className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-3 text-center">
      <Icon className="w-4 h-4 text-primary mx-auto mb-1" />
      <p className="text-lg font-bold text-on-surface">{value}</p>
      <p className="text-[10px] text-on-surface-variant uppercase tracking-wider">{label}</p>
    </div>
  )
}
