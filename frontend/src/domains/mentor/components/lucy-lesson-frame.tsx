/*
 * Praxis924 — Lucy on the lesson surface (Lucy Everywhere S2, ADR 0023).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Intro (S2-6: past → current → next milestone) and outro (S2-7: explained choices).
 * Presence-card discipline: silent-absent on any fetch failure — the lesson never
 * degrades because Lucy couldn't load. All copy from lib/lucy-voice (Article VI.4).
 */
"use client"

import { useEffect, useState } from "react"
import Link from "next/link"
import { ArrowRight, BookOpen, Dumbbell, Target } from "lucide-react"

import { mentorService, LessonContext } from "../api/mentor-service"
import { isPrimary } from "@/domains/learning/api/journey-service"
import type { NextAction } from "@/domains/learning/api/journey-service"
import { useAuthStore } from "@/shared/session/use-auth-store"
import { LucyExpression } from "./lucy-expression"
import { expressionFor } from "../lib/lucy-presence-map"
import {
  lessonIntroPast, lessonIntroCurrent, lessonIntroFuture, LESSON_OUTRO, EVIDENCE_STRIP, MENTOR_LOOP,
} from "../lib/lucy-voice"

export function useLessonContext(lessonId: string, refreshKey = 0): LessonContext | null {
  const token = useAuthStore((s) => s.token)
  const [ctx, setCtx] = useState<LessonContext | null>(null)
  useEffect(() => {
    if (!token || !lessonId) { setCtx(null); return }
    let cancelled = false
    mentorService.lessonContext(lessonId)
      .then((c) => { if (!cancelled) setCtx(c) })
      .catch(() => { /* silent-absent: Lucy never breaks the lesson (S2-5) */ })
    return () => { cancelled = true }
    // refreshKey: bumped after a checkpoint answer, so the outro's evidence strip
    // MOVES in response to what the learner just did — the Mentor Loop's
    // "evidence updated" beat, real, not simulated.
  }, [token, lessonId, refreshKey])
  return ctx
}

export function LucyLessonIntro({
  ctx, prevTitle, prevCompleted, nextTitle,
}: {
  ctx: LessonContext | null
  prevTitle: string | null
  prevCompleted: boolean
  nextTitle: string | null
}) {
  if (!ctx) return null
  const past = lessonIntroPast(prevTitle, prevCompleted)
  return (
    <section className="rounded-2xl border border-primary/20 bg-gradient-to-br from-[#18221d] to-[#132a22] p-3 sm:p-4 animate-rise">
      <div className="flex items-start gap-3">
        {/* D15 (owner ruling, Option 1): the card was too DENSE, not too big. Her size is
            unchanged and is now cited as the ROLE it means — `md` = "accompanying presence"
            (rule A4: design tokens represent meaning, not appearance). The old `size={88}`
            was an invented pixel value, exactly what the named vocabulary exists to prevent.
            Rejected on the owner's instruction: a new size role between sm and md, and
            dropping any evidence line. */}
        <LucyExpression expression={expressionFor("lesson_intro")} size="md" className="shrink-0 -mt-1" />
        <div className="min-w-0 space-y-1">
          {/* Her FACE is the identity (Face Ruling) — the literal word "Lucy" beside it was
              chrome saying what the portrait already says, so it goes and the mission framing
              becomes the kicker. Three evidence registers (past · present · next) all stay:
              they are Mentor OS output, and removing one is a product decision, not polish. */}
          <p className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant/70">
            {MENTOR_LOOP.missionTag}
          </p>
          {past && <p className="text-sm text-on-surface-variant">{past}</p>}
          <p className="text-sm text-on-surface">{lessonIntroCurrent(ctx.skills)}</p>
          <p className="text-xs text-on-surface-variant">{lessonIntroFuture(nextTitle)}</p>
        </div>
      </div>
    </section>
  )
}

