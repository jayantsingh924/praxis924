/*
 * Praxis924 — like + bookmark controls for the lesson viewer's sticky action bar.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect, useState } from "react"
import { Heart, Bookmark } from "lucide-react"
import { engagementService } from "../services/engagement-service"

export function LessonEngagementBar({ lessonId }: { lessonId: string }) {
  const [liked, setLiked] = useState(false)
  const [bookmarked, setBookmarked] = useState(false)
  const [likeCount, setLikeCount] = useState(0)

  useEffect(() => {
    let active = true
    engagementService
      .getEngagementState(lessonId)
      .then((s) => {
        if (!active) return
        setLiked(s.liked)
        setBookmarked(s.bookmarked)
        setLikeCount(s.like_count)
      })
      .catch(() => { /* non-critical — controls just start unset */ })
    return () => { active = false }
  }, [lessonId])

  const onLike = async () => {
    const prevLiked = liked
    const prevCount = likeCount
    setLiked(!prevLiked)
    setLikeCount(prevLiked ? prevCount - 1 : prevCount + 1)
    try {
      const res = await engagementService.toggleLike(lessonId)
      setLiked(res.liked)
      setLikeCount(res.like_count)
    } catch {
      setLiked(prevLiked)
      setLikeCount(prevCount)
    }
  }

  const onBookmark = async () => {
    const prev = bookmarked
    setBookmarked(!prev)
    try {
      const res = await engagementService.toggleBookmark(lessonId)
      setBookmarked(res.bookmarked)
    } catch {
      setBookmarked(prev)
    }
  }

  return (
    <>
      {/* 44px tap targets on touch screens (h-11/w-11 below md); compact 32px on desktop. */}
      <button
        onClick={onLike}
        title={liked ? "Unlike" : "Like this lesson"}
        className={`inline-flex items-center justify-center gap-1.5 h-11 min-w-11 md:h-8 md:min-w-0 px-2.5 rounded-lg text-xs transition-colors ${
          liked ? "text-rose-300 bg-rose-500/10" : "text-on-surface-variant hover:text-on-surface hover:bg-[#233029]"
        }`}
      >
        <Heart className={`w-4 h-4 ${liked ? "fill-current" : ""}`} />
        {likeCount > 0 && <span className="font-medium">{likeCount}</span>}
      </button>
      <button
        onClick={onBookmark}
        title={bookmarked ? "Remove from saved" : "Save for later"}
        className={`inline-flex items-center justify-center w-11 h-11 md:w-8 md:h-8 rounded-lg transition-colors ${
          bookmarked ? "text-primary bg-primary/10" : "text-on-surface-variant hover:text-on-surface hover:bg-[#233029]"
        }`}
      >
        <Bookmark className={`w-4 h-4 ${bookmarked ? "fill-current" : ""}`} />
      </button>
    </>
  )
}
