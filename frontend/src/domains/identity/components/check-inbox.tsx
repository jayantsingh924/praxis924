/*
 * Praxis924 — "check your inbox" with a resend link (fix-first-learner-onboarding 9.2).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Shown when sign-in fails with `EMAIL_UNVERIFIED`. The audit (F11) found a learner who had
 * just registered being told "if you already have an account, log in". The resend call is
 * public and always answers the same way, so this screen reveals nothing about the address.
 */
"use client"

import { useEffect, useState } from "react"
import Link from "next/link"
import { MailCheck, LoaderCircle } from "lucide-react"
import { authService } from "../api/auth-service"

const COOLDOWN_S = 30

export function CheckInbox({ email, onBack, backLabel = "Use another email", showSignInLink = true }: {
  email: string
  onBack?: () => void
  backLabel?: string
  /** Off on /login itself, where "Sign in" would link to the page already open. */
  showSignInLink?: boolean
}) {
  const [busy, setBusy] = useState(false)
  const [note, setNote] = useState<string | null>(null)
  const [wait, setWait] = useState(0)

  useEffect(() => {
    if (wait <= 0) return
    const id = setTimeout(() => setWait((w) => w - 1), 1000)
    return () => clearTimeout(id)
  }, [wait])

  const resend = async () => {
    setBusy(true)
    setNote(null)
    try {
      await authService.resendVerification(email)
      setNote("Sent. Check your inbox, and the spam folder too.")
      setWait(COOLDOWN_S)
    } catch (err: any) {
      setNote(err?.response?.status === 429
        ? "Too many tries from this network. Please wait a while and try again."
        : "We couldn't send it just now. Please try again in a minute.")
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="p-stack-lg space-y-5 text-center" data-testid="check-inbox">
      <div className="w-16 h-16 mx-auto rounded-full bg-primary/15 text-primary flex items-center justify-center">
        <MailCheck aria-hidden="true" className="w-8 h-8" />
      </div>
      <div className="space-y-2">
        <h2 className="font-headline-md text-on-surface">Check your inbox</h2>
        <p className="font-body-base text-on-surface-variant">
          We sent a link to <strong className="text-on-surface break-all">{email}</strong>. Open it to
          confirm your email, then sign in.
        </p>
      </div>
      <button
        type="button" onClick={resend} disabled={busy || wait > 0}
        className="w-full py-3 rounded-lg border border-primary/40 text-primary font-title-sm hover:bg-primary/10 transition-colors disabled:opacity-60 flex items-center justify-center gap-2"
      >
        {busy && <LoaderCircle aria-hidden="true" className="w-4 h-4 animate-spin" />}
        {wait > 0 ? `Resend in ${wait}s` : "Resend the link"}
      </button>
      {note && <p className="text-sm text-on-surface-variant" role="status">{note}</p>}
      <p className="font-body-sm text-on-surface-variant">
        {showSignInLink && <>Already confirmed? <Link className="text-primary hover:underline" href="/login">Sign in</Link></>}
        {showSignInLink && onBack && " · "}
        {onBack && <button type="button" className="text-primary hover:underline" onClick={onBack}>{backLabel}</button>}
      </p>
    </div>
  )
}
