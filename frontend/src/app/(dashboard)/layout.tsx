"use client"

import Link from "next/link"
import { useEffect } from "react"
import { usePathname, useRouter } from "next/navigation"
import {
  LayoutDashboard,
  Map,
  BarChart3,
  User,
  Brain,
  ShieldCheck,
  LogOut,
  PanelLeftClose,
  PanelLeftOpen,
  Search,
  CalendarClock,
  Users2,
  Sparkles,
} from "lucide-react"
import { useAuthStore } from "../../store/use-auth-store"
import { useUIStore } from "../../store/use-ui-store"
import { activityService } from "../../services/activity-service"
import { NotificationBell } from "../../components/notification-bell"

// How often to ping the backend while a tab is visible. Kept short enough that
// "last active" / time-spent tracking stays reasonably accurate.
const HEARTBEAT_INTERVAL_MS = 30_000

const SIDEBAR_ITEMS = [
  { label: "Dashboard", href: "/dashboard", icon: LayoutDashboard },
  { label: "Search", href: "/search", icon: Search },
  { label: "Lucy AI Teacher", href: "/chat", icon: Sparkles },
  { label: "Roadmap", href: "/roadmap", icon: Map },
  { label: "Progress", href: "/progress", icon: BarChart3 },
  { label: "People", href: "/people", icon: Users2 },
  { label: "Profile", href: "/profile", icon: User },
]

const MOBILE_NAV_ITEMS = [
  { label: "Home", href: "/dashboard", icon: LayoutDashboard },
  { label: "Lucy", href: "/chat", icon: Sparkles },
  { label: "Search", href: "/search", icon: Search },
  { label: "Progress", href: "/progress", icon: BarChart3 }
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
  const sessionId = useAuthStore((state) => state.sessionId)
  const clearAuth = useAuthStore((state) => state.clearAuth)
  const role = user?.role

  const collapsed = useUIStore((state) => state.sidebarCollapsed)
  const toggleSidebar = useUIStore((state) => state.toggleSidebar)
  const focusMode = useUIStore((state) => state.focusMode)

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
        <Link href="/" className={`mb-stack-lg flex items-center gap-3 ${collapsed ? "px-0 justify-center" : "px-6"}`}>
          <Brain className="text-primary w-8 h-8 shrink-0" />
          {!collapsed && (
            <h1 className="font-display-lg text-title-md font-bold text-primary whitespace-nowrap">Praxis924</h1>
          )}
        </Link>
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
          {role === "admin" && (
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
        {user ? (
          /* Logged-in user panel */
          <div className={`mt-auto py-4 mx-2 rounded-xl bg-[#26332c]/30 border border-[#3a4a40]/20 ${collapsed ? "px-2" : "px-4"}`}>
            <Link
              href="/profile"
              title={collapsed ? "Profile" : undefined}
              className={`flex items-center gap-3 rounded-lg -mx-1 px-1 py-1 hover:bg-[#233029] transition-colors ${collapsed ? "justify-center" : ""}`}
            >
              <div className="w-10 h-10 rounded-full bg-[#115e4a]/20 flex items-center justify-center border border-primary/20 shrink-0 overflow-hidden">
                {user.avatar_url ? (
                  // eslint-disable-next-line @next/next/no-img-element
                  <img src={user.avatar_url} alt="" className="w-full h-full object-cover" />
                ) : (
                  <User className="w-5 h-5 text-primary" />
                )}
              </div>
              {!collapsed && (
                <div className="min-w-0 flex-1">
                  <p className="font-title-md text-body-base text-on-surface font-bold leading-tight truncate">
                    {user.full_name || "Learner"}
                  </p>
                  <p className="font-body-sm text-on-surface-variant capitalize">{role || "user"}</p>
                </div>
              )}
            </Link>
            <button
              onClick={handleLogout}
              title="Sign out"
              className="mt-3 w-full flex items-center justify-center gap-2 rounded-lg px-3 py-2 text-sm text-on-surface-variant hover:text-red-300 hover:bg-red-500/10 transition-colors"
            >
              <LogOut className="w-4 h-4 shrink-0" /> {!collapsed && "Sign out"}
            </button>
          </div>
        ) : (
          /* Guest panel — prompt to sign in */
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
      </nav>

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
            <Brain className="text-primary w-6 h-6 md:hidden" />
            <h2 className="font-headline-lg text-title-md text-on-surface truncate max-w-[60vw]">
              {pageTitle(pathname)}
            </h2>
          </div>
          <div className="flex items-center gap-3">
            {user ? (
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
            )}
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
    </div>
  )
}
