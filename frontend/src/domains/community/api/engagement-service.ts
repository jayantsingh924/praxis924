/*
 * Praxis924 — lesson engagement API client: notes, like/bookmark, content issue reports.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import { apiClient } from "@/shared/api/api-client"
import type { ContentSummary } from "@/domains/curriculum/types"

export interface LessonNote {
  id: string
  content_id: string
  section_id?: string | null
  content: string
  created_at: string
  updated_at: string
}

export interface LessonNoteWithLesson extends LessonNote {
  lesson_title: string
  section_label?: string | null
}

export interface LessonEngagementState {
  liked: boolean
  bookmarked: boolean
  like_count: number
}

export type IssueReportReason = "incorrect" | "outdated" | "unclear" | "other"
export type IssueReportStatus = "open" | "resolved" | "dismissed"

export interface ContentIssueReport {
  id: string
  content_id: string
  section_id?: string | null
  reason: IssueReportReason
  note?: string | null
  status: IssueReportStatus
  created_at: string
}

export const engagementService = {
  // Notes
  createNote: (lessonId: string, content: string, sectionId?: string): Promise<LessonNote> =>
    apiClient
      .post(`/engagement/lessons/${lessonId}/notes`, { content, section_id: sectionId })
      .then((r) => r.data),
  listLessonNotes: (lessonId: string): Promise<LessonNote[]> =>
    apiClient.get(`/engagement/lessons/${lessonId}/notes`).then((r) => r.data),
  listMyNotes: (): Promise<LessonNoteWithLesson[]> =>
    apiClient.get("/engagement/notes").then((r) => r.data),
  updateNote: (noteId: string, content: string): Promise<LessonNote> =>
    apiClient.patch(`/engagement/notes/${noteId}`, { content }).then((r) => r.data),
  deleteNote: (noteId: string): Promise<void> =>
    apiClient.delete(`/engagement/notes/${noteId}`).then(() => undefined),

  // Like / bookmark
  getEngagementState: (lessonId: string): Promise<LessonEngagementState> =>
    apiClient.get(`/engagement/lessons/${lessonId}/state`).then((r) => r.data),
  toggleLike: (lessonId: string): Promise<{ liked: boolean; like_count: number }> =>
    apiClient.post(`/engagement/lessons/${lessonId}/like`).then((r) => r.data),
  toggleBookmark: (lessonId: string): Promise<{ bookmarked: boolean }> =>
    apiClient.post(`/engagement/lessons/${lessonId}/bookmark`).then((r) => r.data),
  listSavedLessons: (): Promise<ContentSummary[]> =>
    apiClient.get("/engagement/lessons/saved").then((r) => r.data),

  // Content issue reports
  reportIssue: (
    lessonId: string,
    reason: IssueReportReason,
    note?: string,
    sectionId?: string
  ): Promise<ContentIssueReport> =>
    apiClient
      .post(`/engagement/lessons/${lessonId}/report-issue`, { reason, note, section_id: sectionId })
      .then((r) => r.data),
}
