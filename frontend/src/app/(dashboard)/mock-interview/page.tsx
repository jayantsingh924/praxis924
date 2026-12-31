/*
 * Praxis924 — mock interview page. `?path=<framework id>` preselects one learning path.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import type { Metadata } from "next"
import { InterviewRoom } from "@/domains/learning/components/interview/interview-room"

export const metadata: Metadata = { title: "Mock interview" }

export default async function MockInterviewPage({ searchParams }: { searchParams: Promise<{ path?: string | string[] }> }) {
  const { path } = await searchParams
  return <InterviewRoom pathId={typeof path === "string" ? path : null} />
}
