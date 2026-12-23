import { create } from "zustand"

/**
 * Listeners run synchronously inside clearAuth(), BEFORE the session fields are
 * nulled — the slot where per-user, in-memory domain state (e.g. the chat dock)
 * must be reset so it can't leak from one user to the next.
 *
 * The session lives in shared/ (it's infrastructure: apiClient reads the token),
 * and shared/ never imports a domain. So instead of this store reaching into
 * domains, each domain store registers its own reset at module load. A store
 * whose module was never loaded has no in-memory state to reset.
 */
type AuthClearedListener = () => void
const authClearedListeners = new Set<AuthClearedListener>()

/** Register a reset to run on every logout. Returns an unsubscribe function. */
export function onAuthCleared(listener: AuthClearedListener): () => void {
  authClearedListeners.add(listener)
  return () => {
    authClearedListeners.delete(listener)
  }
}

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
  /** @deprecated onboarding contract R5 — never asked, silently defaulted. Read-only
   *  legacy; onboarding no longer writes it. Use `weekly_commitment`. */
  target_timeline_weeks?: number | null
  /** R5 — the band the learner chose: 2_3_hrs | 4_6_hrs | 7_10_hrs | 10_plus_hrs.
   *  The Roadmap Service DERIVES an estimated completion from it. */
  weekly_commitment?: string | null
  /** DERIVED server-side (onboarding contract §3). The UI renders it and must never
   *  recompute it from the individual facts — a second derivation is how two things start
   *  disagreeing about whether onboarding is finished. */
  onboarding_state?: {
    state: "not_started" | "in_progress" | "awaiting_roadmap" | "ready"
    missing: string[]
    collected: string[]
  } | null
  onboarding_completed?: boolean
  /** D9 (2026-12-20): where the learner is in the onboarding SCREENS. PATCH merges keys. */
  onboarding_progress?: {
    welcome_seen?: boolean
    language_confirmed?: boolean
    target_text_draft?: string
  } | null
  // Profile
  phone?: string | null
  avatar_url?: string | null
  email_verified?: boolean
  /** Learner's language preference — "en" | "hi". Presentation-only: never
   *  changes lesson progress, mastery, or Mentor OS state. Defaults to "en". */
  preferred_language?: "en" | "hi"
}

interface AuthState {
  token: string | null
  refreshToken: string | null
  user: UserProfile | null
  /** Current login session id (from /auth/token), used for activity heartbeats. */
  sessionId: string | null
  /**
   * Bumped by every clearAuth(). An async caller that captured auth state before
   * a logout can pass the epoch it saw; a mismatch means a logout happened in
   * between and the write is dropped. See setAuth / setUser.
   */
  authEpoch: number
  /** Establishes a session (login, or a token refresh). Prefer setUser for profile-only updates. */
  setAuth: (
    token: string,
    refreshToken: string,
    user: UserProfile | null,
    epoch?: number
  ) => void
  /** Updates the profile only, leaving the live token/refreshToken untouched. */
  setUser: (user: UserProfile, epoch?: number) => void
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

export const useAuthStore = create<AuthState>((set, get) => ({
  token: typeof window !== "undefined" ? localStorage.getItem("token") : null,
  refreshToken: typeof window !== "undefined" ? localStorage.getItem("refreshToken") : null,
  user: readStoredUser(),
  sessionId: typeof window !== "undefined" ? localStorage.getItem("sessionId") : null,
  authEpoch: 0,

  // `epoch` guards against a logged-out session being resurrected: work that
  // started before a logout (an in-flight /users/me, a token refresh) would
  // otherwise resolve afterwards and write its stale token straight back into
  // localStorage, leaving the user silently signed in. Any caller writing auth
  // it captured BEFORE an await must pass the epoch it read at capture time.
  // A fresh login omits it — it isn't resurrecting anything.
  setAuth: (token, refreshToken, user, epoch) => {
    if (epoch !== undefined && epoch !== get().authEpoch) return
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

  // Most async callers only ever learned a fresher PROFILE (/users/me, a profile
  // PATCH) — they have no business writing tokens. Making them thread token +
  // refreshToken through setAuth meant they wrote back the values their closure
  // captured before the await, clobbering a token the refresh interceptor had
  // rotated in the meantime. This writes `user` and nothing else, so a rotation
  // mid-flight is simply not this call's problem; `epoch` still drops the write
  // if the user logged out while the request was in flight.
  setUser: (user, epoch) => {
    if (epoch !== undefined && epoch !== get().authEpoch) return
    // No session to attach a profile to (logged out, or never logged in).
    if (!get().token) return
    if (typeof window !== "undefined") {
      localStorage.setItem("user", JSON.stringify(user))
    }
    set({ user })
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
    // In-memory UI state keyed to the departing user. Done here rather than in
    // each logout handler so a new logout path can't forget it and leak one
    // user's chat state to the next. Domain stores register via onAuthCleared().
    authClearedListeners.forEach((listener) => listener())
    set({
      token: null,
      refreshToken: null,
      user: null,
      sessionId: null,
      authEpoch: get().authEpoch + 1,
    })
  }
}))
