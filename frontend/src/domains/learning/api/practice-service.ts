/*
 * Praxis924 — Topic Practice discovery API client (Practice Engine V2, slice 1).
 * Read-only. Response shapes are a frozen additive-only contract (see backend tests).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import { apiClient } from "@/shared/api/api-client"

export type ReasonCode =
  | "NO_EVIDENCE"
  | "BUILDING_EVIDENCE"
  | "WEAK_SKILL"
  | "NO_CHALLENGE_EVIDENCE"
  | "DECAY_REVIEW"
  | "ON_TRACK"

export interface PracticeSkill {
  skill_id: string
  slug: string
  name: string
  description: string
  state: "unknown" | "weak" | "developing" | "strong"
  rung: "silent" | "soft" | "firm" | "mastery"
  provisional: boolean
  attempts: number
  eligible_challenges: number
  solved_challenges: number
  reason_codes: ReasonCode[]
}

export interface PracticeSkillsIndex {
  policy_version: string
  generated_at: string
  skills: PracticeSkill[]
}

export interface PracticeChallenge {
  challenge_id: string
  title: string
  difficulty: string
  lesson_id: string
  lesson_title: string
  solved: boolean
  attempts: number
}

export interface PracticeTopic {
  policy_version: string
  generated_at: string
  skill: PracticeSkill
  challenges: PracticeChallenge[]
}

export const practiceService = {
  async skillsIndex(): Promise<PracticeSkillsIndex> {
    const { data } = await apiClient.get<PracticeSkillsIndex>("/practice/skills")
    return data
  },
  async topic(skillId: string): Promise<PracticeTopic> {
    const { data } = await apiClient.get<PracticeTopic>(`/practice/skills/${skillId}`)
    return data
  },
}
