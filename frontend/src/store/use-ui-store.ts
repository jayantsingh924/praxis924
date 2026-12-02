/*
 * Praxis924 — global UI state: sidebar collapse + distraction-free focus mode.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import { create } from "zustand"

const SIDEBAR_KEY = "ui.sidebarCollapsed"

interface UIState {
  /** Desktop sidebar collapsed to an icon-rail. Persisted across sessions. */
  sidebarCollapsed: boolean
  /** Distraction-free reading: hides the app shell chrome. Not persisted. */
  focusMode: boolean
  /** Lesson currently open in the viewer, if any — read by the activity
   * heartbeat so time-spent is attributed to the right lesson. Not persisted. */
  activeLessonId: string | null
  /**
   * An open conversation owns the whole phone screen: the bottom nav is hidden
   * so it can't sit in the middle of the chat, and the thread's own header
   * carries the back affordance instead (Instagram/WhatsApp behaviour). Mobile
   * only — the nav is `md:hidden` anyway, so this is a no-op on desktop.
   * Unlike focusMode this keeps the app header; it only drops the bottom bar.
   * Not persisted.
   */
  mobileImmersive: boolean
  toggleSidebar: () => void
  setSidebarCollapsed: (value: boolean) => void
  toggleFocusMode: () => void
  setFocusMode: (value: boolean) => void
  setActiveLessonId: (lessonId: string | null) => void
  setMobileImmersive: (value: boolean) => void
}

export const useUIStore = create<UIState>((set, get) => ({
  sidebarCollapsed:
    typeof window !== "undefined" && localStorage.getItem(SIDEBAR_KEY) === "1",
  focusMode: false,
  activeLessonId: null,
  mobileImmersive: false,

  toggleSidebar: () => {
    const next = !get().sidebarCollapsed
    if (typeof window !== "undefined") {
      localStorage.setItem(SIDEBAR_KEY, next ? "1" : "0")
    }
    set({ sidebarCollapsed: next })
  },

  setSidebarCollapsed: (value) => {
    if (typeof window !== "undefined") {
      localStorage.setItem(SIDEBAR_KEY, value ? "1" : "0")
    }
    set({ sidebarCollapsed: value })
  },

  toggleFocusMode: () => set({ focusMode: !get().focusMode }),
  setFocusMode: (value) => set({ focusMode: value }),
  setActiveLessonId: (lessonId) => set({ activeLessonId: lessonId }),
  setMobileImmersive: (value) => set({ mobileImmersive: value }),
}))
