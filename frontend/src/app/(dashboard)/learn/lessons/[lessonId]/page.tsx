/*
 * Praxis924 — lesson page (server half): metadata, structured data, a real 404, and the
 * lesson text in the initial HTML.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * The text has to be here, not only in the client fetch: robots.txt disallows /api/, so a
 * crawler that runs our JavaScript still cannot load the lesson.
 */
import type { Metadata } from "next"
import { notFound } from "next/navigation"
import { readLesson, readLessonContext } from "@/domains/curriculum/api/content-server"
import { lessonJsonLd, lessonMetadata } from "@/domains/curriculum/lib/learn-seo"
import { JsonLd } from "@/shared/ui/json-ld"
import LessonView from "./lesson-view"

type Props = {
  params: Promise<{ lessonId: string }>
  searchParams: Promise<{ preview?: string }>
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { lessonId } = await params
  const [lesson, ctx] = await Promise.all([readLesson(lessonId), readLessonContext(lessonId)])
  return lesson.data ? lessonMetadata(lesson.data, ctx.data) : {}
}

export default async function LessonPage({ params, searchParams }: Props) {
  const [{ lessonId }, { preview }] = await Promise.all([params, searchParams])
  const [lesson, ctx] = await Promise.all([readLesson(lessonId), readLessonContext(lessonId)])
  if (lesson.missing) notFound()
  return (
    <>
      {lesson.data && <JsonLd data={lessonJsonLd(lesson.data, ctx.data)} />}
      {/* An admin preview must not flash the published text before the draft arrives. */}
      <LessonView initialLesson={preview ? null : lesson.data} initialContext={ctx.data} />
    </>
  )
}
