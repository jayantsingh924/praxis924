"use client"

import Link from "next/link"
import { Fragment, useEffect, useRef, useState } from "react"
import { usePathname, useRouter } from "next/navigation"
import {
  Target,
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
  MessageCircle,
  KeyRound,
} from "lucide-react"
import { useAuthStore } from "@/shared/session/use-auth-store"
import { useUIStore } from "@/shared/store/use-ui-store"
import { activityService } from "@/domains/community/api/activity-service"
import { authService } from "@/domains/identity/api/auth-service"
import { NotificationBell } from "@/domains/community/components/notification-bell"
import { BrandLogo } from "@/shared/ui/brand-logo"
import { TrackReselectModal } from "@/domains/learning/components/track-reselect-modal"
import { MessagingLiveProvider } from "@/domains/community/components/messaging-live-provider"
import { MessageToaster } from "@/domains/community/components/message-toaster"
import { MessagesNavBadge, useUnreadCount } from "@/domains/community/components/messages-nav-badge"
import { ProfileSidePanel } from "@/domains/community/components/profile-side-panel"
import { ChatDock } from "@/domains/community/components/chat-dock"
import { LucyLauncher, useLucyLauncherVisible } from "@/domains/mentor/components/lucy-launcher"
import { PaywallModal } from "@/domains/administration/components/paywall-modal"
import { TrialBadge } from "@/domains/administration/components/trial-badge"
import { BetaBanner } from "@/shared/layout/beta-banner"
import { LanguageToggle } from "@/domains/identity/components/language-toggle"

// How often to ping the backend while a tab is visible. Kept short enough that
// "last active" / time-spent tracking stays reasonably accurate.
const HEARTBEAT_INTERVAL_MS = 30_000

// Profile, Progress and People live in the header avatar menu (desktop + mobile
// both), not here — a sidebar/nav entry would just duplicate the account menu.
// Lucy has NO nav entry (owner ruling 2026-07-30): she is the interface, not a
// feature — a menu item named "Lucy" filed her between Search and Messages as if
// she were a screen. Chat stays reachable through her own presence: the floating
// launcher on learning surfaces and the host's "Ask Lucy" link on the dashboard. On phones
// that launcher sits in a gap in the middle of the bottom bar, unlabelled.
// "My Goal" is named for how a learner thinks ("what am I working toward?"), not for the
// engine behind it. It sits ABOVE Your Journey deliberately: the journey answers "where am
// I in this track", the goal answers "where am I going and what is still missing" — and the
// second question is the one that should frame the first.
const SIDEBAR_ITEMS = [
  { label: "Dashboard", href: "/dashboard", icon: LayoutDashboard },
  { label: "Search", href: "/search", icon: Search },
  { label: "Messages", href: "/messages", icon: MessageCircle },
  { label: "My Goal", href: "/goal", icon: Target },
  { label: "Your Journey", href: "/journey", icon: Map },
]

// Messages sits dead centre — it's the most-tapped slot and the easiest to reach
// with a thumb. The header's Messages icon is desktop-only for the same reason.
const MOBILE_NAV_ITEMS = [
  { label: "Home", href: "/dashboard", icon: LayoutDashboard },
  { label: "Messages", href: "/messages", icon: MessageCircle },
  { label: "Search", href: "/search", icon: Search },
  { label: "My Goal", href: "/goal", icon: Target },
]

// Account-scoped destinations, surfaced only through the header avatar menu
// (identical on desktop and mobile). Admin Console is appended for admins.
// "People" was retired — discovery/following/profiles now live in Messaging.
const ACCOUNT_MENU_ITEMS = [
  { label: "Profile", href: "/profile", icon: User },
  { label: "Progress", href: "/progress", icon: BarChart3 },
  { label: "Change password", href: "/change-password", icon: KeyRound },
]

/** Clean title segments from the path, dropping UUID / numeric id segments.
 * The header shows the FULL chain only on desktop; on mobile just the current
 * page name — pages that need real ancestry (Browse, lesson viewer) render
 * their own server-derived breadcrumb, so a second truncated copy up here was
 * pure noise on a 375px screen (and the two competed for the same row). */
