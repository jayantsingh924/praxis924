"use client"

import React, { useState, useEffect, useRef } from "react"
import { useRouter } from "next/navigation"
import Link from "next/link"
import { ArrowLeft } from "lucide-react"
import { authService } from "../../services/auth-service"
import { useAuthStore } from "../../store/use-auth-store"
import { apiClient } from "../../services/api-client"
import { BrandLogo } from "../../components/brand-logo"
import { BetaBanner } from "../../components/beta-banner"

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
      router.replace(role === "admin" ? "/admin" : "/dashboard")
    }
  }, [mounted, token, role, router])

  useEffect(() => {
    // Spotlight and focus scaling logic
    const card = document.querySelector(".glass-card") as HTMLElement;
    const inputs = document.querySelectorAll("input");

    const onFocus = () => {
      if (card) {
        card.style.borderColor = "rgba(16, 224, 160, 0.4)";
        card.style.transform = "translateY(-2px)";
      }
    };

    const onBlur = () => {
      if (card) {
        card.style.borderColor = "rgba(70, 69, 84, 0.2)";
        card.style.transform = "translateY(0)";
      }
    };

    inputs.forEach(input => {
      input.addEventListener("focus", onFocus);
      input.addEventListener("blur", onBlur);
    });

    const onMouseMove = (e: MouseEvent) => {
      if (!card) return;
      const rect = card.getBoundingClientRect();
      const x = e.clientX - rect.left;
      const y = e.clientY - rect.top;
      
      if (x > 0 && x < rect.width && y > 0 && y < rect.height) {
        card.style.background = `radial-gradient(circle at ${x}px ${y}px, rgba(16, 224, 160, 0.08) 0%, rgba(15, 23, 42, 0.4) 70%)`;
      } else {
        card.style.background = `rgba(15, 23, 42, 0.4)`;
      }
    };

    document.addEventListener("mousemove", onMouseMove);

    return () => {
      inputs.forEach(input => {
        input.removeEventListener("focus", onFocus);
        input.removeEventListener("blur", onBlur);
      });
      document.removeEventListener("mousemove", onMouseMove);
    };
  }, []);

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
      // Admins → content console. New learners who haven't onboarded → onboarding wizard.
      if (userProfile?.role === "admin") {
        router.push("/admin")
      } else if (!userProfile?.onboarding_completed) {
        router.push("/onboarding")
      } else {
        router.push("/dashboard")
      }
    } catch (err: any) {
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
      {/* Atmospheric Background Elements */}
      <div className="absolute top-[-10%] right-[-5%] w-[400px] h-[400px] bg-primary/10 rounded-full blur-[120px] pointer-events-none"></div>
      <div className="absolute bottom-[-10%] left-[-5%] w-[400px] h-[400px] bg-secondary-container/20 rounded-full blur-[120px] pointer-events-none"></div>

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

          <form className="space-y-stack-md" onSubmit={handleSubmit}>
            {/* Email Field */}
            <div className="space-y-unit">
              <label className="font-code-label text-code-label text-on-surface-variant ml-1" htmlFor="email">WORK EMAIL</label>
              <div className="relative group">
                <span className="material-symbols-outlined absolute left-4 top-1/2 -translate-y-1/2 text-outline group-focus-within:text-primary transition-colors">mail</span>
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
                <span className="material-symbols-outlined absolute left-4 top-1/2 -translate-y-1/2 text-outline group-focus-within:text-primary transition-colors">lock</span>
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
                    <span className="material-symbols-outlined animate-spin">settings</span>
                    <span>Signing In...</span>
                  </>
                ) : (
                  <>
                    <span>Sign In</span>
                    <span className="material-symbols-outlined text-[20px]">arrow_forward</span>
                  </>
                )}
              </button>
            </div>
          </form>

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
