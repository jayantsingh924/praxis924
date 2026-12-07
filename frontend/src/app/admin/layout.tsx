/*
 * Praxis924 — admin portal layout + role guard.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect, useState } from "react"
import { useRouter, usePathname } from "next/navigation"
import Link from "next/link"
import {
  AlertTriangle,
  ShieldCheck, Layers, Users, BarChart3, LogOut, ArrowLeft, Loader2,
  MessageCircle, Trash2, MoreHorizontal, X, User, CreditCard, Settings,
  LayoutDashboard,
} from "lucide-react"
import { useAuthStore } from "@/shared/session/use-auth-store"
import { authService } from "@/domains/identity/api/auth-service"
import { activityService } from "@/domains/community/api/activity-service"
import { BrandLogo } from "@/shared/ui/brand-logo"
import { NotificationBell } from "@/domains/community/components/notification-bell"
import { MessagingLiveProvider } from "@/domains/community/components/messaging-live-provider"
import { MessageToaster } from "@/domains/community/components/message-toaster"
import { MessagesNavBadge } from "@/domains/community/components/messages-nav-badge"
import { ProfileSidePanel } from "@/domains/community/components/profile-side-panel"
import { ChatDock } from "@/domains/community/components/chat-dock"
import { BetaBanner } from "@/shared/layout/beta-banner"

const NAV_ITEMS = [
  { href: "/admin/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/admin", label: "Content Library", icon: Layers },
  { href: "/admin/content-gaps", label: "Content Gaps", icon: AlertTriangle },
  { href: "/admin/users", label: "Users", icon: Users },
  { href: "/admin/analytics", label: "Analytics", icon: BarChart3 },
  { href: "/admin/discussions", label: "Discussions", icon: MessageCircle },
  { href: "/admin/subscriptions", label: "Subscriptions", icon: CreditCard },
  { href: "/admin/settings", label: "Settings", icon: Settings },
  { href: "/admin/trash", label: "Trash", icon: Trash2 },
]

// Mirrors the learner dashboard's 4-slot bottom bar + "More" sheet pattern —
// the two consoles used to open completely differently on mobile (hamburger
// + full-screen drawer here vs. a bottom tab bar there).
const MOBILE_NAV_ITEMS = NAV_ITEMS.slice(0, 4)
const MOBILE_MORE_ITEMS = NAV_ITEMS.slice(4)

/** Same breadcrumb logic as the learner header, minus the redundant leading
 * "admin" segment (the sidebar/subtitle already says "Admin Console"). */
function pageTitle(pathname: string | null): string {
  const segments = (pathname || "").split("/").filter(Boolean).filter((s) => s !== "admin")
  const clean = segments.filter(
    (s) => !/^[0-9a-f]{8}-[0-9a-f]{4}-/i.test(s) && !/^\d+$/.test(s)
  )
  if (clean.length === 0) return "Content Library"
  if (clean[0] === "dashboard") return "Dashboard"
  return clean
    .map((s) => s.replace(/-/g, " ").replace(/\b\w/g, (c) => c.toUpperCase()))
    .join(" › ")
}

