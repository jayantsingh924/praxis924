/*
 * Praxis924 — learner search, follow/unfollow, and peer progress API client.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import { apiClient } from "@/shared/api/api-client"

export interface PublicUser {
  id: string
  full_name: string
  avatar_url?: string | null
  target_role?: string | null
  is_following: boolean          // me → them
  follows_me?: boolean           // them → me (both true == can message)
}

export interface FollowCounts {
  followers: number
  following: number
}

export interface ProgressSummary {
  lessons_completed: number
  lessons_total: number
  completion_pct: number
  exercises_attempted: number
  exercises_correct: number
  accuracy_pct: number
  active_days: number
  streak_days: number
}

export interface CourseProgress {
  framework_id: string
  framework_name: string
  technology_name: string
  lessons_completed: number
  lessons_total: number
  completion_pct: number
}

export interface UserProgress {
  user: PublicUser
  overall: ProgressSummary
  courses: CourseProgress[]
}

export interface Achievement {
  key: string
  label: string
  description: string
  icon: string          // maps to an icon in ACHIEVEMENT_ICONS (domains/learning/components/achievement-badge.tsx)
  unlocked: boolean
  unlocked_at?: string | null
}

export interface LeaderboardEntry {
  user: PublicUser
  is_self: boolean
  progress: {
    lessons_completed: number
    lessons_total: number
    completion_pct: number
    streak_days: number
  }
}

export interface FeedItem {
  kind: "lesson_completed" | "challenge_passed"
  user: PublicUser
  lesson_id: string
  lesson_title: string
  at: string
}

export interface PeopleListParams {
  q?: string
  skip?: number
  limit?: number
}

export interface PeopleListResponse {
  items: PublicUser[]
  total: number
}

export const socialService = {
  search: (params: PeopleListParams = {}): Promise<PeopleListResponse> =>
    apiClient.get("/social/search", { params }).then((r) => r.data),
  myCounts: (): Promise<FollowCounts> =>
    apiClient.get("/social/me/counts").then((r) => r.data),
  getProfile: (userId: string): Promise<PublicUser> =>
    apiClient.get(`/social/${userId}`).then((r) => r.data),
  getCounts: (userId: string): Promise<FollowCounts> =>
    apiClient.get(`/social/${userId}/counts`).then((r) => r.data),
  follow: (userId: string): Promise<FollowCounts> =>
    apiClient.post(`/social/${userId}/follow`).then((r) => r.data),
  unfollow: (userId: string): Promise<FollowCounts> =>
    apiClient.delete(`/social/${userId}/follow`).then((r) => r.data),
  removeFollower: (followerId: string): Promise<FollowCounts> =>
    apiClient.delete(`/social/me/followers/${followerId}`).then((r) => r.data),
  listFollowers: (userId: string): Promise<PublicUser[]> =>
    apiClient.get(`/social/${userId}/followers`).then((r) => r.data),
  listFollowing: (userId: string): Promise<PublicUser[]> =>
    apiClient.get(`/social/${userId}/following`).then((r) => r.data),
  getProgress: (userId: string): Promise<UserProgress> =>
    apiClient.get(`/social/${userId}/progress`).then((r) => r.data),
  getAchievements: (userId: string): Promise<Achievement[]> =>
    apiClient.get(`/social/${userId}/achievements`).then((r) => r.data),
  // Caller + everyone they follow, pre-ranked server-side. One request — don't
  // rebuild this from listFollowing + getProgress per user (that was the N+1).
  leaderboard: (): Promise<LeaderboardEntry[]> =>
    apiClient.get("/social/leaderboard").then((r) => r.data),
  feed: (): Promise<FeedItem[]> =>
    apiClient.get("/social/feed").then((r) => r.data),
}
