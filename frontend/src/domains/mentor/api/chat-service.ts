import { apiClient } from "@/shared/api/api-client"

export interface ChatMessageOut {
  id: string
  sender: string
  content: string
  created_at: string
  style_used?: string | null
  grounding_source?: string | null
  exercise_attempt_id?: string | null
}

export interface ChatSessionOut {
  id: string
  role: string
  created_at: string
  technology_id?: string | null
  framework_id?: string | null
  lesson_id?: string | null
  messages: ChatMessageOut[]
}

export const chatService = {
  async createSession(role: string, curriculumScope?: { lesson_id?: string; framework_id?: string; technology_id?: string }) {
    const response = await apiClient.post("/chat/sessions", { role, ...curriculumScope })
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

  async sendMessage(sessionId: string, content: string, exerciseAttemptId?: string) {
    const response = await apiClient.post(`/chat/sessions/${sessionId}/message`, {
      content, ...(exerciseAttemptId ? { exercise_attempt_id: exerciseAttemptId } : {}),
    })
    return response.data
  },

  async deleteSession(sessionId: string) {
    await apiClient.delete(`/chat/sessions/${sessionId}`)
  },

  /** GDPR self-service: every Lucy chat_sessions/chat_messages/chat_audit_log
   * row owned by the caller, as a plain JSON object (caller decides how to
   * present/download it — see triggerJsonDownload in the chat page). */
  async exportLucyData(): Promise<Record<string, unknown>> {
    const response = await apiClient.get("/chat/me/export")
    return response.data
  },

  /** GDPR self-service: permanently deletes all of the caller's own Lucy data. */
  async deleteLucyData(): Promise<void> {
    await apiClient.delete("/chat/me/data")
  },
}
