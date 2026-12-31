/*
 * Praxis924 — /learn (server half): the technology list is in the HTML, not fetched later.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import { connection } from "next/server"
import { readTechnologies } from "@/domains/curriculum/api/content-server"
import { learnMetadata } from "@/domains/curriculum/lib/learn-seo"
import LearnHome from "./learn-home"

export const metadata = learnMetadata(
  "Free programming lessons with practice",
  "Learn Python, FastAPI, JavaScript, React, .NET and more with free, structured lessons, quizzes and coding practice, from basics to advanced.",
  "/learn",
)

export default async function LearnPage() {
  // Without this the page is prerendered at build time, where the API is unreachable,
  // and an empty list is baked in (the same trap as the sitemap).
  await connection()
  const { data } = await readTechnologies()
  return <LearnHome initialItems={data} />
}
