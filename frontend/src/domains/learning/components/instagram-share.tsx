/*
 * Praxis924 — Instagram carousel share: turns a lesson into downloadable 1080×1080 slides.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useMemo, useRef, useState } from "react"
import { toPng } from "html-to-image"
import { X, Download, Loader2, Instagram, CheckCircle2 } from "lucide-react"
import type { LearnerLesson } from "@/domains/curriculum/api/content-service"

/* Instagram square. 10 slides max per carousel. */
const SLIDE_PX = 1080
const PREVIEW_PX = 248
const SCALE = PREVIEW_PX / SLIDE_PX
const POINTS_PER_SLIDE = 3
const MAX_CONTENT_SLIDES = 8

const LEVEL_LABEL: Record<string, string> = {
  basic: "BASIC",
  intermediate: "INTERMEDIATE",
  advanced: "ADVANCED",
}

/* Strip the common markdown so a line reads cleanly on an image. */
function stripMd(s: string): string {
  return s
    .replace(/`{1,3}([^`]*)`{1,3}/g, "$1")
    .replace(/\*\*([^*]+)\*\*/g, "$1")
    .replace(/\*([^*]+)\*/g, "$1")
    .replace(/_([^_]+)_/g, "$1")
    .replace(/\[([^\]]+)\]\([^)]+\)/g, "$1")
    .replace(/^#+\s*/gm, "")
    .replace(/^\s*[-*+]\s+/, "")
    .replace(/^\s*\d+\.\s+/, "")
    .replace(/\s+/g, " ")
    .trim()
}

function clamp(s: string, max: number): string {
  return s.length > max ? s.slice(0, max - 1).trimEnd() + "…" : s
}

/* Build talking points from the lesson: prefer the Key Principles bullets,
   fall back to sentences from the summary / main explanation. */
function extractPoints(lesson: LearnerLesson): string[] {
  const byType = (t: string) => lesson.sections.find((s) => s.section_type === t)?.content || ""

  const kp = byType("key_principles")
  let points = kp
    .split("\n")
    .map((l) => l.trim())
    .filter((l) => /^([-*+]|\d+\.)\s+/.test(l))
    .map(stripMd)
    .filter(Boolean)

  if (points.length < 2) {
    const text = stripMd(
      [lesson.summary || "", byType("summary"), byType("main_explanation")].join(" ")
    )
    points = text
      .split(/(?<=[.!?])\s+/)
      .map((s) => s.trim())
      .filter((s) => s.length > 35)
  }

  return points.map((p) => clamp(p, 170)).slice(0, POINTS_PER_SLIDE * MAX_CONTENT_SLIDES)
}

type Slide =
  | { kind: "cover" }
  | { kind: "points"; heading: string; points: string[] }
  | { kind: "cta" }

export function InstagramShare({ lesson, onClose }: { lesson: LearnerLesson; onClose: () => void }) {
  const [busy, setBusy] = useState(false)
  const [done, setDone] = useState(false)
  const nodeRefs = useRef<(HTMLDivElement | null)[]>([])

  const slides = useMemo<Slide[]>(() => {
    const points = extractPoints(lesson)
    const chunks: string[][] = []
    for (let i = 0; i < points.length; i += POINTS_PER_SLIDE) {
      chunks.push(points.slice(i, i + POINTS_PER_SLIDE))
    }
    const contentSlides: Slide[] = chunks.map((pts, i) => ({
      kind: "points",
      heading: chunks.length > 1 ? `Key Points ${i + 1}/${chunks.length}` : "Key Points",
      points: pts,
    }))
    return [{ kind: "cover" }, ...contentSlides, { kind: "cta" }]
  }, [lesson])

  const total = slides.length

  const downloadAll = async () => {
    setBusy(true)
    setDone(false)
    try {
      for (let i = 0; i < total; i++) {
        const node = nodeRefs.current[i]
        if (!node) continue
        const dataUrl = await toPng(node, {
          width: SLIDE_PX,
          height: SLIDE_PX,
          pixelRatio: 1,
          cacheBust: true,
          backgroundColor: "#0b1310",
        })
        const a = document.createElement("a")
        a.href = dataUrl
        a.download = `${lesson.slug || "lesson"}-slide-${i + 1}.png`
        a.click()
        // Small gap so the browser accepts back-to-back downloads.
        await new Promise((r) => setTimeout(r, 350))
      }
      setDone(true)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="fixed inset-0 z-[60] flex items-center justify-center p-4 bg-black/70 backdrop-blur-sm">
      <div className="w-full max-w-3xl max-h-[88vh] overflow-y-auto bg-[#0f1714] border border-[#3a4a40]/30 rounded-2xl shadow-2xl">
        {/* Header */}
        <div className="sticky top-0 z-10 flex items-center justify-between gap-3 px-6 py-4 bg-[#0f1714]/95 backdrop-blur-md border-b border-[#3a4a40]/20">
          <div className="flex items-center gap-2">
            <Instagram className="w-5 h-5 text-primary" />
            <h3 className="font-bold text-on-surface">Share as Instagram post</h3>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-[#233029] transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="p-6 space-y-5">
          <p className="text-sm text-on-surface-variant">
            {total} square slides (1080×1080) ready for an Instagram carousel — a cover, key points,
            and a call-to-action. Click below to download them all.
          </p>

          {/* Preview grid */}
          <div className="flex flex-wrap gap-3 justify-center">
            {slides.map((slide, i) => (
              <div
                key={i}
                style={{ width: PREVIEW_PX, height: PREVIEW_PX }}
                className="shrink-0 overflow-hidden rounded-xl border border-[#3a4a40]/30 ring-1 ring-black/20"
              >
                <div style={{ transform: `scale(${SCALE})`, transformOrigin: "top left" }}>
                  <SlideCanvas
                    ref={(el) => {
                      nodeRefs.current[i] = el
                    }}
                    lesson={lesson}
                    slide={slide}
                    index={i}
                    total={total}
                  />
                </div>
              </div>
            ))}
          </div>

          {/* Actions */}
          <div className="flex items-center justify-between gap-3 pt-1">
            <span className="text-xs text-on-surface-variant">
              {done ? (
                <span className="inline-flex items-center gap-1.5 text-emerald-300">
                  <CheckCircle2 className="w-4 h-4" /> Downloaded {total} images
                </span>
              ) : (
                "Tip: in the Instagram app, create a post and select all the images in order."
              )}
            </span>
            <button
              onClick={downloadAll}
              disabled={busy}
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl font-bold text-sm bg-primary-container text-on-primary-container hover:bg-primary disabled:opacity-60 transition-all"
            >
              {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : <Download className="w-4 h-4" />}
              {busy ? "Rendering…" : `Download all (${total})`}
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}

/* A single full-size (1080×1080) slide. Rendered with inline styles so html-to-image
   captures it faithfully regardless of Tailwind/theme variables. */
const SlideCanvas = ({
  ref,
  lesson,
  slide,
  index,
  total,
}: {
  ref: (el: HTMLDivElement | null) => void
  lesson: LearnerLesson
  slide: Slide
  index: number
  total: number
}) => {
  const BG = "linear-gradient(160deg, #0b1310 0%, #112019 55%, #0d1814 100%)"
  const base: React.CSSProperties = {
    width: SLIDE_PX,
    height: SLIDE_PX,
    background: BG,
    color: "#e6f1ec",
    fontFamily: "'Inter', system-ui, -apple-system, 'Segoe UI', sans-serif",
    padding: 84,
    boxSizing: "border-box",
    display: "flex",
    flexDirection: "column",
    position: "relative",
    overflow: "hidden",
  }

  return (
    <div ref={ref} style={base}>
      {/* Decorative glow */}
      <div
        style={{
          position: "absolute",
          top: -180,
          right: -160,
          width: 540,
          height: 540,
          borderRadius: "50%",
          background: "radial-gradient(circle, rgba(16,224,160,0.18) 0%, rgba(16,224,160,0) 70%)",
        }}
      />

      {/* Brand mark */}
      <div style={{ display: "flex", alignItems: "center", gap: 16, zIndex: 1 }}>
        <div
          style={{
            width: 64,
            height: 64,
            borderRadius: 16,
            background: "linear-gradient(135deg, #10e0a0, #10c98c)",
            color: "#06140e",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            fontWeight: 800,
            fontSize: 34,
            letterSpacing: -1,
          }}
        >
          P
        </div>
        <span style={{ fontSize: 30, fontWeight: 800, letterSpacing: -0.5 }}>Praxis924</span>
      </div>

      {/* Body */}
      <div style={{ flex: 1, display: "flex", flexDirection: "column", justifyContent: "center", zIndex: 1 }}>
        {slide.kind === "cover" && <CoverBody lesson={lesson} />}
        {slide.kind === "points" && <PointsBody heading={slide.heading} points={slide.points} />}
        {slide.kind === "cta" && <CtaBody lesson={lesson} />}
      </div>

      {/* Footer: page indicator */}
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", zIndex: 1 }}>
        <span style={{ fontSize: 24, color: "#7c948a" }}>
          {index === 0 ? "Swipe to learn →" : `${index + 1} / ${total}`}
        </span>
        <div style={{ display: "flex", gap: 10 }}>
          {Array.from({ length: total }).map((_, d) => (
            <div
              key={d}
              style={{
                width: d === index ? 36 : 12,
                height: 12,
                borderRadius: 6,
                background: d === index ? "#10e0a0" : "rgba(124,148,138,0.35)",
              }}
            />
          ))}
        </div>
      </div>
    </div>
  )
}

function CoverBody({ lesson }: { lesson: LearnerLesson }) {
  return (
    <div>
      <div style={{ display: "flex", gap: 14, marginBottom: 28 }}>
        <span
          style={{
            fontSize: 22,
            fontWeight: 700,
            letterSpacing: 2,
            color: "#10e0a0",
            background: "rgba(16,224,160,0.12)",
            padding: "10px 20px",
            borderRadius: 10,
          }}
        >
          {LEVEL_LABEL[lesson.level] || lesson.level.toUpperCase()}
        </span>
        {lesson.topic && (
          <span
            style={{
              fontSize: 22,
              fontWeight: 600,
              color: "#9fb3aa",
              background: "rgba(255,255,255,0.04)",
              padding: "10px 20px",
              borderRadius: 10,
            }}
          >
            {clamp(lesson.topic, 28)}
          </span>
        )}
      </div>
      <h1
        style={{
          fontSize: lesson.title.length > 42 ? 76 : 92,
          lineHeight: 1.05,
          fontWeight: 800,
          letterSpacing: -2,
          margin: 0,
          background: "linear-gradient(100deg, #10e0a0, #5eead4, #10c98c)",
          WebkitBackgroundClip: "text",
          backgroundClip: "text",
          color: "transparent",
        }}
      >
        {clamp(lesson.title, 80)}
      </h1>
      {lesson.summary && (
        <p style={{ fontSize: 34, lineHeight: 1.45, color: "#b9cabf", marginTop: 36, marginBottom: 0 }}>
          {clamp(stripMd(lesson.summary), 180)}
        </p>
      )}
    </div>
  )
}

function PointsBody({ heading, points }: { heading: string; points: string[] }) {
  return (
    <div>
      <h2 style={{ fontSize: 52, fontWeight: 800, letterSpacing: -1, margin: "0 0 44px", color: "#10e0a0" }}>
        {heading}
      </h2>
      <div style={{ display: "flex", flexDirection: "column", gap: 32 }}>
        {points.map((p, i) => (
          <div key={i} style={{ display: "flex", gap: 24, alignItems: "flex-start" }}>
            <div
              style={{
                flexShrink: 0,
                width: 52,
                height: 52,
                borderRadius: 14,
                background: "rgba(16,224,160,0.14)",
                color: "#10e0a0",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                fontWeight: 800,
                fontSize: 28,
              }}
            >
              {i + 1}
            </div>
            <p style={{ fontSize: 36, lineHeight: 1.4, margin: 0, color: "#e6f1ec" }}>{p}</p>
          </div>
        ))}
      </div>
    </div>
  )
}

function CtaBody({ lesson }: { lesson: LearnerLesson }) {
  return (
    <div>
      <h2 style={{ fontSize: 80, fontWeight: 800, letterSpacing: -2, lineHeight: 1.08, margin: 0 }}>
        Want the full lesson?
      </h2>
      <p style={{ fontSize: 36, lineHeight: 1.45, color: "#b9cabf", marginTop: 36 }}>
        Read “{clamp(lesson.title, 60)}”, practice interactive exercises, and ask the AI tutor —
        all on <span style={{ color: "#10e0a0", fontWeight: 700 }}>Praxis924</span>.
      </p>
      <div
        style={{
          marginTop: 56,
          display: "inline-block",
          fontSize: 34,
          fontWeight: 800,
          color: "#06140e",
          background: "linear-gradient(135deg, #10e0a0, #10c98c)",
          padding: "22px 44px",
          borderRadius: 18,
        }}
      >
        Start learning today →
      </div>
    </div>
  )
}
