/*
 * Praxis924 — learner Browse (server half): metadata, a real 404, and the first paint.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import type { Metadata } from "next"
import { notFound } from "next/navigation"
import { readBrowse } from "@/domains/curriculum/api/content-server"
import { browseMetadata } from "@/domains/curriculum/lib/learn-seo"
import BrowseView from "./browse-view"

type Props = { params: Promise<{ techSlug: string; slugPath?: string[] }> }

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { techSlug, slugPath = [] } = await params
  const { data } = await readBrowse(techSlug, slugPath.join("/"))
  return data ? browseMetadata(data, `/learn/${[techSlug, ...slugPath].join("/")}`) : {}
}

export default async function BrowsePage({ params }: Props) {
  const { techSlug, slugPath = [] } = await params
  const joined = slugPath.join("/")
  const { data, missing } = await readBrowse(techSlug, joined)
  if (missing) notFound()
  return <BrowseView techSlug={techSlug} joined={joined} initialView={data} />
}