export default function AdminLayout({ children }: { children: React.ReactNode }) {
  const router = useRouter()
  const pathname = usePathname()
  const { token, user, sessionId, setUser, clearAuth } = useAuthStore()
  const [status, setStatus] = useState<"checking" | "ok" | "denied">("checking")
  const [moreOpen, setMoreOpen] = useState(false)

  useEffect(() => { setMoreOpen(false) }, [pathname])

  useEffect(() => {
    let active = true
    const verify = async () => {
      if (!token) {
        router.replace("/login")
        return
      }
      let role = user?.role
      if (!role) {
        const epoch = useAuthStore.getState().authEpoch
        try {
          const profile = await authService.getProfile()
          if (active && profile) {
            setUser(profile, epoch)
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
    // Same teardown order as the learner layout: token passed explicitly because
    // clearAuth() nulls it before axios's interceptor runs.
    if (sessionId) activityService.endSession(sessionId, token)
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
      {/* Sidebar for Desktop — structurally identical to the learner
          dashboard sidebar (same outer classes, same nav-item classes, same
          "switch console" link as the last nav item rather than a
          bottom-pinned box) so the two consoles don't drift apart again. */}
      <aside className="h-screen fixed left-0 top-0 bg-[#18221d] backdrop-blur-lg border-r border-[#3a4a40]/10 shadow-md flex flex-col py-stack-md z-50 hidden md:flex w-72">
        <div className="mb-stack-lg flex items-center px-6">
          <BrandLogo />
        </div>
        <p className="text-[10px] uppercase tracking-widest text-on-surface-variant -mt-4 mb-4 px-6">Admin Console</p>
        <div className="flex flex-col gap-1 flex-1">
          {NAV_ITEMS.map(({ href, label, icon: Icon }) => {
            const isActive = pathname === href
            return (
              <Link
                key={href}
                href={href}
                className={`flex items-center gap-stack-md rounded-lg py-3 mx-2 px-4 active:translate-x-0.5 transition-transform cursor-pointer ${
                  isActive
                    ? "bg-[#115e4a] text-[#5eead4] font-bold"
                    : "text-on-surface-variant hover:text-on-surface hover:bg-[#233029]"
                }`}
              >
                <Icon className="w-5 h-5 shrink-0" />
                <span className="font-body-base whitespace-nowrap">{label}</span>
              </Link>
            )
          })}
          <Link
            href="/dashboard"
            className="flex items-center gap-stack-md rounded-lg py-3 mx-2 mt-2 px-4 border border-primary/20 text-[#5eead4] hover:bg-[#233029] active:translate-x-0.5 transition-transform cursor-pointer"
          >
            <ArrowLeft className="w-5 h-5 shrink-0" />
            <span className="font-body-base whitespace-nowrap">Learner view</span>
          </Link>
        </div>
      </aside>

      {/* Bottom Navigation for Mobile — identical pattern to the learner shell */}
      <nav className="md:hidden fixed bottom-0 left-0 right-0 h-16 bg-[#18221d]/80 backdrop-blur-xl border-t border-[#3a4a40]/10 flex items-center justify-around px-4 z-50">
        {MOBILE_NAV_ITEMS.map(({ href, label, icon: Icon }) => {
          const isActive = pathname === href
          return (
            <Link
              key={href}
              href={href}
              className={`flex flex-col items-center gap-0.5 ${isActive ? "text-[#10e0a0]" : "text-on-surface-variant"}`}
            >
              <Icon className="w-5 h-5" />
              <span className={`text-[10px] ${isActive ? "font-bold" : ""}`}>{label}</span>
            </Link>
          )
        })}
        <button
          onClick={() => setMoreOpen(true)}
          className={`flex flex-col items-center gap-0.5 ${
            moreOpen || MOBILE_MORE_ITEMS.some((i) => i.href === pathname) ? "text-[#10e0a0]" : "text-on-surface-variant"
          }`}
        >
          <MoreHorizontal className="w-5 h-5" />
          <span className="text-[10px]">More</span>
        </button>
      </nav>

      {/* "More" bottom sheet (mobile only) */}
      {moreOpen && (
        <div className="md:hidden fixed inset-0 z-[60] flex items-end">
          <div className="absolute inset-0 bg-black/60 backdrop-blur-sm" onClick={() => setMoreOpen(false)} />
          <div className="relative w-full bg-[#18221d] border-t border-[#3a4a40]/20 rounded-t-2xl pb-[calc(1rem+env(safe-area-inset-bottom))] pt-2 animate-slide-in-up">
            <div className="w-10 h-1 rounded-full bg-[#3a4a40]/50 mx-auto mb-2" />
            <div className="flex items-center justify-between px-5 pb-2">
              <span className="text-sm font-bold text-on-surface">More</span>
              <button onClick={() => setMoreOpen(false)} aria-label="Close" className="p-1.5 rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-[#233029]">
                <X className="w-4 h-4" />
              </button>
            </div>
            <div className="px-2 pb-2">
              {MOBILE_MORE_ITEMS.map(({ href, label, icon: Icon }) => {
                const isActive = pathname === href
                return (
                  <Link
                    key={href}
                    href={href}
                    className={`flex items-center gap-3 rounded-lg px-4 py-3 ${
                      isActive ? "bg-[#115e4a] text-[#5eead4] font-bold" : "text-on-surface-variant hover:bg-[#233029]"
                    }`}
                  >
                    <Icon className="w-5 h-5" /> {label}
                  </Link>
                )
              })}
              {/* Sign out lives only in the header — same as desktop */}
              <Link
                href="/dashboard"
                className="flex items-center gap-3 rounded-lg py-3 px-4 border border-primary/20 text-[#5eead4] hover:bg-[#233029] mt-1"
              >
                <ArrowLeft className="w-5 h-5" /> Learner view
              </Link>
            </div>
          </div>
        </div>
      )}

      <div className="md:ml-72 min-h-screen flex flex-col pb-20 md:pb-0">
        <BetaBanner />
        <header className="w-full sticky top-0 bg-[#0f1714]/60 backdrop-blur-xl border-b border-[#3a4a40]/10 flex items-center justify-between px-gutter h-14 z-40">
          <div className="flex items-center gap-3 min-w-0 flex-1">
            <div className="md:hidden shrink-0">
              <BrandLogo size="sm" hideText />
            </div>
            {/* min-w-0 lets this actually shrink inside the flex row instead of
                holding its max-w cap even when the right-side icon cluster needs
                the room — matches the same fix in the learner (dashboard) layout. */}
            <h2 className="font-headline-lg text-title-md text-on-surface truncate min-w-0 max-w-[45vw] sm:max-w-[60vw]">
              {pageTitle(pathname)}
            </h2>
          </div>
          <div className="flex items-center gap-3 shrink-0">
            <MessagesNavBadge />
            <NotificationBell />
            <Link
              href="/profile"
              title="Profile"
              className="w-8 h-8 rounded-full border border-primary/20 p-0.5 flex items-center justify-center bg-surface-container-high overflow-hidden hover:border-primary/50 transition-colors"
            >
              {user?.avatar_url ? (
                // eslint-disable-next-line @next/next/no-img-element
                <img src={user.avatar_url} alt="" className="w-full h-full object-cover rounded-full" />
              ) : (
                <User className="w-3.5 h-3.5 text-primary" />
              )}
            </Link>
            <button
              onClick={handleLogout}
              title="Sign out"
              className="flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs text-on-surface-variant hover:text-red-300 hover:bg-red-500/10 transition-colors"
            >
              <LogOut className="w-4 h-4" />
              <span className="hidden sm:inline">Sign out</span>
            </button>
          </div>
        </header>
        <main className="flex-grow p-4 md:p-8 max-w-6xl w-full mx-auto">{children}</main>
      </div>
      <MessagingLiveProvider />
      <MessageToaster />
      <ProfileSidePanel />
      <ChatDock />
    </div>
  )
}
