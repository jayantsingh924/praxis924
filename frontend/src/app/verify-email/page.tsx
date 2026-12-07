/*
 * Praxis924 — email verification landing page (opened from the emailed link).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { Suspense, useEffect, useState } from "react"
import { useRouter, useSearchParams } from "next/navigation"
import { CheckCircle2, XCircle, Loader2 } from "lucide-react"
import { useAuthStore } from "@/shared/session/use-auth-store"
import { authService } from "@/domains/identity/api/auth-service"
import { AuroraBackdrop } from "@/shared/layout/site-chrome"
import { useGlassSpotlight } from "@/shared/motion/use-glass-spotlight"

function VerifyEmailInner() {
  useGlassSpotlight()
  const router = useRouter()
  const params = useSearchParams()
  const token = params.get("token")
  const authToken = useAuthStore((s) => s.token)
  const setUser = useAuthStore((s) => s.setUser)

  const [status, setStatus] = useState<"pending" | "success" | "error">("pending")
  const [message, setMessage] = useState("")

  useEffect(() => {
    if (!token) {
      setStatus("error")
      setMessage("Missing verification token.")
      return
    }
    if (!authToken) {
      setStatus("error")
      setMessage("Please sign in first, then open this link again.")
      return
    }
    const epoch = useAuthStore.getState().authEpoch
    authService.confirmEmailVerification(token)
      .then((updated) => {
        setUser(updated, epoch)
        setStatus("success")
      })
      .catch((err) => {
        const detail = err.response?.data?.error?.message ?? err.response?.data?.detail
        setMessage(typeof detail === "string" ? detail : "Verification link is invalid or has expired.")
        setStatus("error")
      })
  }, [token, authToken])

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
            <p className="text-on-surface-variant mb-6">Your email address has been confirmed.</p>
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
        <button
          type="button"
          onClick={() => router.push(authToken ? "/profile" : "/login")}
          className="bg-primary text-[#04261b] px-8 py-3 rounded-xl font-bold shadow-[0_8px_24px_rgba(16,224,160,0.4)] active:scale-95 transition-all"
        >
          {authToken ? "Go to Profile" : "Go to Login"}
        </button>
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
