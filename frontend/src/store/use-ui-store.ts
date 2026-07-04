/*
 * Praxis924 — global UI state: sidebar collapse + distraction-free focus mode.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
import { create } from "zustand"

const SIDEBAR_KEY = "ui.sidebarCollapsed"

interface UIState {
  /** Desktop sidebar collapsed to an icon-rail. Persisted across sessions. */
  sidebarCollapsed: boolean
  /** Distraction-free reading: hides the app shell chrome. Not persisted. */
  focusMode: boolean
  toggleSidebar: () => void
  setSidebarCollapsed: (value: boolean) => void
  toggleFocusMode: () => void
  setFocusMode: (value: boolean) => void
}

export const useUIStore = create<UIState>((set, get) => ({
  sidebarCollapsed:
    typeof window !== "undefined" && localStorage.getItem(SIDEBAR_KEY) === "1",
  focusMode: false,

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
}))
