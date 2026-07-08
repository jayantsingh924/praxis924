"use client"

import React, { useState, useEffect } from "react"
import { useRouter } from "next/navigation"
import Link from "next/link"
import { authService } from "../../services/auth-service"
import { useAuthStore } from "../../store/use-auth-store"
import { apiClient } from "../../services/api-client"

export default function LoginPage() {
  const router = useRouter()
  const setAuth = useAuthStore((state) => state.setAuth)
  const setSessionId = useAuthStore((state) => state.setSessionId)
  
  const [email, setEmail] = useState("")
  const [password, setPassword] = useState("")
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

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

  return (
    <div className="bg-surface text-on-surface min-h-screen flex flex-col items-center justify-center relative overflow-hidden">
      {/* Atmospheric Background Elements */}
      <div className="absolute top-[-10%] right-[-5%] w-[400px] h-[400px] bg-primary/10 rounded-full blur-[120px] pointer-events-none"></div>
      <div className="absolute bottom-[-10%] left-[-5%] w-[400px] h-[400px] bg-secondary-container/20 rounded-full blur-[120px] pointer-events-none"></div>
      
      {/* Main Content Canvas */}
      <main className="relative z-10 w-full max-w-container-max px-gutter flex flex-col items-center justify-center">
        {/* Logo / Branding Anchor */}
        <div className="mb-stack-lg animate-fade-in">
          <Link href="/">
            <h1 className="font-display-lg text-display-lg font-bold text-primary tracking-tight hover:brightness-110 transition-all cursor-pointer">Praxis924</h1>
          </Link>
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
              <div className="flex justify-between items-center">
                <label className="font-code-label text-code-label text-on-surface-variant ml-1" htmlFor="password">PASSWORD</label>
                <a className="font-body-sm text-body-sm text-primary hover:text-primary-container transition-colors" href="#">Forgot?</a>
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

            {/* Divider */}
            <div className="relative py-stack-sm flex items-center">
              <div className="flex-grow border-t border-outline-variant/20"></div>
              <span className="px-3 font-code-label text-code-label text-outline">OR CONTINUE WITH</span>
              <div className="flex-grow border-t border-outline-variant/20"></div>
            </div>

            {/* Social Login */}
            <div className="grid grid-cols-2 gap-stack-md">
              <button className="flex items-center justify-center h-12 border border-outline-variant/30 rounded-lg hover:bg-surface-container-highest/30 transition-all active:scale-[0.98] font-body-base text-body-base" type="button">
                <svg className="w-5 h-5 mr-2" viewBox="0 0 24 24">
                  <path d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" fill="currentColor"></path>
                  <path d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" fill="currentColor"></path>
                  <path d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z" fill="currentColor"></path>
                  <path d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z" fill="currentColor"></path>
                </svg>
                Google
              </button>
              <button className="flex items-center justify-center h-12 border border-outline-variant/30 rounded-lg hover:bg-surface-container-highest/30 transition-all active:scale-[0.98] font-body-base text-body-base" type="button">
                <svg className="w-5 h-5 mr-2" viewBox="0 0 24 24">
                  <path d="M12 .297c-6.63 0-12 5.373-12 12 0 5.303 3.438 9.8 8.205 11.385.6.113.82-.258.82-.577 0-.285-.01-1.04-.015-2.04-3.338.724-4.042-1.61-4.042-1.61C4.422 18.07 3.633 17.7 3.633 17.7c-1.087-.744.084-.729.084-.729 1.205.084 1.838 1.236 1.838 1.236 1.07 1.835 2.809 1.305 3.495.998.108-.776.417-1.305.76-1.605-2.665-.3-5.466-1.332-5.466-5.93 0-1.31.465-2.38 1.235-3.22-.135-.303-.54-1.523.105-3.176 0 0 1.005-.322 3.3 1.23.96-.267 1.98-.399 3-.405 1.02.006 2.04.138 3 .405 2.28-1.552 3.285-1.23 3.285-1.23.645 1.653.24 2.873.12 3.176.765.84 1.23 1.91 1.23 3.22 0 4.61-2.805 5.625-5.475 5.92.42.36.81 1.096.81 2.22 0 1.606-.015 2.896-.015 3.286 0 .315.21.69.825.57C20.565 22.092 24 17.592 24 12.297c0-6.627-5.373-12-12-12" fill="currentColor"></path>
                </svg>
                GitHub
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

        {/* Dynamic Security Note */}
        <div className="mt-stack-lg flex items-center gap-unit opacity-60">
          <span className="material-symbols-outlined text-[16px] text-primary">security</span>
          <p className="font-code-label text-code-label uppercase tracking-widest text-outline">AES-256 Bit Encrypted Connection</p>
        </div>
      </main>

      {/* Bottom Decorative AI Metrics */}
      <div className="fixed bottom-gutter left-gutter hidden md:flex flex-col gap-unit opacity-30 pointer-events-none">
        <div className="flex items-center gap-stack-sm">
          <div className="w-1 h-1 rounded-full bg-primary animate-pulse"></div>
          <span className="font-code-label text-[10px] text-primary tracking-widest">SYSTEM_READY</span>
        </div>
        <div className="flex items-center gap-stack-sm">
          <div className="w-1 h-1 rounded-full bg-outline"></div>
          <span className="font-code-label text-[10px] text-outline tracking-widest">ML_ENGINE_IDLE</span>
        </div>
      </div>
    </div>
  )
}
