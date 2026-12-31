/*
 * Praxis924 — old address of a path's mock interview; there is one interview page now.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import { redirect } from "next/navigation"

export default async function PathInterviewPage({ params }: { params: Promise<{ fwId: string }> }) {
  redirect(`/mock-interview?path=${encodeURIComponent((await params).fwId)}`)
}
