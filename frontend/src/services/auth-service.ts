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
  },

  async uploadAvatar(file: File) {
    const form = new FormData()
    form.append("file", file)
    const response = await apiClient.post("/users/me/avatar", form, {
      headers: { "Content-Type": "multipart/form-data" },
    })
    return response.data
  },

  async requestEmailVerification() {
    const response = await apiClient.post("/users/me/email/verify/request")
    return response.data
  },

  async confirmEmailVerification(token: string) {
    const response = await apiClient.post("/users/me/email/verify/confirm", { token })
    return response.data
  },

  async forgotPassword(email: string) {
    const response = await apiClient.post("/auth/forgot-password", { email })
    return response.data
  },

  async resetPassword(token: string, password: string) {
    const response = await apiClient.post("/auth/reset-password", { token, password })
    return response.data
  },

  async changePassword(currentPassword: string, newPassword: string) {
    const response = await apiClient.post("/users/me/password", {
      current_password: currentPassword,
      new_password: newPassword,
    })
    return response.data
  },

  async verifyCurrentPassword(currentPassword: string): Promise<{ valid: boolean }> {
    const response = await apiClient.post("/users/me/password/verify-current", {
      current_password: currentPassword,
    })
    return response.data
  },
}
