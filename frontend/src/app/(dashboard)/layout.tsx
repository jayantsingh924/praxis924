"use client"

import Link from "next/link"
import { useEffect, useState } from "react"
import { usePathname, useRouter } from "next/navigation"
import {
  LayoutDashboard,
  Map,
  BarChart3,
  User,
  ShieldCheck,
  LogOut,
  PanelLeftClose,
  PanelLeftOpen,
  Search,
  CalendarClock,
  Users2,
  Sparkles,
  MoreHorizontal,
  X,
} from "lucide-react"
import { useAuthStore } from "../../store/use-auth-store"
import { useUIStore } from "../../store/use-ui-store"
import { activityService } from "../../services/activity-service"
import { authService } from "../../services/auth-service"
import { NotificationBell } from "../../components/notification-bell"
import { BrandLogo } from "../../components/brand-logo"
import { TrackReselectModal } from "../../components/track-reselect-modal"

// How often to ping the backend while a tab is visible. Kept short enough that
// "last active" / time-spent tracking stays reasonably accurate.
const HEARTBEAT_INTERVAL_MS = 30_000

// Profile isn't listed here — it's already one click away via the header
// avatar (desktop and mobile both), so a sidebar entry would just duplicate it.
const SIDEBAR_ITEMS = [
  { label: "Dashboard", href: "/dashboard", icon: LayoutDashboard },
  { label: "Search", href: "/search", icon: Search },
  { label: "Lucy AI Teacher", href: "/chat", icon: Sparkles },
  { label: "Roadmap", href: "/roadmap", icon: Map },
  { label: "Progress", href: "/progress", icon: BarChart3 },
  { label: "People", href: "/people", icon: Users2 },
]

const MOBILE_NAV_ITEMS = [
  { label: "Home", href: "/dashboard", icon: LayoutDashboard },
  { label: "Lucy", href: "/chat", icon: Sparkles },
  { label: "Search", href: "/search", icon: Search },
  { label: "Progress", href: "/progress", icon: BarChart3 }
]

// Everything else from SIDEBAR_ITEMS that doesn't fit the 4-slot bottom bar —
// surfaced through the "More" sheet instead of being unreachable on mobile.
// (Profile is reachable via the header avatar, same as desktop — not repeated here.)
const MOBILE_MORE_ITEMS = [
  { label: "Roadmap", href: "/roadmap", icon: Map },
  { label: "People", href: "/people", icon: Users2 },
]

/** Build a clean breadcrumb from the path, dropping UUID / numeric id segments. */
function pageTitle(pathname: string | null): string {
  const segments = (pathname || "").split("/").filter(Boolean)
  const clean = segments.filter(
    (s) => !/^[0-9a-f]{8}-[0-9a-f]{4}-/i.test(s) && !/^\d+$/.test(s)
  )
  if (clean.length === 0) return "Dashboard"
  return clean
    .map((s) => s.replace(/-/g, " ").replace(/\b\w/g, (c) => c.toUpperCase()))
    .join(" › ")
}

