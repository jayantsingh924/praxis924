import { apiClient } from "./api-client"

export const chatService = {
  async createSession(role: string) {
    const response = await apiClient.post("/chat/sessions", { role })
    return response.data
  },

  async listSessions() {
    const response = await apiClient.get("/chat/sessions")
    return response.data
  },

  async getSession(sessionId: string) {
    const response = await apiClient.get(`/chat/sessions/${sessionId}`)
    return response.data
  },

  async sendMessage(sessionId: string, content: string) {
    const response = await apiClient.post(`/chat/sessions/${sessionId}/message`, { content })
    return response.data
  },

  async deleteSession(sessionId: string) {
    await apiClient.delete(`/chat/sessions/${sessionId}`)
  }
}
