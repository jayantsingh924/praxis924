"use client"

import React, { useState } from "react"
import Link from "next/link"
import { ArrowLeft } from "lucide-react"
import { authService } from "../../services/auth-service"
import { BrandLogo } from "../../components/brand-logo"
import { AuroraBackdrop } from "../../components/site-chrome"
import { useGlassSpotlight } from "../../components/motion/use-glass-spotlight"

export default function ForgotPasswordPage() {
  useGlassSpotlight()
  const [email, setEmail] = useState("")
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [sent, setSent] = useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    setError(null)
    try {
      await authService.forgotPassword(email)
      setSent(true)
    } catch (err: any) {
      const detail = err.response?.data?.error?.message ?? err.response?.data?.detail
      setError(typeof detail === "string" ? detail : "Something went wrong. Please try again.")
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="bg-surface text-on-surface min-h-screen flex flex-col items-center justify-center relative overflow-hidden">
      {/* Shared ambient backdrop — same component as /login, /register and the
          public pages, replacing two hand-placed static blobs. */}
      <AuroraBackdrop variant="page" particles={10} />

      <Link
        href="/login"
        className="absolute top-6 left-6 z-20 flex items-center gap-1.5 text-sm text-on-surface-variant hover:text-primary transition-colors"
      >
        <ArrowLeft className="w-4 h-4" /> Back to login
      </Link>

      <main className="relative z-10 w-full max-w-container-max px-gutter flex flex-col items-center justify-center">
        <div className="mb-stack-lg animate-fade-in">
          <BrandLogo />
        </div>

        <section className="glass-card w-full max-w-md p-stack-lg rounded-xl shadow-2xl ai-accent-gradient">
          <header className="mb-stack-lg">
            <h2 className="font-headline-lg text-headline-lg text-on-surface mb-unit">Forgot password?</h2>
            <p className="font-body-sm text-body-sm text-on-surface-variant">
              Enter your email and we&apos;ll send you a link to reset your password.
            </p>
          </header>

          {sent ? (
            <div className="rounded-lg bg-primary/10 border border-primary/20 p-4 text-sm text-on-surface text-center">
              If an account exists for that email, a reset link has been sent. Check your inbox (and spam folder).
            </div>
          ) : (
            <>
              {error && (
                <div className="mb-stack-md rounded-lg bg-red-500/10 border border-red-500/20 p-3 text-xs text-red-400 text-center">
                  {error}
                </div>
              )}

              <form className="space-y-stack-md" onSubmit={handleSubmit}>
                <div className="space-y-unit">
                  <label className="font-code-label text-code-label text-on-surface-variant ml-1" htmlFor="email">
                    WORK EMAIL
                  </label>
                  <div className="relative group">
                    <span className="material-symbols-outlined absolute left-4 top-1/2 -translate-y-1/2 text-outline group-focus-within:text-primary transition-colors">
                      mail
                    </span>
                    <input
                      className="w-full h-12 bg-surface-container-low border border-outline-variant/30 rounded-lg pl-12 pr-4 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary transition-all font-body-base text-body-base"
                      id="email"
                      name="email"
                      placeholder="name@company.com"
                      type="email"
                      required
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                    />
                  </div>
                </div>

                <button
                  className="w-full h-12 bg-primary-container text-on-primary-container font-bold rounded-lg hover:bg-primary transition-all active:scale-[0.98] flex items-center justify-center gap-stack-sm shadow-lg shadow-primary/20 disabled:opacity-80"
                  type="submit"
                  disabled={loading}
                >
                  {loading ? "Sending…" : "Send reset link"}
                </button>
              </form>
            </>
          )}

          <footer className="mt-stack-lg text-center">
            <p className="font-body-sm text-body-sm text-on-surface-variant">
              Remember your password?{" "}
              <Link className="text-primary font-bold hover:underline" href="/login">
                Sign in
              </Link>
            </p>
          </footer>
        </section>
      </main>
    </div>
  )
}
