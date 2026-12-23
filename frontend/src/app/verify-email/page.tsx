/*
 * Praxis924 — email verification landing page (opened from the emailed link).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { Suspense, useEffect, useRef, useState } from "react"
import { useRouter, useSearchParams } from "next/navigation"
import { CheckCircle2, XCircle, Loader2, UserRoundX } from "lucide-react"
import { useAuthStore } from "@/shared/session/use-auth-store"
import { authService } from "@/domains/identity/api/auth-service"
import { verifyNextStep } from "@/domains/identity/lib/verify-next"
import { AuroraBackdrop } from "@/shared/layout/site-chrome"
import { useGlassSpotlight } from "@/shared/motion/use-glass-spotlight"

function VerifyEmailInner() {
  useGlassSpotlight()
  const router = useRouter()
  const params = useSearchParams()
  const token = params.get("token")
  const authToken = useAuthStore((s) => s.token)
  const user = useAuthStore((s) => s.user)
  const setUser = useAuthStore((s) => s.setUser)
  const clearAuth = useAuthStore((s) => s.clearAuth)

  // "other" = the link belongs to a different account than the one signed in (D12).
  const [status, setStatus] = useState<"pending" | "success" | "error" | "other">("pending")
  const [message, setMessage] = useState("")
  const ran = useRef(false)

  useEffect(() => {
    if (ran.current) return
    ran.current = true
    if (!token) {
      setStatus("error")
      setMessage("Missing verification token.")
      return
    }
    // fix-first-learner-onboarding D12 (audit F10): no sign-in needed. The link used to say
    // "Please sign in first", to a learner who could not sign in until they verified.
    const epoch = useAuthStore.getState().authEpoch
    authService.verifyEmail(token)
      .then(async () => {
        if (useAuthStore.getState().token) {
          try { setUser(await authService.getProfile(), epoch) } catch { /* the verify itself succeeded */ }
        }
        setStatus("success")
      })
      .catch((err) => {
        const e = err.response?.data?.error
        if (e?.code === "VERIFY_OTHER_ACCOUNT") {
          setStatus("other")
          setMessage(e.message)
          return
        }
        const detail = e?.message ?? err.response?.data?.detail
        setMessage(typeof detail === "string" ? detail : "Verification link is invalid or has expired.")
        setStatus("error")
      })
  }, [token, setUser])

  const next = verifyNextStep(Boolean(authToken), user?.onboarding_state?.state)

  return (
    <div className="relative overflow-hidden flex flex-col min-h-screen bg-[#0f1714] text-[#eaf2ed] items-center justify-center p-6">
      {/* Shared ambient backdrop. `relative overflow-hidden` on the parent is
          required — the glows are 130px-blurred circles positioned outside the box
          and would otherwise widen the document. */}
      <AuroraBackdrop variant="page" particles={10} />

      <div className="relative z-10 max-w-md w-full glass-card rounded-2xl p-stack-lg shadow-2xl text-center py-stack-lg">
        {status === "pending" && (
          <>
            <Loader2 className="w-12 h-12 text-primary animate-spin mx-auto mb-6" />
            <h2 className="text-xl font-bold mb-2">Verifying your email…</h2>
          </>
        )}
        {status === "success" && (
          <>
            <div className="w-20 h-20 bg-primary/20 text-primary rounded-full flex items-center justify-center mx-auto mb-6">
              <CheckCircle2 className="w-12 h-12" />
            </div>
            <h2 className="text-xl font-bold mb-2">Email verified!</h2>
            <p className="text-on-surface-variant mb-6">Your email address has been confirmed.{!authToken && " You can sign in now."}</p>
          </>
        )}
        {status === "error" && (
          <>
            <div className="w-20 h-20 bg-red-500/10 text-red-400 rounded-full flex items-center justify-center mx-auto mb-6">
              <XCircle className="w-12 h-12" />
            </div>
            <h2 className="text-xl font-bold mb-2">Verification failed</h2>
            <p className="text-on-surface-variant mb-6">{message}</p>
          </>
        )}
        {status === "other" && (
          <>
            <div className="w-20 h-20 bg-amber-500/10 text-amber-300 rounded-full flex items-center justify-center mx-auto mb-6">
              <UserRoundX className="w-12 h-12" />
            </div>
            <h2 className="text-xl font-bold mb-2">This link is for another account</h2>
            <p className="text-on-surface-variant mb-6" data-testid="verify-other-account">{message}</p>
          </>
        )}
        {status === "other" ? (
          <button
            type="button"
            onClick={() => { clearAuth(); window.location.reload() }}
            className="bg-primary text-[#04261b] px-8 py-3 rounded-xl font-bold shadow-[0_8px_24px_rgba(16,224,160,0.4)] active:scale-95 transition-all"
          >
            Sign out and verify
          </button>
        ) : status !== "pending" && (
          <button
            type="button"
            onClick={() => router.push(status === "success" ? next.href : authToken ? "/profile" : "/login")}
            className="bg-primary text-[#04261b] px-8 py-3 rounded-xl font-bold shadow-[0_8px_24px_rgba(16,224,160,0.4)] active:scale-95 transition-all"
          >
            {status === "success" ? next.label : authToken ? "Go to Profile" : "Go to Login"}
          </button>
        )}
      </div>
    </div>
  )
}

export default function VerifyEmailPage() {
  return (
    <Suspense fallback={null}>
      <VerifyEmailInner />
    </Suspense>
  )
}
