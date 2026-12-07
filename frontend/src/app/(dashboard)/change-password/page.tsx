/*
 * Praxis924 — self-service change password (separate page, linked from the
 * account menu and the profile page). Requires the current password, unlike
 * /reset-password which redeems a mailed token — see
 * backend/app/api/v1/users.py::change_my_password for the full contract.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect, useRef, useState } from "react"
import { useRouter } from "next/navigation"
import Link from "next/link"
import { ArrowLeft, KeyRound, Loader2, CheckCircle2, Circle, Eye, EyeOff, XCircle } from "lucide-react"
import { useAuthStore } from "@/shared/session/use-auth-store"
import { authService } from "@/domains/identity/api/auth-service"
import { extractError } from "@/shared/api/errors"
import { GuestWall } from "@/domains/identity/components/guest-wall"

// Mirrors backend/app/core/passwords.py's policy (MIN_LENGTH + letter/number rule) so
// the field can show live feedback instead of waiting for a 422 round trip. The
// common-password blocklist stays server-only — duplicating that list here would drift.
const PASSWORD_MIN_LENGTH = 10

// How long to sit still on the Current-password field before actually checking it
// against the account (POST /users/me/password/verify-current). Debounced rather
// than checked on every keystroke — a check per character would both hammer the
// backend and race its own per-account throttle just from someone typing normally.
const CURRENT_PW_CHECK_DEBOUNCE_MS = 600

type CurrentPwCheckStatus = "idle" | "checking" | "valid" | "invalid"

function ChecklistItem({ met, label }: { met: boolean; label: string }) {
  return (
    <li className={`flex items-center gap-1.5 text-xs transition-colors ${met ? "text-primary" : "text-on-surface-variant/70"}`}>
      {met ? <CheckCircle2 className="w-3.5 h-3.5 shrink-0" /> : <Circle className="w-3.5 h-3.5 shrink-0" />}
      {label}
    </li>
  )
}

export default function ChangePasswordPage() {
  const router = useRouter()
  const token = useAuthStore((s) => s.token)
  const clearAuth = useAuthStore((s) => s.clearAuth)

  // Auth comes from localStorage synchronously — without the mounted gate the
  // server renders GuestWall while a logged-in client's first paint sees the real
  // user, hydration-mismatching (React #418). Same pattern as profile/page.tsx.
  const [mounted, setMounted] = useState(false)
  useEffect(() => { setMounted(true) }, [])

  const [currentPassword, setCurrentPassword] = useState("")
  const [newPassword, setNewPassword] = useState("")
  const [confirmPassword, setConfirmPassword] = useState("")
  const [showCurrentPw, setShowCurrentPw] = useState(false)
  const [changing, setChanging] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [done, setDone] = useState(false)

  // Live "is this actually my password?" check against the account, debounced
  // while typing. `checkTokenRef` guards against an in-flight response for an
  // older value landing after a newer keystroke — only the latest request's
  // result is ever applied.
  const [currentPwCheck, setCurrentPwCheck] = useState<CurrentPwCheckStatus>("idle")
  const [currentPwCheckNote, setCurrentPwCheckNote] = useState<string | null>(null)
  const checkTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const checkTokenRef = useRef(0)

  useEffect(() => {
    if (checkTimerRef.current) clearTimeout(checkTimerRef.current)
    setCurrentPwCheckNote(null)
    if (!currentPassword) {
      setCurrentPwCheck("idle")
      return
    }
    setCurrentPwCheck("checking")
    const myToken = ++checkTokenRef.current
    checkTimerRef.current = setTimeout(async () => {
      try {
        const { valid } = await authService.verifyCurrentPassword(currentPassword)
        if (checkTokenRef.current !== myToken) return // superseded by a newer keystroke
        setCurrentPwCheck(valid ? "valid" : "invalid")
      } catch (err: any) {
        if (checkTokenRef.current !== myToken) return
        if (err?.response?.status === 429) {
          setCurrentPwCheck("idle")
          setCurrentPwCheckNote(extractError(err, "Too many attempts — please wait a moment."))
        } else {
          // Fail silent/open: a network hiccup must not block the field — the
          // real gate is still the server-side check at submit time.
          setCurrentPwCheck("idle")
        }
      }
    }, CURRENT_PW_CHECK_DEBOUNCE_MS)
    return () => { if (checkTimerRef.current) clearTimeout(checkTimerRef.current) }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [currentPassword])

  const newPwHasLength = newPassword.length >= PASSWORD_MIN_LENGTH
  const newPwHasLetter = /[A-Za-z]/.test(newPassword)
  const newPwHasNumber = /\d/.test(newPassword)
  const newPwDiffersFromCurrent = newPassword.length === 0 || !currentPassword || newPassword !== currentPassword
  const newPwMatchesConfirm = confirmPassword.length === 0 || newPassword === confirmPassword
  const newPasswordValid = newPwHasLength && newPwHasLetter && newPwHasNumber
  const canSubmit =
    !!currentPassword &&
    currentPwCheck !== "invalid" &&
    newPasswordValid &&
    newPassword === confirmPassword &&
    newPassword !== currentPassword

  if (!mounted) return null
  if (!token) {
    return (
      <GuestWall
        icon={<KeyRound className="w-7 h-7 text-primary" />}
        feature="Change Password"
        description="Sign in to change your account password."
        bullets={["Update your password", "Signs you out of this session for security"]}
      />
    )
  }

  const handleSubmit = async () => {
    setError(null)
    // The button is already disabled while invalid, so reaching here with a bad
    // form only happens via a stray Enter-key submit — the checklist/inline
    // messages above are always live, this is just a last-resort net.
    if (!canSubmit) {
      if (currentPwCheck === "invalid") setError("Your current password is incorrect.")
      else if (newPassword !== confirmPassword) setError("New password and confirmation don't match.")
      else if (newPassword === currentPassword) setError("New password must be different from your current password.")
      else setError("Please fix the highlighted requirements below.")
      return
    }
    setChanging(true)
    try {
      await authService.changePassword(currentPassword, newPassword)
      // The backend revokes every token minted under the old password —
      // including this session's own — the moment the write commits, so this
      // is a forced logout, not a save-in-place.
      setDone(true)
      setCurrentPassword("")
      setNewPassword("")
      setConfirmPassword("")
      setTimeout(() => {
        clearAuth()
        router.push("/login")
      }, 1800)
    } catch (err: any) {
      setError(extractError(err, "Could not change password."))
    } finally {
      setChanging(false)
    }
  }

  return (
    <div className="max-w-lg mx-auto space-y-6 pb-16">
      <Link href="/profile" className="inline-flex items-center gap-1.5 text-sm text-on-surface-variant hover:text-primary transition-colors">
        <ArrowLeft className="w-4 h-4" /> Back to profile
      </Link>

      <section className="p-6 sm:p-8 rounded-2xl border border-[#3a4a40]/20 bg-[#18221d]/40 space-y-4">
        <div className="flex items-center gap-2 text-on-surface font-bold text-lg">
          <KeyRound className="w-5 h-5 text-primary" /> Change password
        </div>

        {error && (
          <div className="rounded-lg bg-red-500/10 border border-red-500/20 p-3 text-xs text-red-400">{error}</div>
        )}

        {done ? (
          <p className="flex items-center gap-1.5 text-sm text-primary">
            <CheckCircle2 className="w-4 h-4" /> Password updated. Signing you out so you can log back in with it…
          </p>
        ) : (
          <>
            <div>
              <label className="block font-body-sm text-on-surface-variant mb-2">Current password</label>
              <div className="relative">
                <input
                  type={showCurrentPw ? "text" : "password"}
                  value={currentPassword}
                  onChange={(e) => setCurrentPassword(e.target.value)}
                  autoComplete="current-password"
                  className={`w-full bg-surface-container-low border rounded-lg px-4 py-3 pr-20 text-on-surface focus:ring-2 focus:ring-primary/50 outline-none transition-all ${
                    currentPwCheck === "invalid"
                      ? "border-red-500/40 focus:border-red-500/60"
                      : currentPwCheck === "valid"
                      ? "border-primary/40 focus:border-primary/60"
                      : "border-outline-variant focus:border-primary"
                  }`}
                />
                {/* Live status (spinner / check / X) sits left of the show/hide toggle. */}
                <span className="absolute right-11 top-1/2 -translate-y-1/2 flex items-center">
                  {currentPwCheck === "checking" && <Loader2 className="w-4 h-4 text-on-surface-variant animate-spin" />}
                  {currentPwCheck === "valid" && <CheckCircle2 className="w-4 h-4 text-primary" />}
                  {currentPwCheck === "invalid" && <XCircle className="w-4 h-4 text-red-400" />}
                </span>
                <button
                  type="button"
                  onClick={() => setShowCurrentPw((v) => !v)}
                  tabIndex={-1}
                  aria-label={showCurrentPw ? "Hide password" : "Show password"}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-on-surface-variant hover:text-on-surface transition-colors"
                >
                  {showCurrentPw ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
              {/* Live check against the account (POST /users/me/password/verify-current),
                  debounced while typing — flags a typo before the learner ever reaches
                  submit, instead of only after a full round trip through the form. */}
              {currentPwCheck === "invalid" && (
                <p className="flex items-center gap-1.5 text-xs text-red-400 mt-1.5">
                  <XCircle className="w-3.5 h-3.5 shrink-0" /> That's not your current password. Try again.
                </p>
              )}
              {currentPwCheckNote && (
                <p className="text-xs text-amber-400 mt-1.5">{currentPwCheckNote}</p>
              )}
            </div>

            <div>
              <label className="block font-body-sm text-on-surface-variant mb-2">New password</label>
              <input
                type="text"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                autoComplete="new-password"
                placeholder="At least 10 characters"
                className={`w-full bg-surface-container-low border rounded-lg px-4 py-3 text-on-surface focus:ring-2 focus:ring-primary/50 outline-none transition-all ${
                  newPassword && !newPasswordValid
                    ? "border-red-500/40 focus:border-red-500/60"
                    : "border-outline-variant focus:border-primary"
                }`}
              />
              {/* Live requirements checklist — mirrors backend/app/core/passwords.py, and
                  updates on every keystroke (no blur/submit gate) so a learner sees what's
                  missing while typing, not after a 422 or a click. */}
              {newPassword.length > 0 && (
                <ul className="mt-2 space-y-1">
                  <ChecklistItem met={newPwHasLength} label={`At least ${PASSWORD_MIN_LENGTH} characters`} />
                  <ChecklistItem met={newPwHasLetter && newPwHasNumber} label="At least one letter and one number" />
                  <ChecklistItem met={newPwDiffersFromCurrent} label="Different from your current password" />
                </ul>
              )}
            </div>

            <div>
              <label className="block font-body-sm text-on-surface-variant mb-2">Confirm new password</label>
              <input
                type="password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                autoComplete="new-password"
                className={`w-full bg-surface-container-low border rounded-lg px-4 py-3 text-on-surface focus:ring-2 focus:ring-primary/50 outline-none transition-all ${
                  confirmPassword && !newPwMatchesConfirm
                    ? "border-red-500/40 focus:border-red-500/60"
                    : "border-outline-variant focus:border-primary"
                }`}
              />
              {confirmPassword && !newPwMatchesConfirm && (
                <p className="text-xs text-red-400 mt-1.5">Passwords don't match.</p>
              )}
            </div>

            <p className="text-xs text-on-surface-variant/70">
              Changing your password signs you out of this session — you'll need to log back in with the new one.
            </p>

            <button
              type="button"
              onClick={handleSubmit}
              disabled={changing || !canSubmit}
              className="bg-primary text-[#04261b] px-6 py-2.5 rounded-lg font-bold hover:opacity-90 active:scale-95 transition-all disabled:opacity-40 disabled:cursor-not-allowed inline-flex items-center gap-2"
            >
              {changing ? <Loader2 className="w-4 h-4 animate-spin" /> : <KeyRound className="w-4 h-4" />}
              {changing ? "Updating…" : "Change password"}
            </button>
          </>
        )}
      </section>
    </div>
  )
}