export function LucyLessonOutro({
  ctx, lessonId, nextLesson, action,
}: {
  ctx: LessonContext | null
  lessonId: string
  nextLesson: { id: string; title: string } | null
  /** The Journey Authority's act. The outro RANKS its options by it; it does not
   *  choose them — the options are still earned by evidence (S2-7). Before this, all
   *  three rendered at identical weight, so "what now?" was answered by whichever the
   *  learner's eye landed on first. */
  action?: NextAction | null
}) {
  if (!ctx) return null
  // S2-7: options are earned by evidence, never padded.
  const weakSkill = ctx.skills.find(
    (s) => s.reason_codes.includes("WEAK_SKILL") || s.reason_codes.includes("DECAY_REVIEW"),
  )
  const hasAny = Boolean(ctx.challenge || nextLesson || weakSkill)
  return (
    <section className="rounded-2xl border border-primary/20 bg-gradient-to-br from-[#18221d] to-[#132a22] p-4 sm:p-5 animate-rise">
      <div className="flex items-start gap-3.5">
        {/* after_exercise (encouraging, steady) — NOT celebration: finishing the
            reading is an act completed, not demonstrated capability (C-1). */}
        <LucyExpression expression={expressionFor("after_exercise")} size={88} className="shrink-0 -mt-1" />
        <div className="min-w-0 flex-1 space-y-2.5 pt-1">
          <div className="flex items-center gap-2">
            <span className="font-bold text-on-surface text-sm">Lucy</span>
            <span className="text-xs text-on-surface-variant">lesson complete</span>
          </div>
          {/* Lesson v2, the missing "I am getting better" beat: the learner model's
              per-skill states, verbatim. No XP, no coins — evidence readings. States
              come from Mentor OS (practice-service vocabulary); a lesson with no
              tracked skills simply shows nothing (honest absence). */}
          {ctx.skills.length > 0 && (
            <div className="rounded-xl bg-[#101b16]/70 border border-primary/10 px-3 py-2.5">
              <p className="text-[10px] uppercase tracking-wider font-bold text-on-surface-variant/70 mb-1.5">
                {EVIDENCE_STRIP.heading}
              </p>
              <div className="flex flex-wrap gap-x-4 gap-y-1">
                {ctx.skills.map((s) => (
                  <span key={s.skill_id} className="text-xs">
                    <span className="font-semibold text-on-surface">{s.name}</span>{" "}
                    <span className={
                      s.state === "strong" ? "text-emerald-300"
                      : s.state === "developing" ? "text-primary"
                      : s.state === "weak" ? "text-amber-300"
                      : "text-on-surface-variant"
                    }>
                      — {EVIDENCE_STRIP.state[s.state] ?? s.state}
                      {s.provisional ? " (provisional)" : ""}
                    </span>
                  </span>
                ))}
              </div>
            </div>
          )}
          <p className="text-sm text-on-surface">{hasAny ? LESSON_OUTRO.heading : LESSON_OUTRO.fallback}</p>
          <div className="space-y-2">
            {ctx.challenge && (
              <Link href={`/practice/${lessonId}?challenge=${ctx.challenge.challenge_id}`}
                className={`flex items-center gap-2.5 text-sm rounded-xl border px-3 py-2.5 transition-colors ${
                  isPrimary(action, "continue_practice")
                    ? "border-primary/40 bg-primary/10 hover:bg-primary/15 ring-1 ring-primary/20"
                    : "border-outline-variant hover:border-primary/40"}`}>
                <Dumbbell className="w-4 h-4 text-primary shrink-0" />
                <span className="text-on-surface-variant min-w-0">{LESSON_OUTRO.challenge(ctx.challenge.title)}</span>
                <ArrowRight className="w-4 h-4 text-on-surface-variant/60 shrink-0 ml-auto" />
              </Link>
            )}
            {nextLesson && (
              <Link href={`/learn/lessons/${nextLesson.id}`}
                className={`flex items-center gap-2.5 text-sm rounded-xl border px-3 py-2.5 transition-colors ${
                  isPrimary(action, "next_lesson")
                    ? "border-primary/40 bg-primary/10 hover:bg-primary/15 ring-1 ring-primary/20"
                    : "border-outline-variant hover:border-primary/40"}`}>
                <BookOpen className="w-4 h-4 text-primary shrink-0" />
                <span className="text-on-surface-variant min-w-0">{LESSON_OUTRO.nextLesson(nextLesson.title)}</span>
                <ArrowRight className="w-4 h-4 text-on-surface-variant/60 shrink-0 ml-auto" />
              </Link>
            )}
            {weakSkill && (
              <Link href={`/practice/topics/${weakSkill.skill_id}`}
                className="flex items-center gap-2.5 text-sm rounded-xl border border-outline-variant hover:border-primary/40 px-3 py-2.5 transition-colors">
                <Target className="w-4 h-4 text-primary shrink-0" />
                <span className="text-on-surface-variant min-w-0">{LESSON_OUTRO.reviewWeak(weakSkill.name)}</span>
                <ArrowRight className="w-4 h-4 text-on-surface-variant/60 shrink-0 ml-auto" />
              </Link>
            )}
          </div>
        </div>
      </div>
    </section>
  )
}