export default function DashboardLayout({
  children
}: {
  children: React.ReactNode
}) {
  const pathname = usePathname()
  const router = useRouter()
  const user = useAuthStore((state) => state.user)
  const token = useAuthStore((state) => state.token)
  const refreshTokenValue = useAuthStore((state) => state.refreshToken)
  const sessionId = useAuthStore((state) => state.sessionId)
  const clearAuth = useAuthStore((state) => state.clearAuth)
  const setAuth = useAuthStore((state) => state.setAuth)
  const role = user?.role

  const collapsed = useUIStore((state) => state.sidebarCollapsed)
  const toggleSidebar = useUIStore((state) => state.toggleSidebar)
  const focusMode = useUIStore((state) => state.focusMode)
  const [moreOpen, setMoreOpen] = useState(false)

  // Never leave the "More" sheet open across a navigation.
  useEffect(() => { setMoreOpen(false) }, [pathname])

  // useAuthStore reads localStorage synchronously at store-creation time, so
  // the server (no window/localStorage) always renders as a guest while the
  // client's very first paint already knows the real logged-in state — a
  // hydration mismatch (React #418) for any UI that branches on `user`.
  // Gating those branches behind `mounted` (false on both the server render
  // and the client's first hydration pass, flipped true only after mount)
  // keeps the first paint identical everywhere; the real auth UI appears a
  // moment later as a normal post-hydration update, not a mismatch.
  const [mounted, setMounted] = useState(false)
  useEffect(() => { setMounted(true) }, [])

  // Activity heartbeat: while logged in and the tab is visible, periodically
  // tell the backend "still here" (+ which lesson, if any) so admins can see
  // login duration and per-lesson time-spent.
  useEffect(() => {
    if (!sessionId) return
    const ping = () => {
      if (document.visibilityState !== "visible") return
      activityService.heartbeat(sessionId, useUIStore.getState().activeLessonId)
    }
    ping()
    const interval = setInterval(ping, HEARTBEAT_INTERVAL_MS)
    document.addEventListener("visibilitychange", ping)
    return () => {
      clearInterval(interval)
      document.removeEventListener("visibilitychange", ping)
    }
  }, [sessionId])

  // Refresh the profile once per session so learning_track_valid reflects any
  // admin-side deletion that happened after this login (localStorage's cached
  // copy could otherwise say "valid" forever). Skips guests and re-checks are
  // cheap — this is a single GET, not a poll.
  useEffect(() => {
    if (!token) return
    authService.getProfile().then((profile) => {
      if (profile) setAuth(token, refreshTokenValue || "", profile)
    }).catch(() => {})
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token])

  const handleLogout = () => {
    if (sessionId) activityService.endSession(sessionId)
    clearAuth()
    router.push("/login")
  }

  // Distraction-free reading: drop the entire app shell, render content full-bleed.
  // The active page (e.g. the lesson viewer) provides its own exit affordance.
  if (focusMode) {
    return (
      <div className="bg-[#0f1714] text-[#eaf2ed] font-body-base min-h-screen">
        {children}
      </div>
    )
  }

  return (
    <div className="bg-[#0f1714] text-[#eaf2ed] font-body-base min-h-screen">
      {/* Sidebar for Desktop */}
      <aside
        className={`h-screen fixed left-0 top-0 bg-[#18221d] backdrop-blur-lg border-r border-[#3a4a40]/10 shadow-md flex flex-col py-stack-md z-50 hidden md:flex transition-[width] duration-200 ${
          collapsed ? "w-20" : "w-72"
        }`}
      >
        <div className={`mb-stack-lg flex items-center ${collapsed ? "justify-center px-0" : "px-6"}`}>
          <BrandLogo hideText={collapsed} />
        </div>
        <div className="flex flex-col gap-1 flex-1">
          {SIDEBAR_ITEMS.map((item) => {
            const isActive = pathname === item.href
            const Icon = item.icon
            return (
              <Link
                key={item.href}
                href={item.href}
                title={collapsed ? item.label : undefined}
                className={`flex items-center gap-stack-md rounded-lg py-3 mx-2 active:translate-x-0.5 transition-transform cursor-pointer ${
                  collapsed ? "px-0 justify-center" : "px-4"
                } ${
                  isActive
                    ? "bg-[#115e4a] text-[#5eead4] font-bold"
                    : "text-on-surface-variant hover:text-on-surface hover:bg-[#233029]"
                }`}
              >
                <Icon className="w-5 h-5 shrink-0" />
                {!collapsed && <span className="font-body-base whitespace-nowrap">{item.label}</span>}
              </Link>
            )
          })}
          {mounted && role === "admin" && (
            <Link
              href="/admin"
              title={collapsed ? "Admin Console" : undefined}
              className={`flex items-center gap-stack-md rounded-lg py-3 mx-2 mt-2 border border-primary/20 text-[#5eead4] hover:bg-[#233029] active:translate-x-0.5 transition-transform cursor-pointer ${
                collapsed ? "px-0 justify-center" : "px-4"
              }`}
            >
              <ShieldCheck className="w-5 h-5 shrink-0" />
              {!collapsed && <span className="font-body-base whitespace-nowrap">Admin Console</span>}
            </Link>
          )}
        </div>
        {/* Profile + sign-out live only in the header now (was duplicated
            here before). Guests still get a sign-up nudge at the bottom. */}
        {mounted && !user && (
          <div className={`mt-auto py-4 mx-2 rounded-xl bg-primary/5 border border-primary/20 ${collapsed ? "px-2" : "px-4"}`}>
            {!collapsed && (
              <p className="text-xs text-on-surface-variant mb-3 leading-relaxed">
                Sign in to save progress, run mock interviews, and unlock the AI tutor.
              </p>
            )}
            <Link
              href="/register"
              className={`w-full flex items-center justify-center gap-2 rounded-lg px-3 py-2.5 text-sm font-bold bg-primary text-on-primary hover:brightness-110 transition-all ${collapsed ? "px-0" : ""}`}
            >
              <User className="w-4 h-4 shrink-0" />
              {!collapsed && "Sign up free"}
            </Link>
            {!collapsed && (
              <Link href="/login" className="mt-2 w-full flex items-center justify-center text-xs text-on-surface-variant hover:text-primary transition-colors py-1">
                Already have an account
              </Link>
            )}
          </div>
        )}
      </aside>

      {/* Bottom Navigation for Mobile */}
      <nav className="md:hidden fixed bottom-0 left-0 right-0 h-16 bg-[#18221d]/80 backdrop-blur-xl border-t border-[#3a4a40]/10 flex items-center justify-around px-4 z-50">
        {MOBILE_NAV_ITEMS.map((item) => {
          const isActive = pathname === item.href
          const Icon = item.icon
          return (
            <Link
              key={item.href}
              href={item.href}
              className={`flex flex-col items-center gap-0.5 ${
                isActive ? "text-[#10e0a0]" : "text-on-surface-variant"
              }`}
            >
              <Icon className="w-5 h-5" />
              <span className={`text-[10px] ${isActive ? "font-bold" : ""}`}>{item.label}</span>
            </Link>
          )
        })}
        {/* Everything not in the 4 core slots (Roadmap, People, Profile, Admin,
            Sign out) lives behind this — otherwise those pages are completely
            unreachable on mobile. */}
        <button
          onClick={() => setMoreOpen(true)}
          className={`flex flex-col items-center gap-0.5 ${
            moreOpen || MOBILE_MORE_ITEMS.some((i) => i.href === pathname) || pathname === "/admin"
              ? "text-[#10e0a0]"
              : "text-on-surface-variant"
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
              {MOBILE_MORE_ITEMS.map((item) => {
                const isActive = pathname === item.href
                const Icon = item.icon
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    className={`flex items-center gap-3 rounded-lg px-4 py-3 ${
                      isActive ? "bg-[#115e4a] text-[#5eead4] font-bold" : "text-on-surface-variant hover:bg-[#233029]"
                    }`}
                  >
                    <Icon className="w-5 h-5" /> {item.label}
                  </Link>
                )
              })}
              {/* Sign out lives only in the header (mobile included) — not
                  repeated here, matching the admin console's "More" sheet. */}
              {role === "admin" && (
                <Link
                  href="/admin"
                  className="flex items-center gap-3 rounded-lg px-4 py-3 border border-primary/20 text-[#5eead4] hover:bg-[#233029] mt-1"
                >
                  <ShieldCheck className="w-5 h-5" /> Admin Console
                </Link>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Main Content Area */}
      <div className={`min-h-screen flex flex-col pb-20 md:pb-0 transition-[margin] duration-200 ${collapsed ? "md:ml-20" : "md:ml-72"}`}>
        <header className="w-full sticky top-0 bg-[#0f1714]/60 backdrop-blur-xl border-b border-[#3a4a40]/10 flex items-center justify-between px-gutter h-14 z-40">
          <div className="flex items-center gap-3">
            <button
              onClick={toggleSidebar}
              title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
              aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
              className="hidden md:flex items-center justify-center w-8 h-8 rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-[#233029] transition-colors"
            >
              {collapsed ? <PanelLeftOpen className="w-5 h-5" /> : <PanelLeftClose className="w-5 h-5" />}
            </button>
            <div className="md:hidden">
              <BrandLogo size="sm" hideText />
            </div>
            <h2 className="font-headline-lg text-title-md text-on-surface truncate max-w-[60vw]">
              {pageTitle(pathname)}
            </h2>
          </div>
          {/* mounted-gated: renders nothing until after hydration so the
              server's guest-only first paint always matches the client's. */}
          <div className="flex items-center gap-3">
            {mounted && (user ? (
              <>
                <NotificationBell />
                <Link
                  href="/profile"
                  title="Profile"
                  className="w-8 h-8 rounded-full border border-primary/20 p-0.5 flex items-center justify-center bg-surface-container-high overflow-hidden hover:border-primary/50 transition-colors"
                >
                  {user.avatar_url ? (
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
              </>
            ) : (
              <Link
                href="/register"
                className="flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-bold bg-primary text-on-primary hover:brightness-110 transition-all"
              >
                Sign up free
              </Link>
            ))}
          </div>
        </header>

        {/* The lesson viewer manages its own reading width, so it opts out of the
            global content cap and gets the full main area; all other pages stay capped. */}
        <main
          className={`flex-grow p-4 md:p-6 w-full ${
            pathname?.startsWith("/learn/lessons/") ? "" : "max-w-container-max mx-auto"
          }`}
        >
          {children}
        </main>
      </div>
      <TrackReselectModal />
    </div>
  )
}
