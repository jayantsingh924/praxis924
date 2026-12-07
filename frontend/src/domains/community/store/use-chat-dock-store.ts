/*
 * Praxis924 — global messaging UI state (the social hub).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * <MessagingLiveProvider/> (mounted once per layout) owns the single app-wide
 * messaging socket and writes here: it publishes the send-helpers so the inline
 * thread on /messages can send, raises live toasts + bumps the unread badge for
 * conversations you're not viewing, and tracks which conversation the /messages
 * thread pane currently shows (so it doesn't toast the chat you're reading).
 *
 * NOTE: the hook is still called `useChatDockStore` for import stability, but the
 * floating dock is gone — the open chat now renders inline on /messages.
 */
import { create } from "zustand"

import { onAuthCleared } from "@/shared/session/use-auth-store"
import type { Conversation } from "../api/messaging-service"
import type { MessagingSocket } from "../hooks/use-messaging-socket"

export interface MessageToast {
  id: string
  name: string
  preview: string
  conversationId: string
}

interface ChatDockState {
  // The conversation to open in the /messages inline thread pane. Set from anywhere
  // (a toast, a notification, a "Message" button) then navigate to /messages, which
  // reads this and opens the thread. Cleared when the page consumes/closes it.
  activeConversation: Conversation | null
  openConversation: (conv: Conversation) => void
  closeConversation: () => void

  // Which conversation the /messages thread pane is actually rendering right now.
  // The provider uses this to decide NOT to toast a message you're already reading.
  viewingConversationId: string | null
  setViewing: (id: string | null) => void

  // The app-wide socket's send-helpers, published by the provider so the inline
  // thread (a different component) can send/type/read over the one socket.
  socket: MessagingSocket | null
  setSocket: (s: MessagingSocket | null) => void

  // Live toasts raised when a message arrives for a conversation you're not viewing.
  toasts: MessageToast[]
  pushToast: (t: MessageToast) => void
  dismissToast: (id: string) => void

  // Bumped when an incoming message arrives so the header Messages unread badge
  // can re-fetch its count live (messages are their own surface, not the bell).
  unreadSignal: number
  bumpUnread: () => void

  // Which user's profile is open in the right-side ProfileSidePanel (null = closed).
  profileUserId: string | null
  openProfile: (userId: string) => void
  closeProfile: () => void

  /**
   * Drops every piece of per-user state. Called by the auth store's clearAuth:
   * both logout paths are SPA navigations, so this module's state survives them
   * — without this, the next user to sign in on the same browser sees the
   * previous one's open conversation header and any undismissed toasts.
   * `socket` is left alone: the provider owns it and tears it down on token loss.
   */
  reset: () => void
}

export const useChatDockStore = create<ChatDockState>((set) => ({
  activeConversation: null,
  openConversation: (conv) => set({ activeConversation: conv }),
  closeConversation: () => set({ activeConversation: null }),

  viewingConversationId: null,
  setViewing: (id) => set({ viewingConversationId: id }),

  socket: null,
  setSocket: (s) => set({ socket: s }),

  toasts: [],
  pushToast: (t) => set((s) => ({ toasts: [t, ...s.toasts.filter((x) => x.id !== t.id)].slice(0, 3) })),
  dismissToast: (id) => set((s) => ({ toasts: s.toasts.filter((x) => x.id !== id) })),

  unreadSignal: 0,
  bumpUnread: () => set((s) => ({ unreadSignal: s.unreadSignal + 1 })),

  profileUserId: null,
  openProfile: (userId) => set({ profileUserId: userId }),
  closeProfile: () => set({ profileUserId: null }),

  reset: () =>
    set({
      activeConversation: null,
      viewingConversationId: null,
      toasts: [],
      profileUserId: null,
      unreadSignal: 0,
    }),
}))

// Logout must not leak one user's messaging state to the next. The session store
// (shared/) can't import this domain, so the reset registers itself here.
onAuthCleared(() => useChatDockStore.getState().reset())
