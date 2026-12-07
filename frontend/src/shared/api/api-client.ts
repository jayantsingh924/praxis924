import axios from "axios"
import { useAuthStore } from "@/shared/session/use-auth-store"

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ||
  (typeof window !== "undefined" && window.location.hostname === "localhost"
    ? "http://localhost:8000/api/v1"
    : "/api/v1")

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
})

// Request Interceptor: Inject JWT token
apiClient.interceptors.request.use(
  (config) => {
    const token = useAuthStore.getState().token
    if (token && config.headers && !config.headers.Authorization) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => Promise.reject(error)
)

// Response Interceptor: Handle Token Expiration
apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config

    // 402 subscription_required → open the app-wide paywall (distinct from a 401
    // login redirect: the learner IS authenticated, they just aren't subscribed).
    // Only fires when the backend enforces it; otherwise no 402 is ever returned.
    if (error.response?.status === 402) {
      const code = error.response?.data?.error?.code
      if (code === "subscription_required") {
        // Lazy import avoids a store/axios import cycle at module load.
        import("@/shared/store/use-paywall-store").then((m) => m.usePaywallStore.getState().show())
      }
      return Promise.reject(error)
    }

    // Catch 401 and avoid loops
    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true
      const refreshToken = useAuthStore.getState().refreshToken
      const epoch = useAuthStore.getState().authEpoch

      if (refreshToken) {
        try {
          // Attempt refresh
          const res = await axios.post(`${API_BASE_URL}/auth/refresh`, {
            refresh_token: refreshToken,
          })
          const newToken = res.data.access_token

          // The user may have logged out while the refresh was in flight —
          // `epoch` makes setAuth drop the write instead of signing them back
          // in, and the retry below must not go out with the revived token.
          if (useAuthStore.getState().authEpoch !== epoch) {
            return Promise.reject(error)
          }

          // Save and retry
          useAuthStore.getState().setAuth(
            newToken,
            res.data.refresh_token || refreshToken,
            useAuthStore.getState().user,
            epoch
          )

          originalRequest.headers.Authorization = `Bearer ${newToken}`
          return apiClient(originalRequest)
        } catch (refreshError) {
          // Refresh failed — session is truly expired. Clear and redirect only
          // if the user was previously logged in (had a token). Guests (no token)
          // are never redirected; the calling page handles the 401 gracefully.
          useAuthStore.getState().clearAuth()
          if (typeof window !== "undefined") {
            window.location.href = "/login"
          }
        }
      }
      // No refresh token = guest user. Don't redirect — let the page handle it.
    }
    return Promise.reject(error)
  }
)
