/*
 * Praxis924 — lesson discussion thread API client (comments, replies, reports).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import { apiClient } from "@/shared/api/api-client"

export interface CommentAuthor {
  id: string
  full_name?: string | null
  avatar_url?: string | null
}

export interface DiscussionComment {
  id: string
  content_id: string
  parent_id?: string | null
  content: string
  created_at: string
  author: CommentAuthor
  replies: DiscussionComment[]
}

export const discussionService = {
  listComments: (lessonId: string): Promise<DiscussionComment[]> =>
    apiClient.get(`/engagement/lessons/${lessonId}/comments`).then((r) => r.data),
  postComment: (lessonId: string, content: string, parentId?: string): Promise<DiscussionComment> =>
    apiClient
      .post(`/engagement/lessons/${lessonId}/comments`, { content, parent_id: parentId })
      .then((r) => r.data),
  reportComment: (commentId: string, reason: string): Promise<void> =>
    apiClient.post(`/engagement/comments/${commentId}/report`, { reason }).then(() => undefined),
}
