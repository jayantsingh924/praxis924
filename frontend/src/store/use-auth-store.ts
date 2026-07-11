import { create } from "zustand"

interface UserProfile {
  id: string
  email: string
  full_name: string
  experience_level: string
  target_role: string
  target_companies: string
  role?: string
  // Onboarding profile
  goal?: string | null
  learning_track?: string | null
  // True/false once a track is set (whether that Technology still exists and
  // isn't soft-deleted); undefined/null if no track has been chosen yet.
  learning_track_valid?: boolean | null
  focus_areas?: string | null
  target_timeline_weeks?: number | null
  onboarding_completed?: boolean
  // Profile
  phone?: string | null
  avatar_url?: string | null
  email_verified?: boolean
}

interface AuthState {
  token: string | null
  refreshToken: string | null
  user: UserProfile | null
  /** Current login session id (from /auth/token), used for activity heartbeats. */
  sessionId: string | null
  setAuth: (token: string, refreshToken: string, user: UserProfile | null) => void
  setSessionId: (sessionId: string | null) => void
  clearAuth: () => void
}

// Corrupted storage (partial write, old format, the literal string "undefined")
// must not throw during module evaluation — that white-screens every route.
function readStoredUser(): UserProfile | null {
  if (typeof window === "undefined") return null
  try {
    const raw = localStorage.getItem("user")
    return raw ? JSON.parse(raw) : null
  } catch {
    try { localStorage.removeItem("user") } catch { /* ignore */ }
    return null
  }
}

export const useAuthStore = create<AuthState>((set) => ({
  token: typeof window !== "undefined" ? localStorage.getItem("token") : null,
  refreshToken: typeof window !== "undefined" ? localStorage.getItem("refreshToken") : null,
  user: readStoredUser(),
  sessionId: typeof window !== "undefined" ? localStorage.getItem("sessionId") : null,

  setAuth: (token, refreshToken, user) => {
    if (typeof window !== "undefined") {
      localStorage.setItem("token", token)
      localStorage.setItem("refreshToken", refreshToken)
      if (user) {
        localStorage.setItem("user", JSON.stringify(user))
      } else {
        localStorage.removeItem("user")
      }
    }
    set({ token, refreshToken, user })
  },

  setSessionId: (sessionId) => {
    if (typeof window !== "undefined") {
      if (sessionId) localStorage.setItem("sessionId", sessionId)
      else localStorage.removeItem("sessionId")
    }
    set({ sessionId })
  },

  clearAuth: () => {
    if (typeof window !== "undefined") {
      localStorage.removeItem("token")
      localStorage.removeItem("refreshToken")
      localStorage.removeItem("user")
      localStorage.removeItem("sessionId")
    }
    set({ token: null, refreshToken: null, user: null, sessionId: null })
  }
}))