function pageTitleSegments(pathname: string | null): string[] {
  const segments = (pathname || "").split("/").filter(Boolean)
  const clean = segments.filter(
    (s) => !/^[0-9a-f]{8}-[0-9a-f]{4}-/i.test(s) && !/^\d+$/.test(s)
  )
  if (clean.length === 0) return ["Dashboard"]
  // LJX-R5: the external name is "Learning Journey" — /roadmap is an internal URL
  // segment and must not leak into the header as a page name.
  const RENAMES: Record<string, string> = { roadmap: "Your Journey" }
  return clean.map((s) => RENAMES[s] ?? s.replace(/-/g, " ").replace(/\b\w/g, (c) => c.toUpperCase()))
}

const MOBILE_TITLES: Record<string, string> = { Dashboard: "Home" }

export default function DashboardLayout({
  children
}: {
  children: React.ReactNode
}) {
  const pathname = usePathname()
  const router = useRouter()
  const user = useAuthStore((state) => state.user)
  const token = useAuthStore((state) => state.token)
  const sessionId = useAuthStore((state) => state.sessionId)
  const clearAuth = useAuthStore((state) => state.clearAuth)
  const setUser = useAuthStore((state) => state.setUser)
  const role = user?.role

  const collapsed = useUIStore((state) => state.sidebarCollapsed)
  const toggleSidebar = useUIStore((state) => state.toggleSidebar)
  const focusMode = useUIStore((state) => state.focusMode)
  const mobileImmersive = useUIStore((state) => state.mobileImmersive)
  const unreadCount = useUnreadCount()
  const lucyInBar = useLucyLauncherVisible()
  const [accountMenuOpen, setAccountMenuOpen] = useState(false)
  const accountMenuRef = useRef<HTMLDivElement>(null)

  // Never leave the account menu open across a navigation.
  useEffect(() => { setAccountMenuOpen(false) }, [pathname])

  // Close the account menu on an outside click or Escape.
  useEffect(() => {
    if (!accountMenuOpen) return
    const onPointer = (e: MouseEvent) => {
      if (accountMenuRef.current && !accountMenuRef.current.contains(e.target as Node)) {
        setAccountMenuOpen(false)
      }
    }
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") setAccountMenuOpen(false) }
    document.addEventListener("mousedown", onPointer)
    document.addEventListener("keydown", onKey)
    return () => {
      document.removeEventListener("mousedown", onPointer)
      document.removeEventListener("keydown", onKey)
    }
  }, [accountMenuOpen])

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
    const epoch = useAuthStore.getState().authEpoch
    authService.getProfile().then((profile) => {
      if (profile) setUser(profile, epoch)
    }).catch(() => {})
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token])

  const handleLogout = () => {
    // Pass the token explicitly — clearAuth() below wipes it before axios's
    // request interceptor would get a chance to read it. See activity-service.
    if (sessionId) activityService.endSession(sessionId, token)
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
              href="/admin/dashboard"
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

      {/* Bottom Navigation for Mobile. Account-scoped pages (Profile, Progress,
          Admin, Sign out) live in the header avatar menu, present on mobile too —
          so the bar stays at 5 core slots with no "More" sheet. Hidden while a
          conversation is open (mobileImmersive): a nav bar pinned across the
          bottom of a chat competes with the composer and eats mis-taps. */}
      {!mobileImmersive && (
        <nav className="md:hidden fixed bottom-0 left-0 right-0 h-[calc(4rem+env(safe-area-inset-bottom))] pb-[env(safe-area-inset-bottom)] bg-[#18221d]/80 backdrop-blur-xl border-t border-[#3a4a40]/10 flex items-center justify-around px-2 z-50">
          {MOBILE_NAV_ITEMS.map((item, i) => {
            const isActive = pathname === item.href
            const Icon = item.icon
            return (
              <Fragment key={item.href}>
              {lucyInBar && i === MOBILE_NAV_ITEMS.length / 2 && <span aria-hidden className="w-14 shrink-0" />}
              <Link
                href={item.href}
                className={`flex flex-col items-center gap-0.5 min-w-0 flex-1 ${
                  isActive ? "text-[#10e0a0]" : "text-on-surface-variant"
                }`}
              >
                <span className="relative">
                  <Icon className="w-5 h-5" />
                  {item.href === "/messages" && unreadCount > 0 && (
                    <span className="absolute -top-1 -right-1.5 min-w-[15px] h-[15px] px-1 rounded-full bg-primary text-on-primary text-[9px] font-bold flex items-center justify-center">
                      {unreadCount > 9 ? "9+" : unreadCount}
                    </span>
                  )}
                </span>
                <span className={`text-[10px] truncate max-w-full ${isActive ? "font-bold" : ""}`}>
                  {item.label}
                </span>
              </Link>
              </Fragment>
            )
          })}
        </nav>
      )}

      {/* Main Content Area. The pb-20 reserves room for the fixed bottom nav —
          drop it when that nav is hidden, or the chat pane ends 5rem short. */}
      <div className={`min-h-screen flex flex-col ${mobileImmersive ? "pb-0" : "pb-[calc(5rem+env(safe-area-inset-bottom))]"} md:pb-0 transition-[margin] duration-200 ${collapsed ? "md:ml-20" : "md:ml-72"}`}>
        <BetaBanner />
        <header className="w-full sticky top-0 bg-[#0f1714]/60 backdrop-blur-xl border-b border-[#3a4a40]/10 flex items-center justify-between px-gutter h-14 z-40">
          <div className="flex items-center gap-3 min-w-0 flex-1">
            <button
              onClick={toggleSidebar}
              title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
              aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
              className="hidden md:flex items-center justify-center w-8 h-8 rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-[#233029] transition-colors shrink-0"
            >
              {collapsed ? <PanelLeftOpen className="w-5 h-5" /> : <PanelLeftClose className="w-5 h-5" />}
            </button>
            <div className="md:hidden shrink-0">
              <BrandLogo size="sm" hideText />
            </div>
            {/* min-w-0 lets this actually shrink inside the flex row instead of
                holding its max-w cap even when the right-side icon cluster needs
                the room — without it, a long breadcrumb (e.g. a nested technology/
                framework/lesson title) pushed the header past 375px on mobile. */}
            <h2 className="font-headline-lg text-title-md text-on-surface truncate min-w-0 max-w-[45vw] sm:max-w-[60vw]">
              {/* The phone header uses the bottom nav's own names ("Home"), which also fit
                  at 320px next to the language toggle ("Dash…" before). */}
              <span className="md:hidden">{MOBILE_TITLES[pageTitleSegments(pathname).at(-1) ?? ""] ?? pageTitleSegments(pathname).at(-1)}</span>
              <span className="hidden md:inline">{pageTitleSegments(pathname).join(" › ")}</span>
            </h2>
          </div>
          {/* mounted-gated: renders nothing until after hydration so the
              server's guest-only first paint always matches the client's. */}
          <div className="flex items-center gap-2 sm:gap-3 shrink-0">
            {mounted && (user ? (
              <>
                {/* Desktop only: on a phone the bottom nav's Messages slot carries
                    the same live count, so a second copy up here is redundant.
                    (Live toasts are unaffected — they're their own surface.) */}
                <TrialBadge />
                <div className="hidden md:block">
                  <MessagesNavBadge />
                </div>
                <LanguageToggle />
                <NotificationBell />
                <div className="relative" ref={accountMenuRef}>
                  <button
                    onClick={() => setAccountMenuOpen((v) => !v)}
                    title="Account"
                    aria-haspopup="menu"
                    aria-expanded={accountMenuOpen}
                    className={`w-8 h-8 rounded-full border p-0.5 flex items-center justify-center bg-surface-container-high overflow-hidden transition-colors ${
                      accountMenuOpen ? "border-primary/60" : "border-primary/20 hover:border-primary/50"
                    }`}
                  >
                    {user.avatar_url ? (
                      // eslint-disable-next-line @next/next/no-img-element
                      <img src={user.avatar_url} alt="" className="w-full h-full object-cover rounded-full" />
                    ) : (
                      <User className="w-3.5 h-3.5 text-primary" />
                    )}
                  </button>
                  {accountMenuOpen && (
                    <div
                      role="menu"
                      className="absolute right-0 top-full mt-2 w-56 rounded-xl bg-[#18221d] border border-[#3a4a40]/30 shadow-xl py-1.5 z-50 animate-slide-in-up"
                    >
                      <div className="px-4 py-2 border-b border-[#3a4a40]/20 mb-1">
                        <p className="text-sm font-bold text-on-surface truncate">{user.full_name || "Learner"}</p>
                        <p className="text-xs text-on-surface-variant truncate">{user.email}</p>
                      </div>
                      {ACCOUNT_MENU_ITEMS.map((item) => {
                        const isActive = pathname === item.href
                        const Icon = item.icon
                        return (
                          <Link
                            key={item.href}
                            href={item.href}
                            role="menuitem"
                            className={`flex items-center gap-3 px-4 py-2.5 text-sm ${
                              isActive ? "text-[#5eead4] font-bold bg-[#115e4a]/40" : "text-on-surface-variant hover:text-on-surface hover:bg-[#233029]"
                            }`}
                          >
                            <Icon className="w-4 h-4 shrink-0" /> {item.label}
                          </Link>
                        )
                      })}
                      {role === "admin" && (
                        <Link
                          href="/admin/dashboard"
                          role="menuitem"
                          className="flex items-center gap-3 px-4 py-2.5 text-sm text-[#5eead4] hover:bg-[#233029]"
                        >
                          <ShieldCheck className="w-4 h-4 shrink-0" /> Admin Console
                        </Link>
                      )}
                      <div className="border-t border-[#3a4a40]/20 mt-1 pt-1">
                        <button
                          onClick={handleLogout}
                          role="menuitem"
                          className="w-full flex items-center gap-3 px-4 py-2.5 text-sm text-on-surface-variant hover:text-red-300 hover:bg-red-500/10 transition-colors"
                        >
                          <LogOut className="w-4 h-4 shrink-0" /> Sign out
                        </button>
                      </div>
                    </div>
                  )}
                </div>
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

        {/* The lesson viewer and the messaging hub manage their own width (the
            hub needs the full main area for its 2-pane WhatsApp-Web-style layout),
            so both opt out of the global content cap; all other pages stay capped. */}
        {/* SP-5: the lane is RESERVED, not floated over. `--lucy-lane` is set by
            LucyShell and is 0px on any surface where Lucy is absent, so utility pages
            lose no width. On phones the reserve is vertical (--lucy-lane-bottom)
            because a side lane would eat a 375px screen. */}
        <main
          className={`flex-grow p-4 md:p-6 w-full ${
            pathname?.startsWith("/learn/lessons/") || pathname === "/messages" ? "" : "max-w-container-max mx-auto"
          }`}
          style={{
            paddingRight: "max(1rem, var(--lucy-lane, 0px))",
            paddingBottom: "calc(1rem + var(--lucy-lane-bottom, 0px))",
          }}
        >
          {children}
        </main>
      </div>
      <TrackReselectModal />
      <MessagingLiveProvider />
      <MessageToaster />
      <ProfileSidePanel />
      {/* Direct-messaging dock (NOT Lucy) — owns the app-wide messaging socket. */}
      <ChatDock />
      {/* Lucy, reachable from every page. Hides itself on /chat. */}
      <LucyLauncher />
      {/* NOTE: Lucy's body register is deliberately NOT mounted here. It lives in the
          ROOT layout (domains/mentor/components/lucy-shell.tsx) so she survives crossing route groups
          — /practice/* sits outside (dashboard), and a mount here made her vanish
          exactly where struggle begins (TR-1, TR-5, R3, A1). Do not re-add it. */}
      {/* App-wide paywall — opens on a 402 subscription_required (inert when the
          gate is off). */}
      <PaywallModal />
    </div>
  )
}

