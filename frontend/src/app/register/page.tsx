"use client"

import React, { useEffect, useRef, useState } from "react"
import { useRouter } from "next/navigation"
import Link from "next/link"
import { ArrowLeft, ArrowRight, LoaderCircle, LockKeyhole, Sparkles } from "lucide-react"
import { authService } from "@/domains/identity/api/auth-service"
import { useAuthStore } from "@/shared/session/use-auth-store"
import { BrandLogo } from "@/shared/ui/brand-logo"
import { BetaBanner } from "@/shared/layout/beta-banner"
import { AuroraBackdrop } from "@/shared/layout/site-chrome"
import { useGlassSpotlight } from "@/shared/motion/use-glass-spotlight"
import { CheckInbox } from "@/domains/identity/components/check-inbox"

export default function RegisterPage() {
  const router = useRouter()
  const setAuth = useAuthStore((s) => s.setAuth)
  const setSessionId = useAuthStore((s) => s.setSessionId)
  const token = useAuthStore((s) => s.token)
  const role = useAuthStore((s) => s.user?.role)

  // Only redirect a PRE-EXISTING session (captured at mount) — a fresh registration
  // via the form does its own onboarding routing and must not be hijacked here.
  const [mounted, setMounted] = useState(false)
  const wasLoggedInOnMount = useRef(false)
  useEffect(() => {
    wasLoggedInOnMount.current = !!useAuthStore.getState().token
    setMounted(true)
  }, [])
  useEffect(() => {
    if (mounted && wasLoggedInOnMount.current && token) {
      router.replace(role === "admin" ? "/admin/dashboard" : "/dashboard")
    }
  }, [mounted, token, role, router])

  // Cursor-tracked spotlight, shared with /login and the landing page's cards.
  useGlassSpotlight()

  const [email, setEmail] = useState("")
  const [password, setPassword] = useState("")
  const [fullName, setFullName] = useState("")
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  // 9.2: the account exists and the password was right, but the email is not confirmed yet.
  const [checkInbox, setCheckInbox] = useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)

    // Friendly client-side validation before hitting the API.
    if (!fullName.trim()) return setError("Please enter your full name.")
    // Must match core/passwords.py MIN_LENGTH — a looser check here just turns a
    // helpful inline message into a server-side 422.
    if (password.length < 10) return setError("Password must be at least 10 characters.")

    setLoading(true)
    try {
      // 1) Create the account (minimal). 2) Auto-login. 3) Send to onboarding.
      await authService.register({ email, password, full_name: fullName })
      const tokens = await authService.login({ email, password })
      setAuth(tokens.access_token, tokens.refresh_token, null)
      setSessionId(tokens.session_id || null)
      const profile = await authService.getProfile()
      setAuth(tokens.access_token, tokens.refresh_token, profile)
      router.push("/onboarding")
    } catch (err: any) {
      let errorMsg = "Registration failed. Please try again."
      const detail = err.response?.data?.error?.message ?? err.response?.data?.detail
      if (Array.isArray(detail)) {
        errorMsg = detail.map((d: any) => d.msg || JSON.stringify(d)).join(", ")
      } else if (typeof detail === "string") {
        errorMsg = detail
      }
      // /register no longer reveals whether the address is already registered —
      // that response was an account-enumeration oracle. So a failure HERE is the
      // auto-login step, and the honest thing to say is the ambiguous thing: we
      // can't sign you in, and if the address is already yours, go log in. Do not
      // reintroduce an "email already taken" message on this screen; the address
      // owner is told by email instead.
      if (err?.response?.status === 401 && err.response?.data?.error?.code === "EMAIL_UNVERIFIED") {
        // The sign-in failed only because the email is unconfirmed, which after a fresh
        // registration is the expected state, not an error (audit F11).
        setCheckInbox(true)
        return
      }
      if (err?.response?.status === 401) {
        errorMsg =
          "We couldn't sign you in. If you already have an account with this email, please log in instead."
      }
      setError(errorMsg)
    } finally {
      setLoading(false)
    }
  }

  if (mounted && wasLoggedInOnMount.current && token) return null

  return (
    <div className="bg-background text-on-background min-h-screen font-body-base overflow-x-hidden selection:bg-primary/30 flex flex-col">
      {/* Shared ambient backdrop, identical to /login and every public page. It
          replaces three hand-placed blobs, one of which used Tailwind's
          `animate-pulse` — a 2s opacity throb that is both a different rhythm from
          the site's 16–22s aurora drift and not covered by the reduced-motion block
          in globals.css. */}
      <div className="fixed inset-0 z-0 overflow-hidden pointer-events-none">
        <AuroraBackdrop variant="page" particles={12} />
      </div>

      <div className="relative z-10 flex flex-col min-h-screen">
        <BetaBanner />
        <header className="w-full h-20 flex items-center justify-between px-gutter max-w-container-max mx-auto">
          <BrandLogo />
          <Link href="/" className="flex items-center gap-1.5 text-sm text-on-surface-variant hover:text-primary transition-colors">
            <ArrowLeft className="w-4 h-4" /> Back to home
          </Link>
        </header>

        <main className="flex-grow flex items-center justify-center px-margin-mobile py-stack-lg">
          <div className="w-full max-w-md">
            {/* `glass-card`, not the old `glass-effect` — that class was defined
                nowhere in the codebase, so this card silently had no backdrop blur
                and no spotlight while /login's did. */}
            <div className="glass-card rounded-xl shadow-2xl">
              <div className="p-stack-lg border-b border-outline-variant/10">
                <h1 className="font-headline-lg text-headline-lg text-on-surface mb-2">Create your account</h1>
                <p className="font-body-base text-on-surface-variant">
                  Free to start. Takes less than a minute.
                </p>
              </div>

              {checkInbox ? (
                <CheckInbox email={email} onBack={() => { setCheckInbox(false); setPassword("") }} />
              ) : (
              <form className="p-stack-lg space-y-6" onSubmit={handleSubmit}>
                {error && (
                  <div className="rounded-lg bg-red-500/10 border border-red-500/20 p-3 text-sm text-red-400 text-center">
                    {error}
                  </div>
                )}

                <div className="space-y-2">
                  <label className="font-code-label text-code-label text-on-surface-variant uppercase tracking-wider" htmlFor="full_name">Full Name</label>
                  <input
                    className="w-full bg-surface-container-highest/30 border border-outline-variant/30 rounded-lg px-4 py-3 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/50 focus:border-primary transition-all placeholder:text-outline/50"
                    id="full_name" placeholder="e.g. Jayant Singh" required type="text"
                    value={fullName} onChange={(e) => setFullName(e.target.value)}
                  />
                </div>

                <div className="space-y-2">
                  <label className="font-code-label text-code-label text-on-surface-variant uppercase tracking-wider" htmlFor="email">Email</label>
                  <input
                    className="w-full bg-surface-container-highest/30 border border-outline-variant/30 rounded-lg px-4 py-3 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/50 focus:border-primary transition-all placeholder:text-outline/50"
                    id="email" placeholder="you@example.com" required type="email"
                    value={email} onChange={(e) => setEmail(e.target.value)}
                  />
                </div>

                <div className="space-y-2">
                  <label className="font-code-label text-code-label text-on-surface-variant uppercase tracking-wider" htmlFor="password">Password</label>
                  <input
                    className="w-full bg-surface-container-highest/30 border border-outline-variant/30 rounded-lg px-4 py-3 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/50 focus:border-primary transition-all placeholder:text-outline/50"
                    id="password" placeholder="At least 10 characters" required type="password" minLength={10}
                    value={password} onChange={(e) => setPassword(e.target.value)}
                  />
                  {/* 10, matching core/passwords.py MIN_LENGTH and the submit check above —
                      this copy said 8 while validation rejected anything under 10, so a
                      9-character password satisfied everything on screen and still failed. */}
                  <p className={`text-xs ${password && password.length < 10 ? "text-amber-400" : "text-on-surface-variant"}`}>
                    Must be at least 10 characters.
                  </p>
                </div>

                <div className="p-4 rounded-lg bg-primary/5 border-l-4 border-primary/40 flex gap-3 items-start">
                  <Sparkles aria-hidden="true" className="h-5 w-5 shrink-0 text-primary" />
                  <p className="font-body-sm text-on-surface-variant">
                    <strong className="text-primary">Next:</strong> a quick onboarding will tailor your roadmap to your goal, track, and timeline.
                  </p>
                </div>

                <div className="pt-stack-md flex flex-col gap-4">
                  <button
                    className="w-full py-4 bg-primary text-on-primary font-title-md rounded-lg hover:opacity-90 hover:shadow-[0_0_25px_rgba(16,224,160,0.4)] active:scale-[0.98] transition-all flex items-center justify-center gap-2 group disabled:opacity-70"
                    type="submit" disabled={loading}
                  >
                    {loading ? (
                      <>
                        <LoaderCircle aria-hidden="true" className="h-5 w-5 animate-spin" />
                        <span>Creating account…</span>
                      </>
                    ) : (
                      <>
                        <span>Create account &amp; continue</span>
                        <ArrowRight aria-hidden="true" className="h-5 w-5 transition-transform group-hover:translate-x-1" />
                      </>
                    )}
                  </button>
                  <p className="text-center font-body-sm text-on-surface-variant">
                    Already have an account? <Link className="text-primary hover:underline decoration-primary/30 underline-offset-4" href="/login">Log in</Link>
                  </p>
                </div>
              </form>
              )}

              <div className="bg-surface-container-highest/20 px-stack-lg py-4 flex items-center justify-center">
                <div className="flex items-center gap-2 text-on-surface-variant opacity-60">
                  <LockKeyhole aria-hidden="true" className="h-4 w-4" />
                  <span className="font-code-label text-[11px] uppercase tracking-tighter">Secure &amp; encrypted</span>
                </div>
              </div>
            </div>
          </div>
        </main>
      </div>
    </div>
  )
}
