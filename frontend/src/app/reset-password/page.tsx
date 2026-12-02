/*
 * Praxis924 — password reset landing page (opened from the emailed link).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { Suspense, useState } from "react"
import Link from "next/link"
import { useRouter, useSearchParams } from "next/navigation"
import { ArrowLeft, CheckCircle2, XCircle } from "lucide-react"
import { authService } from "../../services/auth-service"
import { BrandLogo } from "../../components/brand-logo"
import { AuroraBackdrop } from "../../components/site-chrome"
import { useGlassSpotlight } from "../../components/motion/use-glass-spotlight"

function ResetPasswordInner() {
  useGlassSpotlight()
  const router = useRouter()
  const params = useSearchParams()
  const token = params.get("token")

  const [password, setPassword] = useState("")
  const [confirmPassword, setConfirmPassword] = useState("")
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)

    if (!token) {
      setError("Missing reset token. Open the link from your email again.")
      return
    }
    if (password.length < 8) {
      setError("Password must be at least 8 characters.")
      return
    }
    if (password !== confirmPassword) {
      setError("Passwords do not match.")
      return
    }

    setLoading(true)
    try {
      await authService.resetPassword(token, password)
      setSuccess(true)
    } catch (err: any) {
      const detail = err.response?.data?.error?.message ?? err.response?.data?.detail
      setError(typeof detail === "string" ? detail : "Reset link is invalid or has expired.")
    } finally {
      setLoading(false)
    }
  }

  if (!token && !success) {
    return (
      <div className="bg-surface text-on-surface min-h-screen flex flex-col items-center justify-center p-6">
        <div className="max-w-md w-full glass-card rounded-xl p-stack-lg text-center">
          <div className="w-20 h-20 bg-red-500/10 text-red-400 rounded-full flex items-center justify-center mx-auto mb-6">
            <XCircle className="w-12 h-12" />
          </div>
          <h2 className="text-xl font-bold mb-2">Invalid reset link</h2>
          <p className="text-on-surface-variant mb-6">This link is missing a reset token. Request a new one.</p>
          <Link href="/forgot-password" className="text-primary font-bold hover:underline">
            Request reset link
          </Link>
        </div>
      </div>
    )
  }

  return (
    <div className="bg-surface text-on-surface min-h-screen flex flex-col items-center justify-center relative overflow-hidden">
      {/* Shared ambient backdrop. This page previously had none at all, so arriving
          here from the emailed link dropped you onto a flat surface. */}
      <AuroraBackdrop variant="page" particles={10} />

      <Link
        href="/login"
        className="absolute top-6 left-6 z-20 flex items-center gap-1.5 text-sm text-on-surface-variant hover:text-primary transition-colors"
      >
        <ArrowLeft className="w-4 h-4" /> Back to login
      </Link>

      <main className="relative z-10 w-full max-w-container-max px-gutter flex flex-col items-center justify-center">
        <div className="mb-stack-lg">
          <BrandLogo />
        </div>

        <section className="glass-card w-full max-w-md p-stack-lg rounded-xl shadow-2xl ai-accent-gradient">
          {success ? (
            <div className="text-center">
              <div className="w-20 h-20 bg-primary/20 text-primary rounded-full flex items-center justify-center mx-auto mb-6">
                <CheckCircle2 className="w-12 h-12" />
              </div>
              <h2 className="text-xl font-bold mb-2">Password updated</h2>
              <p className="text-on-surface-variant mb-6">You can now sign in with your new password.</p>
              <button
                type="button"
                onClick={() => router.push("/login")}
                className="w-full h-12 bg-primary-container text-on-primary-container font-bold rounded-lg hover:bg-primary transition-all"
              >
                Go to login
              </button>
            </div>
          ) : (
            <>
              <header className="mb-stack-lg">
                <h2 className="font-headline-lg text-headline-lg text-on-surface mb-unit">Set a new password</h2>
                <p className="font-body-sm text-body-sm text-on-surface-variant">
                  Choose a strong password with at least 8 characters.
                </p>
              </header>

              {error && (
                <div className="mb-stack-md rounded-lg bg-red-500/10 border border-red-500/20 p-3 text-xs text-red-400 text-center">
                  {error}
                </div>
              )}

              <form className="space-y-stack-md" onSubmit={handleSubmit}>
                <div className="space-y-unit">
                  <label className="font-code-label text-code-label text-on-surface-variant ml-1" htmlFor="password">
                    NEW PASSWORD
                  </label>
                  <input
                    className="w-full h-12 bg-surface-container-low border border-outline-variant/30 rounded-lg px-4 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary transition-all"
                    id="password"
                    type="password"
                    required
                    minLength={8}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                  />
                </div>

                <div className="space-y-unit">
                  <label className="font-code-label text-code-label text-on-surface-variant ml-1" htmlFor="confirm">
                    CONFIRM PASSWORD
                  </label>
                  <input
                    className="w-full h-12 bg-surface-container-low border border-outline-variant/30 rounded-lg px-4 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary transition-all"
                    id="confirm"
                    type="password"
                    required
                    minLength={8}
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                  />
                </div>

                <button
                  className="w-full h-12 bg-primary-container text-on-primary-container font-bold rounded-lg hover:bg-primary transition-all disabled:opacity-80"
                  type="submit"
                  disabled={loading}
                >
                  {loading ? "Updating…" : "Update password"}
                </button>
              </form>
            </>
          )}
        </section>
      </main>
    </div>
  )
}

export default function ResetPasswordPage() {
  return (
    <Suspense fallback={null}>
      <ResetPasswordInner />
    </Suspense>
  )
}
