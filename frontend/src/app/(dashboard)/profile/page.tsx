/*
 * Praxis924 — learner profile (name, phone, avatar, email verification, redo onboarding).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
"use client"

import { useEffect, useRef, useState } from "react"
import { useRouter } from "next/navigation"
import Link from "next/link"
import {
  User as UserIcon, Camera, Loader2, CheckCircle2, ShieldCheck, ShieldAlert,
  RotateCcw, Mail, Trophy, ChevronRight, NotebookPen, Bookmark,
} from "lucide-react"
import { useAuthStore } from "../../../store/use-auth-store"
import { authService } from "../../../services/auth-service"
import { GuestWall } from "../../../components/guest-wall"
import { socialService, FollowCounts, PublicUser } from "../../../services/social-service"
import { extractError } from "../../../services/admin-service"
import { FollowListModal } from "../../../components/follow-list-modal"

type ModalKind = "followers" | "following" | null

const EXPERIENCE_LABELS: Record<string, string> = {
  fresher: "Fresher",
  "1-3_years": "1–3 yrs",
  "3-5_years": "3–5 yrs",
  senior: "Senior",
}

export default function ProfilePage() {
  const router = useRouter()
  const token = useAuthStore((s) => s.token)
  const refreshToken = useAuthStore((s) => s.refreshToken)
  const user = useAuthStore((s) => s.user)
  const setAuth = useAuthStore((s) => s.setAuth)
  const fileInputRef = useRef<HTMLInputElement>(null)

  const [fullName, setFullName] = useState(user?.full_name || "")
  const [phone, setPhone] = useState(user?.phone || "")
  const [email, setEmail] = useState(user?.email || "")
  const [saving, setSaving] = useState(false)
  const [saved, setSaved] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const [uploadingAvatar, setUploadingAvatar] = useState(false)
  const [avatarError, setAvatarError] = useState<string | null>(null)

  const [followCounts, setFollowCounts] = useState<FollowCounts | null>(null)
  const [modal, setModal] = useState<ModalKind>(null)
  const [followers, setFollowers] = useState<PublicUser[] | null>(null)
  const [following, setFollowing] = useState<PublicUser[] | null>(null)
  const [listLoading, setListLoading] = useState(false)
  const [followError, setFollowError] = useState<string | null>(null)

  useEffect(() => {
    if (!token || !user?.id) return
    socialService.myCounts().then(setFollowCounts).catch(() => {})
  }, [token, user?.id])

  const openModal = (kind: ModalKind) => {
    if (!user?.id) return
    setModal(kind)
    if (kind === "followers" && followers === null) {
      setListLoading(true)
      socialService.listFollowers(user.id).then(setFollowers).catch((err) => setFollowError(extractError(err))).finally(() => setListLoading(false))
    }
    if (kind === "following" && following === null) {
      setListLoading(true)
      socialService.listFollowing(user.id).then(setFollowing).catch((err) => setFollowError(extractError(err))).finally(() => setListLoading(false))
    }
  }

  const toggleFollowInList = async (target: PublicUser, listSetter: typeof setFollowers) => {
    try {
      if (target.is_following) {
        await socialService.unfollow(target.id)
      } else {
        await socialService.follow(target.id)
      }
      listSetter((prev) => (prev ? prev.map((u) => (u.id === target.id ? { ...u, is_following: !u.is_following } : u)) : prev))
    } catch (err) {
      setFollowError(extractError(err, "Could not update follow status"))
    }
  }

  const removeFollower = async (target: PublicUser) => {
    try {
      const newCounts = await socialService.removeFollower(target.id)
      setFollowers((prev) => (prev ? prev.filter((u) => u.id !== target.id) : prev))
      setFollowCounts(newCounts)
    } catch (err) {
      setFollowError(extractError(err, "Could not remove follower"))
    }
  }

  const [sendingVerify, setSendingVerify] = useState(false)
  const [verifySent, setVerifySent] = useState(false)

  const apply = (updated: any) => {
    if (token && refreshToken) setAuth(token, refreshToken, updated)
  }

  if (!token) {
    return (
      <GuestWall
        icon={<UserIcon className="w-7 h-7 text-primary" />}
        feature="Your Profile"
        description="Sign in to manage your name, contact number, profile photo, and email verification."
        bullets={[
          "Update your name and phone number",
          "Upload a profile photo",
          "Verify your email address",
          "Redo onboarding to rebuild your roadmap",
        ]}
      />
    )
  }

  const emailDirty = email.trim() !== (user?.email || "")
  const dirty = fullName.trim() !== (user?.full_name || "") || phone.trim() !== (user?.phone || "") || emailDirty

  const handleSave = async () => {
    setSaving(true)
    setError(null)
    setSaved(false)
    try {
      const updated = await authService.updateProfile({
        full_name: fullName.trim() || user?.full_name,
        phone: phone.trim() || undefined,
        email: emailDirty ? email.trim() : undefined,
      })
      apply(updated)
      setSaved(true)
      // The backend already sent a fresh verification link to the new address —
      // reflect that immediately instead of making them click "Send" again.
      if (emailDirty) setVerifySent(true)
      setTimeout(() => setSaved(false), 3000)
    } catch (err: any) {
      const detail = err.response?.data?.error?.message ?? err.response?.data?.detail
      setError(typeof detail === "string" ? detail : "Failed to save profile.")
    } finally {
      setSaving(false)
    }
  }

  const handleAvatarChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    e.target.value = ""
    if (!file) return
    setAvatarError(null)
    setUploadingAvatar(true)
    try {
      const updated = await authService.uploadAvatar(file)
      apply(updated)
    } catch (err: any) {
      const detail = err.response?.data?.error?.message ?? err.response?.data?.detail
      setAvatarError(typeof detail === "string" ? detail : "Failed to upload photo.")
    } finally {
      setUploadingAvatar(false)
    }
  }

  const handleSendVerification = async () => {
    setSendingVerify(true)
    try {
      await authService.requestEmailVerification()
      setVerifySent(true)
    } catch {
      /* surfaced via disabled state; keep the section simple */
    } finally {
      setSendingVerify(false)
    }
  }

  return (
    <div className="max-w-2xl mx-auto space-y-6 pb-16">
      <h3 className="font-title-md text-[#eaf2ed] font-semibold text-lg">Profile</h3>

      {/* Avatar + identity */}
      <section className="p-6 rounded-2xl border border-[#3a4a40]/20 bg-[#18221d]/40 flex items-center gap-5">
        <div className="relative shrink-0">
          <div className="w-20 h-20 rounded-full overflow-hidden border-2 border-primary/30 bg-[#233029] flex items-center justify-center">
            {user?.avatar_url ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img src={user.avatar_url} alt="Profile" className="w-full h-full object-cover" />
            ) : (
              <UserIcon className="w-9 h-9 text-primary" />
            )}
          </div>
          <button
            type="button"
            onClick={() => fileInputRef.current?.click()}
            disabled={uploadingAvatar}
            title="Change photo"
            className="absolute -bottom-1 -right-1 w-8 h-8 rounded-full bg-primary text-[#04261b] flex items-center justify-center shadow-lg hover:opacity-90 active:scale-95 transition-all disabled:opacity-50"
          >
            {uploadingAvatar ? <Loader2 className="w-4 h-4 animate-spin" /> : <Camera className="w-4 h-4" />}
          </button>
          <input ref={fileInputRef} type="file" accept="image/png,image/jpeg,image/webp" className="hidden" onChange={handleAvatarChange} />
        </div>
        <div className="min-w-0">
          <p className="font-title-md text-on-surface font-bold text-lg truncate">{user?.full_name || "Learner"}</p>
          <p className="font-body-sm text-on-surface-variant truncate">{user?.email}</p>
          {avatarError && <p className="text-xs text-red-400 mt-1">{avatarError}</p>}

          {/* Instagram-style follower/following counts — opens a modal in place */}
          <div className="flex items-center gap-4 mt-2">
            <button onClick={() => openModal("followers")} className="text-sm hover:text-primary transition-colors">
              <strong className="text-on-surface">{followCounts?.followers ?? "—"}</strong>{" "}
              <span className="text-on-surface-variant">followers</span>
            </button>
            <button onClick={() => openModal("following")} className="text-sm hover:text-primary transition-colors">
              <strong className="text-on-surface">{followCounts?.following ?? "—"}</strong>{" "}
              <span className="text-on-surface-variant">following</span>
            </button>
          </div>
        </div>
      </section>

      {followError && <div className="rounded-lg bg-red-500/10 border border-red-500/20 p-3 text-sm text-red-400">{followError}</div>}

      {/* Course progress + achievements live on the public profile page */}
      {user?.id && (
        <Link
          href={`/people/${user.id}`}
          className="flex items-center justify-between gap-3 p-4 rounded-2xl border border-[#3a4a40]/20 bg-[#18221d]/40 hover:border-primary/30 transition-colors"
        >
          <span className="flex items-center gap-2 text-sm font-semibold text-on-surface">
            <Trophy className="w-4 h-4 text-primary" /> View course progress & achievements
          </span>
          <ChevronRight className="w-4 h-4 text-on-surface-variant" />
        </Link>
      )}

      <div className="grid grid-cols-2 gap-3">
        <Link
          href="/notes"
          className="flex items-center justify-between gap-3 p-4 rounded-2xl border border-[#3a4a40]/20 bg-[#18221d]/40 hover:border-primary/30 transition-colors"
        >
          <span className="flex items-center gap-2 text-sm font-semibold text-on-surface">
            <NotebookPen className="w-4 h-4 text-primary" /> My Notes
          </span>
          <ChevronRight className="w-4 h-4 text-on-surface-variant" />
        </Link>
        <Link
          href="/saved"
          className="flex items-center justify-between gap-3 p-4 rounded-2xl border border-[#3a4a40]/20 bg-[#18221d]/40 hover:border-primary/30 transition-colors"
        >
          <span className="flex items-center gap-2 text-sm font-semibold text-on-surface">
            <Bookmark className="w-4 h-4 text-primary" /> Saved Lessons
          </span>
          <ChevronRight className="w-4 h-4 text-on-surface-variant" />
        </Link>
      </div>

      {modal === "followers" && (
        <FollowListModal
          title="Followers"
          users={followers}
          loading={listLoading}
          onClose={() => setModal(null)}
          onToggleFollow={(u) => toggleFollowInList(u, setFollowers)}
          onRemove={removeFollower}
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

      {/* Email verification */}
      <section className="p-6 rounded-2xl border border-[#3a4a40]/20 bg-[#18221d]/40 space-y-3">
        <h4 className="font-body-base text-on-surface font-semibold flex items-center gap-2">
          <Mail className="w-4 h-4 text-primary" /> Email verification
        </h4>
        {user?.email_verified ? (
          <p className="flex items-center gap-2 text-sm text-primary">
            <ShieldCheck className="w-4 h-4" /> Your email is verified.
          </p>
        ) : (
          <>
            <p className="flex items-center gap-2 text-sm text-amber-400">
              <ShieldAlert className="w-4 h-4" /> Your email is not verified yet.
            </p>
            {verifySent ? (
              <p className="text-sm text-on-surface-variant">
                Verification link sent to <span className="text-on-surface">{user?.email}</span>. Check your inbox and open the link to confirm.
              </p>
            ) : (
              <button
                type="button"
                onClick={handleSendVerification}
                disabled={sendingVerify}
                className="inline-flex items-center gap-2 border border-primary/40 text-primary px-4 py-2 rounded-lg text-sm font-bold hover:bg-primary/10 transition-colors active:scale-95 disabled:opacity-50"
              >
                {sendingVerify ? <Loader2 className="w-4 h-4 animate-spin" /> : <Mail className="w-4 h-4" />}
                {sendingVerify ? "Sending…" : "Send verification email"}
              </button>
            )}
          </>
        )}
      </section>

      {/* Editable details */}
      <section className="p-6 rounded-2xl border border-[#3a4a40]/20 bg-[#18221d]/40 space-y-4">
        <h4 className="font-body-base text-on-surface font-semibold">Details</h4>
        {error && (
          <div className="rounded-lg bg-red-500/10 border border-red-500/20 p-3 text-xs text-red-400">{error}</div>
        )}
        <div>
          <label className="block font-body-sm text-on-surface-variant mb-2">Email</label>
          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="you@example.com"
            className="w-full bg-surface-container-low border border-outline-variant rounded-lg px-4 py-3 text-on-surface focus:ring-2 focus:ring-primary/50 focus:border-primary outline-none transition-all"
          />
          {emailDirty && (
            <p className="text-xs text-amber-400 mt-1.5">
              Changing your email will mark it unverified — we'll send a new verification link to the new address.
            </p>
          )}
        </div>
        <div>
          <label className="block font-body-sm text-on-surface-variant mb-2">Full name</label>
          <input
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            placeholder="e.g. Alex Rivera"
            className="w-full bg-surface-container-low border border-outline-variant rounded-lg px-4 py-3 text-on-surface focus:ring-2 focus:ring-primary/50 focus:border-primary outline-none transition-all"
          />
        </div>
        <div>
          <label className="block font-body-sm text-on-surface-variant mb-2">Contact number</label>
          <input
            value={phone}
            onChange={(e) => setPhone(e.target.value)}
            placeholder="e.g. +91 98765 43210"
            className="w-full bg-surface-container-low border border-outline-variant rounded-lg px-4 py-3 text-on-surface focus:ring-2 focus:ring-primary/50 focus:border-primary outline-none transition-all"
          />
        </div>
        {user?.experience_level && (
          <p className="text-xs text-on-surface-variant">
            Experience: <span className="text-on-surface">{EXPERIENCE_LABELS[user.experience_level] || user.experience_level}</span> — change this by redoing onboarding.
          </p>
        )}
        <div className="flex items-center gap-3 pt-2">
          <button
            type="button"
            onClick={handleSave}
            disabled={saving || !dirty}
            className="bg-primary text-[#04261b] px-6 py-2.5 rounded-lg font-bold hover:opacity-90 active:scale-95 transition-all disabled:opacity-40 disabled:cursor-not-allowed inline-flex items-center gap-2"
          >
            {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : saved ? <CheckCircle2 className="w-4 h-4" /> : null}
            {saving ? "Saving…" : saved ? "Saved" : "Save changes"}
          </button>
        </div>
      </section>

      {/* Redo onboarding */}
      <section className="p-6 rounded-2xl border border-[#3a4a40]/20 bg-[#18221d]/40 space-y-3">
        <h4 className="font-body-base text-on-surface font-semibold flex items-center gap-2">
          <RotateCcw className="w-4 h-4 text-primary" /> Redo onboarding
        </h4>
        <p className="text-sm text-on-surface-variant">
          Changed your goal, track, or timeline? Redo onboarding to rebuild your personalized roadmap. Your answers are pre-filled — nothing is lost.
        </p>
        <button
          type="button"
          onClick={() => router.push("/onboarding")}
          className="inline-flex items-center gap-2 border border-primary/40 text-primary px-4 py-2 rounded-lg text-sm font-bold hover:bg-primary/10 transition-colors active:scale-95"
        >
          <RotateCcw className="w-4 h-4" /> Redo onboarding
        </button>
      </section>
    </div>
  )
}
