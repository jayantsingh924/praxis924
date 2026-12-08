import { apiClient } from "@/shared/api/api-client"

export interface InterviewMessage {
  role: "assistant" | "user"
  content: string
}

export interface InterviewSession {
  id: string
  goal_id: string | null
  subject: string
  focus_skill: string | null
  level: string
  status: "in_progress" | "completed" | "abandoned"
  total_questions: number
  answered_questions: number
  history: InterviewMessage[]
  score: number | null
  feedback: string | null
  created_at: string
  completed_at: string | null
}

export interface InterviewTurn {
  session: InterviewSession
  done: boolean
  question: string | null
  score: number | null
  feedback: string | null
}

export const interviewService = {
  async start(): Promise<InterviewTurn> {
    const { data } = await apiClient.post<InterviewTurn>("/interview/sessions", {})
    return data
  },
  async answer(sessionId: string, answer: string): Promise<InterviewTurn> {
    const { data } = await apiClient.post<InterviewTurn>(`/interview/sessions/${sessionId}/answers`, { answer })
    return data
  },
  async list(): Promise<InterviewSession[]> {
    const { data } = await apiClient.get<InterviewSession[]>("/interview/sessions")
    return data
  },
  async get(sessionId: string): Promise<InterviewSession> {
    const { data } = await apiClient.get<InterviewSession>(`/interview/sessions/${sessionId}`)
    return data
  },
}
