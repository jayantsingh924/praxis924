/*
 * Praxis924 — admin portal layout + role guard.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
"use client"

import { useEffect, useState } from "react"
import { useRouter } from "next/navigation"
import Link from "next/link"
import { ShieldCheck, Layers, Users, BarChart3, LogOut, ArrowLeft, Loader2, MessageCircle, Trash2, Menu, X } from "lucide-react"
import { useAuthStore } from "../../store/use-auth-store"
import { authService } from "../../services/auth-service"

const NAV_ITEMS = [
  { href: "/admin", label: "Content Library", icon: Layers },
  { href: "/admin/users", label: "Users", icon: Users },
  { href: "/admin/analytics", label: "Analytics", icon: BarChart3 },
  { href: "/admin/discussions", label: "Discussions", icon: MessageCircle },
  { href: "/admin/trash", label: "Trash", icon: Trash2 },
]

export default function AdminLayout({ children }: { children: React.ReactNode }) {
  const router = useRouter()
  const { token, user, refreshToken, setAuth, clearAuth } = useAuthStore()
  const [status, setStatus] = useState<"checking" | "ok" | "denied">("checking")
  const [mobileNavOpen, setMobileNavOpen] = useState(false)

  useEffect(() => {
    let active = true
    const verify = async () => {
      if (!token) {
        router.replace("/login")
        return
      }
      let role = user?.role
      if (!role) {
        try {
          const profile = await authService.getProfile()
          if (active && profile) {
            setAuth(token, refreshToken || "", profile)
            role = profile.role
          }
        } catch {
          /* fall through to denial */
        }
      }
      if (!active) return
      if (role === "admin") setStatus("ok")
      else setStatus("denied")
    }
    verify()
    return () => {
      active = false
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const handleLogout = () => {
    clearAuth()
    router.replace("/login")
  }

  if (status === "checking") {
    return (
      <div className="min-h-screen bg-[#0f1714] text-[#eaf2ed] flex items-center justify-center">
        <Loader2 className="w-8 h-8 text-primary animate-spin" />
      </div>
    )
  }

  if (status === "denied") {
    return (
      <div className="min-h-screen bg-[#0f1714] text-[#eaf2ed] flex flex-col items-center justify-center gap-4 px-6 text-center">
        <ShieldCheck className="w-12 h-12 text-red-400" />
        <h1 className="text-2xl font-bold">Admin access required</h1>
        <p className="text-on-surface-variant max-w-md">
          Your account does not have administrator privileges. Contact the platform owner if you
          believe this is a mistake.
        </p>
        <Link
          href="/dashboard"
          className="mt-2 inline-flex items-center gap-2 px-5 py-2.5 rounded-lg bg-primary-container text-on-primary-container font-bold hover:bg-primary transition-all"
        >
          <ArrowLeft className="w-4 h-4" /> Back to dashboard
        </Link>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-[#0f1714] text-[#eaf2ed] font-body-base">
      <aside className="hidden md:flex h-screen w-64 fixed left-0 top-0 bg-[#18221d] border-r border-[#3a4a40]/10 flex-col py-6 z-50">
        <div className="px-6 mb-8 flex items-center gap-3">
          <ShieldCheck className="text-primary w-7 h-7" />
          <div>
            <h1 className="font-display-lg text-title-md font-bold text-primary leading-tight">Praxis924</h1>
            <p className="text-[10px] uppercase tracking-widest text-on-surface-variant">Admin Console</p>
          </div>
        </div>
        <nav className="flex flex-col gap-1 px-2 flex-1">
          {NAV_ITEMS.map(({ href, label, icon: Icon }) => (
            <Link
              key={href}
              href={href}
              className="flex items-center gap-3 rounded-lg px-4 py-3 text-on-surface-variant hover:text-on-surface hover:bg-[#233029] transition-colors"
            >
              <Icon className="w-5 h-5" /> {label}
            </Link>
          ))}
        </nav>
        <div className="px-2 mt-auto space-y-1">
          <Link
            href="/dashboard"
            className="flex items-center gap-3 rounded-lg px-4 py-2.5 text-on-surface-variant hover:text-on-surface hover:bg-[#233029] transition-colors text-sm"
          >
            <ArrowLeft className="w-4 h-4" /> Learner view
          </Link>
          <button
            onClick={handleLogout}
            className="w-full flex items-center gap-3 rounded-lg px-4 py-2.5 text-on-surface-variant hover:text-red-300 hover:bg-red-500/10 transition-colors text-sm"
          >
            <LogOut className="w-4 h-4" /> Sign out
          </button>
        </div>
      </aside>

      {/* Nav drawer (mobile) */}
      {mobileNavOpen && (
        <div className="md:hidden fixed inset-0 z-50 flex">
          <div className="absolute inset-0 bg-black/60 backdrop-blur-sm" onClick={() => setMobileNavOpen(false)} />
          <div className="relative w-72 max-w-[80vw] h-full bg-[#18221d] border-r border-[#3a4a40]/20 p-4 flex flex-col overflow-y-auto animate-slide-in-left">
            <div className="flex items-center justify-between mb-6 px-2">
              <div className="flex items-center gap-3">
                <ShieldCheck className="text-primary w-6 h-6" />
                <div>
                  <h1 className="font-display-lg text-title-md font-bold text-primary leading-tight">Praxis924</h1>
                  <p className="text-[10px] uppercase tracking-widest text-on-surface-variant">Admin Console</p>
                </div>
              </div>
              <button
                onClick={() => setMobileNavOpen(false)}
                aria-label="Close menu"
                className="inline-flex items-center justify-center w-8 h-8 rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-[#233029] transition-colors"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <nav className="flex flex-col gap-1 px-2 flex-1">
              {NAV_ITEMS.map(({ href, label, icon: Icon }) => (
                <Link
                  key={href}
                  href={href}
                  onClick={() => setMobileNavOpen(false)}
                  className="flex items-center gap-3 rounded-lg px-4 py-3 text-on-surface-variant hover:text-on-surface hover:bg-[#233029] transition-colors"
                >
                  <Icon className="w-5 h-5" /> {label}
                </Link>
              ))}
            </nav>
            <div className="px-2 mt-auto space-y-1">
              <Link
                href="/dashboard"
                onClick={() => setMobileNavOpen(false)}
                className="flex items-center gap-3 rounded-lg px-4 py-2.5 text-on-surface-variant hover:text-on-surface hover:bg-[#233029] transition-colors text-sm"
              >
                <ArrowLeft className="w-4 h-4" /> Learner view
              </Link>
              <button
                onClick={handleLogout}
                className="w-full flex items-center gap-3 rounded-lg px-4 py-2.5 text-on-surface-variant hover:text-red-300 hover:bg-red-500/10 transition-colors text-sm"
              >
                <LogOut className="w-4 h-4" /> Sign out
              </button>
            </div>
          </div>
        </div>
      )}

      <div className="md:ml-64 min-h-screen flex flex-col">
        <header className="sticky top-0 bg-[#0f1714]/70 backdrop-blur-xl border-b border-[#3a4a40]/10 flex items-center justify-between px-5 h-14 z-40">
          <div className="flex items-center gap-3 md:hidden">
            <button
              onClick={() => setMobileNavOpen(true)}
              aria-label="Open menu"
              className="inline-flex items-center justify-center w-8 h-8 rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-[#233029] transition-colors -ml-1.5"
            >
              <Menu className="w-5 h-5" />
            </button>
            <ShieldCheck className="text-primary w-5 h-5" />
            <span className="font-bold text-primary">Praxis924 Admin</span>
          </div>
          <div className="hidden md:block text-sm text-on-surface-variant">Content Management</div>
          <div className="text-xs text-on-surface-variant truncate max-w-[200px]">{user?.email}</div>
        </header>
        <main className="flex-grow p-4 md:p-8 max-w-6xl w-full mx-auto">{children}</main>
      </div>
    </div>
  )
}
