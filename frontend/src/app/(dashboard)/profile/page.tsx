/*
 * Praxis924 — learner profile (name, phone, avatar, email verification, redo onboarding).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect, useRef, useState } from "react"
import { useRouter } from "next/navigation"
import Link from "next/link"
import {
  User as UserIcon, Camera, Loader2, CheckCircle2, ShieldCheck, ShieldAlert,
  RotateCcw, Mail, Trophy, NotebookPen, Bookmark, KeyRound, ChevronRight,
} from "lucide-react"
import { useAuthStore } from "@/shared/session/use-auth-store"
import { useChatDockStore } from "@/domains/community/store/use-chat-dock-store"
import { authService } from "@/domains/identity/api/auth-service"
import { contentService } from "@/domains/curriculum/api/content-service"
import { GOAL_LABELS, EXPERIENCE_CHOICES, COMMITMENT_CHOICES } from "@/domains/learning/lib/learner-facts"
import { GuestWall } from "@/domains/identity/components/guest-wall"
import { socialService, FollowCounts, PublicUser } from "@/domains/community/api/social-service"
import { extractError } from "@/shared/api/errors"
import { FollowListModal } from "@/domains/community/components/follow-list-modal"
import { Modal } from "@/shared/ui/modal"
import { PushNotificationToggle } from "@/domains/community/components/push-notification-toggle"

type ModalKind = "followers" | "following" | null

const EXPERIENCE_LABELS: Record<string, string> = {
  fresher: "Fresher",
  "1-3_years": "1–3 yrs",
  "3-5_years": "3–5 yrs",
  senior: "Senior",
}

export default function ProfilePage() {
  const router = useRouter()
  // Your public profile (achievements) now lives in the app-wide profile side panel.
  const openProfile = useChatDockStore((s) => s.openProfile)
  const token = useAuthStore((s) => s.token)
  const user = useAuthStore((s) => s.user)
  const setUser = useAuthStore((s) => s.setUser)
  const fileInputRef = useRef<HTMLInputElement>(null)

  const [fullName, setFullName] = useState(user?.full_name || "")
  const [phone, setPhone] = useState(user?.phone || "")
  /**
   * THE LEARNING FACTS — and Profile is their ONLY editable owner (contract §2, owner
   * ruling R4: "these are onboarding answers, not secrets").
   *
   * Lucy may RECOMMEND a change ("you've been studying 8-10 hrs — update your
   * commitment?") and may open this screen. She may never write them. Neither may the
   * dashboard, settings, or any future surface. One owner per fact, or ownership drifts
   * the way the journey's next-action once did.
   */
  const [goal, setGoal] = useState(user?.goal || "")
  const [track, setTrack] = useState(user?.learning_track || "")
  const [experience, setExperience] = useState(user?.experience_level || "")
  const [commitment, setCommitment] = useState(user?.weekly_commitment || "")
  const [techs, setTechs] = useState<{ slug: string; name: string }[]>([])
  useEffect(() => {
    contentService.listTechnologies()
      .then((list) => setTechs(list.map((t) => ({ slug: t.slug, name: t.name }))))
      .catch(() => {})
  }, [])
  const [email, setEmail] = useState(user?.email || "")
  // Required by the backend only when the email changes (it re-routes password resets).
  const [emailPassword, setEmailPassword] = useState("")
  const [saving, setSaving] = useState(false)
  const [saved, setSaved] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const [uploadingAvatar, setUploadingAvatar] = useState(false)
  const [avatarError, setAvatarError] = useState<string | null>(null)

  const [followCounts, setFollowCounts] = useState<FollowCounts | null>(null)
  const [modal, setModal] = useState<ModalKind>(null)
  const [confirmRedo, setConfirmRedo] = useState(false)
  const [redoing, setRedoing] = useState(false)
  const [followers, setFollowers] = useState<PublicUser[] | null>(null)
  const [following, setFollowing] = useState<PublicUser[] | null>(null)
  const [listLoading, setListLoading] = useState(false)
  const [followError, setFollowError] = useState<string | null>(null)

  useEffect(() => {
    if (!token || !user?.id) return
    socialService.myCounts().then(setFollowCounts).catch(() => {})
  }, [token, user?.id])

  const handleRedoOnboarding = async () => {
    setRedoing(true)
    try {
      // Write the refreshed user back before navigating: a cached user still carrying
      // `onboarding_completed: true` would let the onboarding route bounce straight out.
      const fresh = await authService.resetOnboarding()
      setUser(fresh)
      router.push("/onboarding")
    } catch (err) {
      setError(extractError(err, "Could not restart onboarding"))
      setConfirmRedo(false)
    } finally {
      setRedoing(false)
    }
  }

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

  const [hydrated, setHydrated] = useState(false)
  useEffect(() => { setHydrated(true) }, [])

  // Callers run after an await; `epoch` is theirs from before it, so a logout
  // mid-save drops the write. A token rotated by the refresh interceptor in the
  // meantime is irrelevant here — setUser touches the profile only.
  const apply = (updated: any, epoch: number) => setUser(updated, epoch)

  // Auth comes from localStorage synchronously — without the mounted gate the
  // server renders GuestWall while a logged-in client's first paint renders the
  // profile → React #418 hydration mismatch (same pattern as the layout).
  if (!hydrated) return null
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
  const dirty =
    fullName.trim() !== (user?.full_name || "") ||
    phone.trim() !== (user?.phone || "") ||
    goal !== (user?.goal || "") ||
    track !== (user?.learning_track || "") ||
    experience !== (user?.experience_level || "") ||
    commitment !== (user?.weekly_commitment || "") ||
    emailDirty

  /** Q4 — goal and track SHAPE the plan, so changing them makes the current roadmap
   *  describe a journey the learner is no longer on. Regeneration is offered explicitly
   *  and never silent: a roadmap is an expensive artifact, and rebuilding one behind
   *  someone's back is the kind of surprise that costs trust. */
  const planShapingChanged = goal !== (user?.goal || "") || track !== (user?.learning_track || "")

  const handleSave = async () => {
    setSaving(true)
    setError(null)
    setSaved(false)
    const epoch = useAuthStore.getState().authEpoch
    try {
      const updated = await authService.updateProfile({
        full_name: fullName.trim() || user?.full_name,
        phone: phone.trim() || undefined,
        email: emailDirty ? email.trim() : undefined,
        current_password: emailDirty ? emailPassword : undefined,
        goal: goal || undefined,
        learning_track: track || undefined,
        experience_level: experience || undefined,
        weekly_commitment: commitment || undefined,
      })
      apply(updated, epoch)
      setEmailPassword("")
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
    const epoch = useAuthStore.getState().authEpoch
    try {
      const updated = await authService.uploadAvatar(file)
      apply(updated, epoch)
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

  const experienceLabel = user?.experience_level
    ? EXPERIENCE_LABELS[user.experience_level] || user.experience_level
    : null

  return (
    <div className="max-w-2xl mx-auto space-y-8 pb-16">
      {/* ── Hero identity ─────────────────────────────────────────────── */}
      <section className="relative overflow-hidden p-6 sm:p-8 rounded-3xl border border-[#3a4a40]/20 bg-gradient-to-br from-[#1b2721] to-[#141d18]">
        {/* soft accent glow, purely decorative */}
        <div className="pointer-events-none absolute -top-20 -right-16 w-56 h-56 rounded-full bg-primary/10 blur-3xl" />
        <div className="relative flex flex-col sm:flex-row items-center sm:items-start gap-5 text-center sm:text-left">
          <div className="relative shrink-0">
            <div className="w-24 h-24 rounded-full overflow-hidden border-2 border-primary/30 bg-[#233029] flex items-center justify-center ring-4 ring-primary/5">
              {user?.avatar_url ? (
                // eslint-disable-next-line @next/next/no-img-element
                <img src={user.avatar_url} alt="Profile" className="w-full h-full object-cover" />
              ) : (
                <UserIcon className="w-10 h-10 text-primary" />
              )}
            </div>
            <button
              type="button"
              onClick={() => fileInputRef.current?.click()}
              disabled={uploadingAvatar}
              title="Change photo"
              className="absolute bottom-0 right-0 w-8 h-8 rounded-full bg-primary text-[#04261b] flex items-center justify-center shadow-lg hover:opacity-90 active:scale-95 transition-all disabled:opacity-50"
            >
              {uploadingAvatar ? <Loader2 className="w-4 h-4 animate-spin" /> : <Camera className="w-4 h-4" />}
            </button>
            <input ref={fileInputRef} type="file" accept="image/png,image/jpeg,image/webp" className="hidden" onChange={handleAvatarChange} />
          </div>

          <div className="min-w-0 flex-1">
            <h1 className="font-title-md text-on-surface font-bold text-xl sm:text-2xl truncate">{user?.full_name || "Learner"}</h1>

            {/* email + verification badge */}
            <div className="flex items-center justify-center sm:justify-start gap-2 mt-1 flex-wrap">
              <span className="font-body-sm text-on-surface-variant truncate max-w-[16rem]">{user?.email}</span>
              {user?.email_verified ? (
                <span className="inline-flex items-center gap-1 text-[11px] font-semibold px-2 py-0.5 rounded-full bg-primary/15 text-primary">
                  <ShieldCheck className="w-3 h-3" /> Verified
                </span>
              ) : (
                <span className="inline-flex items-center gap-1 text-[11px] font-semibold px-2 py-0.5 rounded-full bg-amber-400/15 text-amber-400">
                  <ShieldAlert className="w-3 h-3" /> Unverified
                </span>
              )}
            </div>

            {experienceLabel && (
              <span className="inline-block mt-3 text-xs font-semibold px-2.5 py-1 rounded-full bg-[#233029] text-on-surface-variant border border-[#3a4a40]/30">
                {experienceLabel}
              </span>
            )}

            {/* Instagram-style follower/following counts — opens a modal in place */}
            <div className="flex items-center justify-center sm:justify-start gap-5 mt-4">
              <button onClick={() => openModal("followers")} className="text-sm hover:text-primary transition-colors">
                <strong className="text-on-surface">{followCounts?.followers ?? "—"}</strong>{" "}
                <span className="text-on-surface-variant">followers</span>
              </button>
              <span className="w-px h-4 bg-[#3a4a40]/40" />
              <button onClick={() => openModal("following")} className="text-sm hover:text-primary transition-colors">
                <strong className="text-on-surface">{followCounts?.following ?? "—"}</strong>{" "}
                <span className="text-on-surface-variant">following</span>
              </button>
            </div>

            {avatarError && <p className="text-xs text-red-400 mt-2">{avatarError}</p>}
          </div>
        </div>
      </section>

      {followError && <div className="rounded-lg bg-red-500/10 border border-red-500/20 p-3 text-sm text-red-400">{followError}</div>}

      {/* ── Your content ──────────────────────────────────────────────── */}
      <div className="space-y-3">
        <p className="text-xs font-semibold uppercase tracking-wider text-on-surface-variant/70 px-1">Your content</p>
        <div className="grid grid-cols-3 gap-3">
          {user?.id && (
            <button onClick={() => openProfile(user.id)} className="group flex flex-col items-center gap-2 p-4 rounded-2xl border border-[#3a4a40]/20 bg-[#18221d]/40 hover:border-primary/40 hover:bg-[#18221d]/80 transition-all">
              <span className="w-10 h-10 rounded-xl bg-primary/10 flex items-center justify-center group-hover:bg-primary/20 transition-colors">
                <Trophy className="w-5 h-5 text-primary" />
              </span>
              <span className="text-xs font-semibold text-on-surface text-center leading-tight">Achievements</span>
            </button>
          )}
          <Link href="/notes" className="group flex flex-col items-center gap-2 p-4 rounded-2xl border border-[#3a4a40]/20 bg-[#18221d]/40 hover:border-primary/40 hover:bg-[#18221d]/80 transition-all">
            <span className="w-10 h-10 rounded-xl bg-primary/10 flex items-center justify-center group-hover:bg-primary/20 transition-colors">
              <NotebookPen className="w-5 h-5 text-primary" />
            </span>
            <span className="text-xs font-semibold text-on-surface text-center leading-tight">My Notes</span>
          </Link>
          <Link href="/saved" className="group flex flex-col items-center gap-2 p-4 rounded-2xl border border-[#3a4a40]/20 bg-[#18221d]/40 hover:border-primary/40 hover:bg-[#18221d]/80 transition-all">
            <span className="w-10 h-10 rounded-xl bg-primary/10 flex items-center justify-center group-hover:bg-primary/20 transition-colors">
              <Bookmark className="w-5 h-5 text-primary" />
            </span>
            <span className="text-xs font-semibold text-on-surface text-center leading-tight">Saved</span>
          </Link>
        </div>
      </div>

      {/* ── Account settings ──────────────────────────────────────────── */}
      <div className="space-y-3">
        <p className="text-xs font-semibold uppercase tracking-wider text-on-surface-variant/70 px-1">Account settings</p>
        <section className="p-6 rounded-2xl border border-[#3a4a40]/20 bg-[#18221d]/40 space-y-4">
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
            {emailDirty ? (
              <>
                <p className="text-xs text-amber-400 mt-1.5">
                  Changing your email will mark it unverified — we'll send a new verification link to the new address.
                </p>
                <label htmlFor="email-change-password" className="block font-body-sm text-on-surface-variant mt-3 mb-2">
                  Current password
                </label>
                <input
                  id="email-change-password"
                  type="password"
                  autoComplete="current-password"
                  value={emailPassword}
                  onChange={(e) => setEmailPassword(e.target.value)}
                  placeholder="Confirm it's you to change your email"
                  className="w-full bg-surface-container-low border border-outline-variant rounded-lg px-4 py-3 text-on-surface focus:ring-2 focus:ring-primary/50 focus:border-primary outline-none transition-all"
                />
              </>
            ) : user?.email_verified ? (
              <p className="flex items-center gap-1.5 text-xs text-primary mt-1.5">
                <ShieldCheck className="w-3.5 h-3.5" /> This email is verified.
              </p>
            ) : verifySent ? (
              <p className="text-xs text-on-surface-variant mt-1.5">
                Verification link sent to <span className="text-on-surface">{user?.email}</span>. Open the link in your inbox to confirm.
              </p>
            ) : (
              <button
                type="button"
                onClick={handleSendVerification}
                disabled={sendingVerify}
                className="inline-flex items-center gap-2 text-xs font-bold text-primary hover:underline mt-2 disabled:opacity-50"
              >
                {sendingVerify ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Mail className="w-3.5 h-3.5" />}
                {sendingVerify ? "Sending…" : "Send verification email"}
              </button>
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
          {/* ── The learning facts. Profile is their only editable owner (R4). ── */}
          <div className="pt-2 border-t border-outline-variant/10">
            <p className="text-xs font-semibold uppercase tracking-wider text-on-surface-variant/70 mb-3">
              Your learning
            </p>
            <div className="space-y-4">
              <div>
                <label className="block font-body-sm text-on-surface-variant mb-2">Learning goal</label>
                <select value={goal} onChange={(e) => setGoal(e.target.value)}
                  className="w-full bg-surface-container-low border border-outline-variant rounded-lg px-4 py-3 text-on-surface focus:ring-2 focus:ring-primary/50 focus:border-primary outline-none transition-all">
                  <option value="">Not set</option>
                  {Object.entries(GOAL_LABELS).map(([v, l]) => <option key={v} value={v}>{l}</option>)}
                </select>
              </div>
              <div>
                <label className="block font-body-sm text-on-surface-variant mb-2">Track</label>
                <select value={track} onChange={(e) => setTrack(e.target.value)}
                  className="w-full bg-surface-container-low border border-outline-variant rounded-lg px-4 py-3 text-on-surface focus:ring-2 focus:ring-primary/50 focus:border-primary outline-none transition-all">
                  <option value="">Not set</option>
                  {techs.map((t) => <option key={t.slug} value={t.slug}>{t.name}</option>)}
                </select>
              </div>
              <div>
                <label className="block font-body-sm text-on-surface-variant mb-2">Experience</label>
                <select value={experience} onChange={(e) => setExperience(e.target.value)}
                  className="w-full bg-surface-container-low border border-outline-variant rounded-lg px-4 py-3 text-on-surface focus:ring-2 focus:ring-primary/50 focus:border-primary outline-none transition-all">
                  <option value="">Not set</option>
                  {EXPERIENCE_CHOICES.map((e) => <option key={e.value} value={e.value}>{e.label}</option>)}
                </select>
              </div>
              <div>
                <label className="block font-body-sm text-on-surface-variant mb-2">Weekly commitment</label>
                <select value={commitment} onChange={(e) => setCommitment(e.target.value)}
                  className="w-full bg-surface-container-low border border-outline-variant rounded-lg px-4 py-3 text-on-surface focus:ring-2 focus:ring-primary/50 focus:border-primary outline-none transition-all">
                  <option value="">Not set</option>
                  {COMMITMENT_CHOICES.map((c) => <option key={c.value} value={c.value}>{c.label}</option>)}
                </select>
              </div>
              {planShapingChanged && (
                /* Q4 — explicit, never silent. The learner is told their plan will need
                   rebuilding BEFORE they save, not surprised by it afterwards. */
                <p className="text-xs text-amber-300/90 bg-amber-400/10 border border-amber-400/20 rounded-lg px-3 py-2">
                  Changing your goal or track means your roadmap no longer matches. You'll
                  be able to rebuild it after saving.
                </p>
              )}
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3 pt-2">
            <button
              type="button"
              onClick={handleSave}
              disabled={saving || !dirty || (emailDirty && !emailPassword)}
              className="bg-primary text-[#04261b] px-6 py-2.5 rounded-lg font-bold hover:opacity-90 active:scale-95 transition-all disabled:opacity-40 disabled:cursor-not-allowed inline-flex items-center gap-2"
            >
              {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : saved ? <CheckCircle2 className="w-4 h-4" /> : null}
              {saving ? "Saving…" : saved ? "Saved" : "Save changes"}
            </button>
            {/* This used to jump straight to /onboarding with the old answers pre-filled,
                which is not a redo: the learner re-read their previous choices and their old
                goal stayed active. It now RESETS first (server-side), so onboarding starts
                genuinely blank and exactly one goal can be active afterwards. */}
            <button
              type="button"
              onClick={() => setConfirmRedo(true)}
              title="Start onboarding again — your progress and demonstrated skills are kept."
              className="inline-flex items-center gap-2 text-sm font-semibold text-on-surface-variant hover:text-primary transition-colors"
            >
              <RotateCcw className="w-4 h-4" /> Redo onboarding
            </button>
          </div>
        </section>

        {/* Change password now lives on its own page (/change-password) — a
            security-sensitive action with its own validation and forced-logout
            flow deserves a focused screen, not a subsection here. */}
        <Link
          href="/change-password"
          className="group flex items-center justify-between gap-3 p-6 rounded-2xl border border-[#3a4a40]/20 bg-[#18221d]/40 hover:border-primary/40 hover:bg-[#18221d]/80 transition-all"
        >
          <div className="flex items-center gap-3">
            <span className="w-10 h-10 rounded-xl bg-primary/10 flex items-center justify-center group-hover:bg-primary/20 transition-colors shrink-0">
              <KeyRound className="w-5 h-5 text-primary" />
            </span>
            <div>
              <p className="text-sm font-semibold text-on-surface">Change password</p>
              <p className="text-xs text-on-surface-variant">Update your account password</p>
            </div>
          </div>
          <ChevronRight className="w-4 h-4 text-on-surface-variant group-hover:text-primary transition-colors shrink-0" />
        </Link>

        <PushNotificationToggle />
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

      {/* Deliberately NOT phrased as a destructive action — nothing the learner earned is
          deleted. Saying "start over" without that reassurance is how a safe action gets
          read as a dangerous one and stops being used. */}
      {confirmRedo && (
        <Modal
          onClose={() => (redoing ? null : setConfirmRedo(false))}
          title="Start over?"
          icon={<RotateCcw className="w-5 h-5 text-primary" />}
          footer={
            <div className="flex flex-wrap justify-end gap-2">
              <button
                type="button"
                onClick={() => setConfirmRedo(false)}
                disabled={redoing}
                className="px-4 py-2 rounded-lg text-sm font-semibold text-on-surface-variant hover:text-on-surface transition-colors disabled:opacity-50"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={handleRedoOnboarding}
                disabled={redoing}
                className="px-4 py-2 rounded-lg bg-primary text-[#04261b] text-sm font-bold hover:opacity-90 transition-all disabled:opacity-50 inline-flex items-center gap-2"
              >
                {redoing && <Loader2 className="w-4 h-4 animate-spin" />}
                {redoing ? "Starting over…" : "Redo onboarding"}
              </button>
            </div>
          }
        >
          <p className="text-sm text-on-surface-variant">
            Your current goal will be paused. Your learning progress and demonstrated skills
            are kept — anything you have already proved still counts toward your next journey.
          </p>
        </Modal>
      )}
    </div>
  )
}
