"use client"

import React, { useState, useEffect, useRef } from "react"
import { useRouter } from "next/navigation"
import Link from "next/link"
import { ArrowLeft, ArrowRight, LoaderCircle, LockKeyhole, Mail } from "lucide-react"
import { authService } from "@/domains/identity/api/auth-service"
import { useAuthStore } from "@/shared/session/use-auth-store"
import { apiClient } from "@/shared/api/api-client"
import { BrandLogo } from "@/shared/ui/brand-logo"
import { BetaBanner } from "@/shared/layout/beta-banner"
import { AuroraBackdrop } from "@/shared/layout/site-chrome"
import { useGlassSpotlight } from "@/shared/motion/use-glass-spotlight"
import { CheckInbox } from "@/domains/identity/components/check-inbox"

export default function LoginPage() {
  const router = useRouter()
  const setAuth = useAuthStore((state) => state.setAuth)
  const setSessionId = useAuthStore((state) => state.setSessionId)
  const token = useAuthStore((state) => state.token)
  const role = useAuthStore((state) => state.user?.role)

  const [email, setEmail] = useState("")
  const [password, setPassword] = useState("")
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  // 9.2: password right, email not confirmed yet → offer the inbox screen with resend.
  const [unverified, setUnverified] = useState(false)

  // Already logged in ON ARRIVAL? Skip the form and go into the app. Only for a
  // PRE-EXISTING session — captured once at mount — so a fresh login via the form
  // (which sets the token and does its own onboarding/dashboard routing) is NOT
  // hijacked by this redirect. (mounted-gated to avoid a hydration mismatch.)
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

  // Cursor-tracked spotlight on the card. This replaces a hand-rolled effect that
  // also wrote `background`, `borderColor` and `transform` inline — including a slate
  // `rgba(15, 23, 42, 0.4)` that made this card a different colour family than every
  // other glass surface in the product. Those three now live in `.glass-card` /
  // `.glass-card:focus-within` in globals.css, where the focus state also works for
  // keyboard users and honours reduced motion.
  useGlassSpotlight()

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    setError(null)
    
    try {
      const data = await authService.login({ email, password })
      // Fetch user profile info
      const userProfile = await axiosProfileFetch(data.access_token)
      setAuth(data.access_token, data.refresh_token, userProfile)
      setSessionId(data.session_id || null)
      // Admins → admin dashboard (NOT /admin, which is the Content Library).
      // New learners who haven't onboarded → onboarding wizard.
      if (userProfile?.role === "admin") {
        router.push("/admin/dashboard")
      } else if (!userProfile?.onboarding_completed) {
        router.push("/onboarding")
      } else {
        router.push("/dashboard")
      }
    } catch (err: any) {
      if (err.response?.status === 401 && err.response?.data?.error?.code === "EMAIL_UNVERIFIED") {
        setUnverified(true)
        return
      }
      let errorMsg = "Invalid login credentials."
      if (err.response?.data?.error?.message) {
        errorMsg = err.response.data.error.message
      } else if (err.response?.data?.detail) {
        const detail = err.response.data.detail
        if (Array.isArray(detail)) {
          errorMsg = detail.map((d: any) => d.msg || JSON.stringify(d)).join(", ")
        } else if (typeof detail === "string") {
          errorMsg = detail
        } else {
          errorMsg = JSON.stringify(detail)
        }
      }
      setError(errorMsg)
    } finally {
      setLoading(false)
    }
  }

  const axiosProfileFetch = async (token: string) => {
    try {
      const res = await apiClient.get("/users/me", {
        headers: { Authorization: `Bearer ${token}` }
      })
      return res.data
    } catch (e) {}
    return null
  }

  // Redirecting an already-authenticated (pre-existing) session — render nothing.
  if (mounted && wasLoggedInOnMount.current && token) return null

  return (
    <div className="bg-surface text-on-surface min-h-screen flex flex-col relative overflow-hidden">
      <BetaBanner />
      {/* Shared ambient backdrop — the same component the landing page and every
          other public surface use. It replaces two hand-placed static blobs, which
          were the reason this page felt inert next to the drifting aurora on `/`
          (and which register.tsx had implemented differently again, with a
          `animate-pulse` glow). */}
      <AuroraBackdrop variant="page" particles={12} />

      {/* Back to home — in normal document flow, so it can never overlap the
          logo/card below it even when the page is taller than the viewport. */}
      <header className="relative z-20 w-full h-16 flex items-center px-gutter shrink-0">
        <Link
          href="/"
          className="flex items-center gap-1.5 text-sm text-on-surface-variant hover:text-primary transition-colors"
        >
          <ArrowLeft className="w-4 h-4" /> Back to home
        </Link>
      </header>

      {/* Main Content Canvas */}
      <main className="relative z-10 w-full max-w-container-max px-gutter flex-grow flex flex-col items-center justify-center py-stack-lg mx-auto">
        {/* Logo / Branding Anchor */}
        <div className="mb-stack-lg animate-fade-in">
          <BrandLogo />
        </div>

        {/* Glassmorphism Login Card */}
        <section className="glass-card w-full max-w-md p-stack-lg rounded-xl shadow-2xl ai-accent-gradient transition-all duration-500 hover:border-outline/30">
          <header className="mb-stack-lg">
            <h2 className="font-headline-lg text-headline-lg text-on-surface mb-unit">Welcome Back</h2>
            <p className="font-body-sm text-body-sm text-on-surface-variant">Continue your journey to mastering technical practice sessions.</p>
          </header>

          {error && (
            <div className="mb-stack-md rounded-lg bg-red-500/10 border border-red-500/20 p-3 text-xs text-red-400 text-center">
              {error}
            </div>
          )}

          {unverified ? (
            <CheckInbox email={email} onBack={() => setUnverified(false)} backLabel="Back to sign in" showSignInLink={false} />
          ) : (
          <form className="space-y-stack-md" onSubmit={handleSubmit}>
            {/* Email Field */}
            <div className="space-y-unit">
              <label className="font-code-label text-code-label text-on-surface-variant ml-1" htmlFor="email">WORK EMAIL</label>
              <div className="relative group">
                <Mail aria-hidden="true" className="absolute left-4 top-1/2 h-5 w-5 -translate-y-1/2 text-outline transition-colors group-focus-within:text-primary" />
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

            {/* Password Field */}
            <div className="space-y-unit">
              <div className="flex items-center justify-between ml-1 mr-1">
                <label className="font-code-label text-code-label text-on-surface-variant" htmlFor="password">PASSWORD</label>
                <Link className="font-body-sm text-body-sm text-primary hover:underline" href="/forgot-password">
                  Forgot password?
                </Link>
              </div>
              <div className="relative group">
                <LockKeyhole aria-hidden="true" className="absolute left-4 top-1/2 h-5 w-5 -translate-y-1/2 text-outline transition-colors group-focus-within:text-primary" />
                <input 
                  className="w-full h-12 bg-surface-container-low border border-outline-variant/30 rounded-lg pl-12 pr-4 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary transition-all font-body-base text-body-base" 
                  id="password" 
                  name="password" 
                  placeholder="••••••••" 
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                />
              </div>
            </div>

            {/* Login Action */}
            <div className="pt-stack-sm">
              <button 
                className="w-full h-12 bg-primary-container text-on-primary-container font-bold rounded-lg hover:bg-primary transition-all active:scale-[0.98] flex items-center justify-center gap-stack-sm shadow-lg shadow-primary/20 disabled:opacity-80" 
                type="submit"
                disabled={loading}
              >
                {loading ? (
                  <>
                    <LoaderCircle aria-hidden="true" className="h-5 w-5 animate-spin" />
                    <span>Signing In...</span>
                  </>
                ) : (
                  <>
                    <span>Sign In</span>
                    <ArrowRight aria-hidden="true" className="h-5 w-5" />
                  </>
                )}
              </button>
            </div>
          </form>
          )}

          <footer className="mt-stack-lg text-center">
            <p className="font-body-sm text-body-sm text-on-surface-variant">
              Don&apos;t have an account? 
              <Link className="text-primary font-bold hover:underline ml-1" href="/register">Create Account</Link>
            </p>
          </footer>
        </section>
      </main>
    </div>
  )
}
