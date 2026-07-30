/*
 * Praxis924 — global floating "Ask Lucy" launcher.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 *
 * Mounted once in the dashboard layout so Lucy is reachable from every page —
 * previously this button existed only on /roadmap.
 *
 * NOT to be confused with components/chat-dock.tsx, which is the DIRECT MESSAGING
 * dock. This one just routes to Lucy's own page.
 *
 * Offsets: the layout renders a `fixed bottom-0 h-16` mobile nav on `md:hidden`,
 * so a bottom-6 button would sit on top of it. `bottom-24` clears it on phones;
 * desktop has no bar and uses `md:bottom-10`.
 */
"use client"

import { usePathname, useRouter } from "next/navigation"
import { MessageSquare } from "lucide-react"

import { useChatDockStore } from "../store/use-chat-dock-store"
import { useUIStore } from "../store/use-ui-store"
import { useMentorPresence } from "../services/use-mentor-presence"

export function LucyLauncher() {
  const router = useRouter()
  const pathname = usePathname()
  const dockConversation = useChatDockStore((s) => s.activeConversation)
  // While a lesson is open, launching Lucy carries that lesson as her grounding
  // scope (/chat?lesson_id=…) — the same wiring as the lesson viewer's "Ask
  // Lucy" button, so the floating entry point stops opening a generic chat and
  // Lucy answers "in your current lesson…" like a mentor who was in the room.
  const activeLessonId = useUIStore((s) => s.activeLessonId)
  // Ambient presence, not a push: a single quiet dot when Lucy actually has
  // today's focus for this learner (never for a warming-up/dormant learner, and
  // no pulsing/count that would nag). Article VII — presence is free, pushes are
  // earned. Read-only; the hook stays silent on any failure.
  const presence = useMentorPresence("dashboard")
  const hasFocus = !!presence && !presence.warming_up && presence.today_focus.length > 0

  // Never float this over another chat's composer — its bottom-right corner is
  // exactly where every send button lives. That's Lucy's own page, /messages
  // (the inline thread), and any page where <ChatDock/> has a conversation open.
  // The dock case was a live bug: both elements independently parked at
  // `bottom-24 right-*` (each correctly clearing the mobile nav) at the same
  // z-50, and this button renders later — so it won the hit-test and sat on top
  // of the dock's send button and its minimized pill's close button, meaning
  // "Send" on a DM navigated to Lucy instead. Lucy stays one tap away in the
  // bottom nav / sidebar.
  if (pathname?.startsWith("/chat") || pathname === "/messages") return null
  if (dockConversation) return null
  // Not on surfaces Lucy HOSTS. A floating round button in the bottom-right corner is
  // the universal shape of a support widget (Intercom, Zendesk, Crisp) — and on a page
  // where Lucy is already the host, it is both redundant and the one element still
  // saying "help bot" about her. She has a way in from her own block and the sidebar.
  if (pathname === "/dashboard" || pathname?.startsWith("/dashboard/")) return null

  return (
    <button
      onClick={() => router.push(activeLessonId ? `/chat?lesson_id=${activeLessonId}` : "/chat")}
      aria-label="Ask Lucy"
      title="Ask Lucy"
      // Clear Lucy's reserved lane. The second behavioural walk found this button and
      // Lucy's body stacked in the same corner on every learning surface — two Lucy
      // affordances occupying one spot, which reads as one broken element rather than
      // two. The lane collapses to 0px where Lucy is absent, so utility surfaces keep
      // the original placement.
      style={{
        right: "calc(1rem + var(--lucy-lane, 0px))",
        bottom: "calc(6rem + env(safe-area-inset-bottom) + var(--lucy-lane-bottom, 0px))",
      }}
      className="fixed md:!bottom-10 w-14 h-14 md:w-16 md:h-16 bg-primary rounded-full shadow-[0_8px_24px_rgba(16,224,160,0.4)] flex items-center justify-center text-[#04261b] z-50 hover:scale-110 active:scale-90 transition-transform group border border-primary/20"
    >
      <MessageSquare className="w-6 h-6 fill-current" />
      {/* Ambient "Lucy has something for you today" — a quiet ring dot, not a badge. */}
      {hasFocus && (
        <span className="absolute -top-0.5 -right-0.5 w-3.5 h-3.5 rounded-full bg-amber-400 border-2 border-[#0f1714]" />
      )}
      <span className="absolute right-20 bg-[#18221d] px-4 py-2 rounded-lg text-sm border border-[#3a4a40]/30 opacity-0 group-hover:opacity-100 transition-opacity whitespace-nowrap pointer-events-none text-white hidden md:block">
        {hasFocus ? "Lucy has today's focus" : "Ask Lucy"}
      </span>
    </button>
  )
}
