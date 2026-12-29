/*
 * Praxis924 — the social hub: a dedicated inline messaging screen.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * A WhatsApp-Web / Instagram-DM style two-pane layout: the left pane is the
 * conversation list + a Chats | People toggle (discover/search/follow); the right
 * pane renders the open conversation INLINE (no floating dock). On mobile the two
 * panes swap (list, or thread once a chat is open). The open chat is held in the
 * shared store so a toast / notification / "Message" button anywhere can open it here.
 */
"use client"

import { useCallback, useEffect, useMemo, useRef, useState } from "react"
import { MessageCircle, PenSquare, Search, Send, Users } from "lucide-react"

import { useAuthStore } from "@/shared/session/use-auth-store"
import { useChatDockStore } from "@/domains/community/store/use-chat-dock-store"
import { useUIStore } from "@/shared/store/use-ui-store"
import { ChatAvatar, timeAgo } from "@/shared/ui/chat-avatar"
import { PersonRow } from "@/domains/community/components/person-row"
import { ConversationThread } from "@/domains/community/components/conversation-thread"
import { socialService, type PublicUser } from "@/domains/community/api/social-service"
import { messagingService, type Conversation, type Participant } from "@/domains/community/api/messaging-service"

type Tab = "chats" | "people"

export default function MessagesPage() {
  const [mounted, setMounted] = useState(false)
  const me = useAuthStore((s) => s.user?.id) ?? null
  const active = useChatDockStore((s) => s.activeConversation)
  const openConversation = useChatDockStore((s) => s.openConversation)
  const closeConversation = useChatDockStore((s) => s.closeConversation)
  const openProfile = useChatDockStore((s) => s.openProfile)
  const unreadSignal = useChatDockStore((s) => s.unreadSignal)
  const setMobileImmersive = useUIStore((s) => s.setMobileImmersive)

  const [tab, setTab] = useState<Tab>("chats")
  const [conversations, setConversations] = useState<Conversation[]>([])
  const [search, setSearch] = useState("")
  const [people, setPeople] = useState<PublicUser[]>([])
  const [peopleLoading, setPeopleLoading] = useState(false)
  const peopleSeqRef = useRef(0)

  useEffect(() => { setMounted(true) }, [])

  // An open thread takes the whole phone screen: the bottom nav hides (the
  // thread header's back arrow replaces it) and this pane grows into the freed
  // 4rem. Desktop is unaffected — both panes show side by side and the nav is
  // md:hidden regardless. Cleared on unmount so navigating away can't strand
  // the nav in a hidden state.
  useEffect(() => {
    setMobileImmersive(!!active)
    return () => setMobileImmersive(false)
  }, [active, setMobileImmersive])
  // Deliberately NO cleanup of activeConversation here: navigating away hands the
  // open chat to the floating <ChatDock/>, and arriving with one already open
  // (from a toast / the dock / a profile) shows it inline — Facebook-style continuity.

  const refresh = useCallback(async () => {
    try {
      const res = await messagingService.listConversations()
      setConversations(res.items)
    } catch { /* silent */ }
  }, [])

  useEffect(() => {
    if (mounted && me) refresh()
  }, [mounted, me, refresh])

  // A live incoming/outgoing message (unreadSignal) changes list previews + unread.
  useEffect(() => {
    if (mounted && me) refresh()
  }, [unreadSignal, mounted, me, refresh])

  // People tab: browse the roster (no query) or search (>=2 chars), debounced.
  // The debounce cleanup only cancels a timer that hasn't fired — a request
  // already in flight still lands, and a slow one for an earlier query would
  // otherwise overwrite the newer results (and never self-correct until the
  // next keystroke). `seq` drops every response but the latest — the classic
  // search-race guard.
  useEffect(() => {
    if (tab !== "people" || !me) return
    const q = search.trim()
    setPeopleLoading(true)
    const t = setTimeout(() => {
      const seq = ++peopleSeqRef.current
      socialService.search({ q: q.length >= 2 ? q : undefined, limit: 30 })
        .then((res) => {
          if (seq !== peopleSeqRef.current) return
          setPeople(res.items.filter((u) => u.id !== me))
        })
        .catch(() => {
          if (seq === peopleSeqRef.current) setPeople([])
        })
        .finally(() => {
          if (seq === peopleSeqRef.current) setPeopleLoading(false)
        })
    }, 300)
    return () => clearTimeout(t)
  }, [tab, search, me])

  const other = useCallback((c: Conversation): Participant | undefined =>
    c.participants.find((p) => p.user_id !== me), [me])
  const convTitle = useCallback((c: Conversation): string =>
    c.is_group ? (c.title || "Group") : (other(c)?.full_name || "Conversation"), [other])
  const convAvatar = useCallback((c: Conversation): string | null | undefined =>
    c.is_group ? null : other(c)?.avatar_url, [other])

  const followPerson = useCallback(async (u: PublicUser) => {
    setPeople((prev) => prev.map((p) => (p.id === u.id ? { ...p, is_following: true } : p)))
    try { await socialService.follow(u.id) } catch { /* ignore */ }
  }, [])

  const messagePerson = useCallback(async (u: PublicUser) => {
    try {
      const conv = await messagingService.startDirect(u.id)
      await refresh()
      openConversation(conv)
      setTab("chats")
    } catch { /* only offered when mutual */ }
  }, [refresh, openConversation])

  const filteredConvs = useMemo(() => {
    const q = search.trim().toLowerCase()
    return q ? conversations.filter((c) => convTitle(c).toLowerCase().includes(q)) : conversations
  }, [conversations, search, convTitle])

  if (!mounted) return null
  if (!me) return <div className="p-6 text-on-surface-variant">Please log in.</div>

  return (
    // Full-bleed under the header, like WhatsApp-Web / the design mockup: the
    // negative margins cancel <main>'s p-4/p-6 so the two panes touch the edges.
    // Mobile height budget: header 3.5rem + bottom nav 4rem (+ slack) = 8rem —
    // but an open thread hides that nav (mobileImmersive), so it reclaims the
    // 4rem and only the header is subtracted. dvh, never vh: on iOS Safari vh
    // is the toolbars-retracted height, which would push the composer under the
    // toolbar (md: starts at 768px = iPad portrait, a real touch device).
    // The RIGHT margin cannot be md:-m-6: <main> sets its right padding inline to
    // max(1rem, var(--lucy-lane)), which beats md:p-6, so -1.5rem overshot by 8px and
    // the page scrolled sideways on desktop. Cancel exactly what <main> applied.
    <div
      className={`${active ? "h-[calc(100dvh-3.5rem)]" : "h-[calc(100dvh-8rem)]"} md:h-[calc(100dvh-3.5rem)] -m-4 md:-m-6`}
      style={{ marginRight: "calc(-1 * max(1rem, var(--lucy-lane, 0px)))" }}
    >
      <div className="h-full flex bg-[#0f1714] overflow-hidden">
        {/* ── Left pane: conversation list + Chats|People ───────────────────── */}
        <div className={`${active ? "hidden md:flex" : "flex"} w-full md:w-80 lg:w-96 shrink-0 flex-col border-r border-[#3a4a40]/20 min-h-0`}>
          <div className="flex items-center justify-between px-4 pt-4 pb-2 shrink-0">
            <h1 className="font-bold text-xl">Messages</h1>
            <button onClick={() => { setTab("people"); setSearch("") }} title="Find people" className="text-on-surface hover:text-primary transition-colors">
              <PenSquare className="w-5 h-5" />
            </button>
          </div>

          <div className="px-3 pb-2 shrink-0">
            <div className="flex items-center gap-2 bg-[#22302a] rounded-full px-4 py-2">
              <Search className="w-4 h-4 text-on-surface-variant shrink-0" />
              <input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder={tab === "chats" ? "Search chats…" : "Search people…"}
                className="bg-transparent outline-none text-sm w-full placeholder:text-on-surface-variant"
              />
            </div>
          </div>

          <div className="flex gap-1 px-3 pb-3 shrink-0">
            {(["chats", "people"] as Tab[]).map((t) => (
              <button
                key={t}
                onClick={() => setTab(t)}
                className={`flex-1 text-sm font-semibold rounded-lg py-1.5 capitalize transition-colors ${tab === t ? "bg-[#115e4a] text-[#5eead4]" : "text-on-surface-variant hover:text-on-surface hover:bg-[#22302a]/50"}`}
              >
                {t}
              </button>
            ))}
          </div>

          <div className="flex-1 min-h-0 overflow-y-auto px-2 pb-2">
            {tab === "chats" ? (
              filteredConvs.length === 0 ? (
                <div className="flex flex-col items-center justify-center text-center py-16 px-6">
                  <div className="w-16 h-16 rounded-full border-2 border-on-surface flex items-center justify-center mb-4">
                    <Send className="w-7 h-7 -rotate-12" />
                  </div>
                  <h2 className="text-base font-semibold">Your messages</h2>
                  <p className="text-sm text-on-surface-variant mt-1 mb-4">
                    {search ? "No chats match." : "Find someone in People to start chatting."}
                  </p>
                  <button onClick={() => setTab("people")} className="bg-primary text-black font-semibold text-sm rounded-lg px-4 py-2 hover:opacity-90">
                    Find people
                  </button>
                </div>
              ) : (
                filteredConvs.map((c) => {
                  const mineLast = c.last_message?.sender_id === me
                  const preview = c.last_message ? `${mineLast ? "You: " : ""}${c.last_message.content}` : "Say hi 👋"
                  return (
                    <button
                      key={c.id}
                      onClick={() => openConversation(c)}
                      className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-xl transition-colors ${active?.id === c.id ? "bg-[#22302a]" : "hover:bg-[#22302a]/50"}`}
                    >
                      <ChatAvatar name={convTitle(c)} url={convAvatar(c)} size={52} />
                      <div className="flex-1 min-w-0 text-left">
                        <div className="flex items-center gap-1.5">
                          {c.is_group && <Users className="w-3.5 h-3.5 shrink-0 text-on-surface-variant" />}
                          <span className={`truncate ${c.unread_count > 0 ? "font-bold" : "font-semibold"}`}>{convTitle(c)}</span>
                          {c.last_message && <span className="ml-auto shrink-0 text-[11px] text-on-surface-variant">{timeAgo(c.last_message.created_at)}</span>}
                        </div>
                        <div className="flex items-center gap-1 text-xs text-on-surface-variant">
                          <span className={`truncate ${c.unread_count > 0 ? "text-on-surface font-medium" : ""}`}>{preview}</span>
                          {c.unread_count > 0 && <span className="ml-auto shrink-0 w-2 h-2 rounded-full bg-primary" />}
                        </div>
                      </div>
                    </button>
                  )
                })
              )
            ) : (
              <>
                {peopleLoading && people.length === 0 && (
                  <p className="p-4 text-sm text-on-surface-variant text-center">Loading…</p>
                )}
                {!peopleLoading && people.length === 0 && (
                  <p className="p-6 text-sm text-on-surface-variant text-center">
                    {search.trim().length >= 2 ? "No people match." : "No other learners yet."}
                  </p>
                )}
                {people.map((u) => {
                  const mutual = u.is_following && u.follows_me
                  return (
                    <PersonRow
                      key={u.id}
                      name={u.full_name}
                      avatarUrl={u.avatar_url}
                      subtitle={u.target_role}
                      onClick={() => openProfile(u.id)}
                      action={
                        mutual ? (
                          <button onClick={() => messagePerson(u)} className="inline-flex items-center gap-1 text-xs font-bold bg-primary text-black rounded-lg px-3 py-1.5 hover:opacity-90">
                            <MessageCircle className="w-3.5 h-3.5" /> Message
                          </button>
                        ) : u.is_following ? (
                          <span className="text-xs text-on-surface-variant border border-[#3a4a40]/40 rounded-lg px-3 py-1.5">Requested</span>
                        ) : (
                          <button onClick={() => followPerson(u)} className="text-xs font-bold border border-primary/30 text-primary rounded-lg px-3 py-1.5 hover:bg-primary/10">
                            Follow
                          </button>
                        )
                      }
                    />
                  )
                })}
              </>
            )}
          </div>
        </div>

        {/* ── Right pane: the open conversation, inline ─────────────────────── */}
        <div className={`${active ? "flex" : "hidden md:flex"} flex-1 min-w-0`}>
          {active ? (
            <ConversationThread conversation={active} onBack={closeConversation} />
          ) : (
            <div className="flex-1 flex flex-col items-center justify-center text-center text-on-surface-variant px-6">
              <div className="w-20 h-20 rounded-full border-2 border-on-surface/40 flex items-center justify-center mb-4">
                <Send className="w-9 h-9 -rotate-12" />
              </div>
              <h2 className="text-lg font-semibold text-on-surface">Your messages</h2>
              <p className="text-sm mt-1">Pick a conversation, or find someone in People to start chatting.</p>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
