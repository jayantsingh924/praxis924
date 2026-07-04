import { apiClient } from "./api-client"

export const authService = {
  async register(payload: any) {
    const response = await apiClient.post("/auth/register", payload)
    return response.data
  },

  async login(payload: any) {
    const response = await apiClient.post("/auth/token", payload)
    return response.data
  },

  async getProfile() {
    const response = await apiClient.get("/users/me")
    return response.data
  },

  async updateProfile(payload: any) {
    const response = await apiClient.patch("/users/me", payload)
    return response.data
  }
}
