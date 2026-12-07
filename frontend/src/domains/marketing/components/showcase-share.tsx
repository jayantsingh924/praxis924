/*
 * Praxis924 — Showcase Instagram share: turns a feature or architecture chapter
 * into downloadable 1080×1080 carousel slides. Mirrors the lesson carousel
 * (domains/learning/components/instagram-share.tsx) so posts share one visual identity.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect, useMemo, useRef, useState } from "react"
import { createPortal } from "react-dom"
import { toPng } from "html-to-image"
import { X, Download, Loader2, Instagram, CheckCircle2 } from "lucide-react"
import type { ShareItem } from "../data/blog-posts"

/* Instagram square. */
const SLIDE_PX = 1080
const PREVIEW_PX = 248
const SCALE = PREVIEW_PX / SLIDE_PX
const POINTS_PER_SLIDE = 3

function clamp(s: string, max: number): string {
  return s.length > max ? s.slice(0, max - 1).trimEnd() + "…" : s
}

type Slide =
  | { kind: "cover" }
  | { kind: "points"; heading: string; points: string[] }
  | { kind: "cta" }

export function ShowcaseShare({ item, onClose }: { item: ShareItem; onClose: () => void }) {
  const [busy, setBusy] = useState(false)
  const [done, setDone] = useState(false)
  const [mounted, setMounted] = useState(false)
  const nodeRefs = useRef<(HTMLDivElement | null)[]>([])

  // Portal to <body> + lock scroll + close on Escape. The portal is load-bearing:
  // this modal is rendered inside a `transform`ed (.fade-in-up) landing section,
  // which would otherwise become the containing block for `position:fixed`.
  useEffect(() => {
    setMounted(true)
    const prevOverflow = document.body.style.overflow
    document.body.style.overflow = "hidden"
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose()
    }
    window.addEventListener("keydown", onKey)
    return () => {
      document.body.style.overflow = prevOverflow
      window.removeEventListener("keydown", onKey)
    }
  }, [onClose])

  const slides = useMemo<Slide[]>(() => {
    // Prefer the richer, share-specific talking points when a post provides them.
    const source = item.carousel && item.carousel.length > 0 ? item.carousel : item.points
    const points = source.map((p) => clamp(p, 170))
    const chunks: string[][] = []
    for (let i = 0; i < points.length; i += POINTS_PER_SLIDE) {
      chunks.push(points.slice(i, i + POINTS_PER_SLIDE))
    }
    const contentSlides: Slide[] = chunks.map((pts, i) => ({
      kind: "points",
      heading: chunks.length > 1 ? `Highlights ${i + 1}/${chunks.length}` : "Highlights",
      points: pts,
    }))
    return [{ kind: "cover" }, ...contentSlides, { kind: "cta" }]
  }, [item])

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
        a.download = `praxis924-${item.id}-slide-${i + 1}.png`
        a.click()
        // Small gap so the browser accepts back-to-back downloads.
        await new Promise((r) => setTimeout(r, 350))
      }
      setDone(true)
    } finally {
      setBusy(false)
    }
  }

  if (!mounted) return null

  const overlay = (
    <div className="fixed inset-0 z-[60] flex items-center justify-center p-4 bg-black/70 backdrop-blur-sm">
      <div className="w-full max-w-3xl max-h-[88vh] overflow-y-auto bg-[#0f1714] border border-[#3a4a40]/30 rounded-2xl shadow-2xl">
        {/* Header */}
        <div className="sticky top-0 z-10 flex items-center justify-between gap-3 px-6 py-4 bg-[#0f1714]/95 backdrop-blur-md border-b border-[#3a4a40]/20">
          <div className="flex items-center gap-2 min-w-0">
            <Instagram className="w-5 h-5 text-primary flex-shrink-0" />
            <h3 className="font-bold text-on-surface truncate">Share “{item.title}”</h3>
          </div>
          <button
            onClick={onClose}
            aria-label="Close"
            className="p-1.5 rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-[#233029] transition-colors flex-shrink-0"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="p-6 space-y-5">
          <p className="text-sm text-on-surface-variant">
            {total} square slides (1080×1080) ready for an Instagram carousel — a cover, the
            highlights, and a call-to-action. Click below to download them all.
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
                    item={item}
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

  return createPortal(overlay, document.body)
}

/* A single full-size (1080×1080) slide. Inline styles so html-to-image captures
   it faithfully regardless of Tailwind/theme variables. */
const SlideCanvas = ({
  ref,
  item,
  slide,
  index,
  total,
}: {
  ref: (el: HTMLDivElement | null) => void
  item: ShareItem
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
        {slide.kind === "cover" && <CoverBody item={item} />}
        {slide.kind === "points" && <PointsBody heading={slide.heading} points={slide.points} />}
        {slide.kind === "cta" && <CtaBody item={item} />}
      </div>

      {/* Footer: page indicator */}
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", zIndex: 1 }}>
        <span style={{ fontSize: 24, color: "#7c948a" }}>
          {index === 0 ? "Swipe →" : `${index + 1} / ${total}`}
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

function CoverBody({ item }: { item: ShareItem }) {
  return (
    <div>
      <div style={{ display: "flex", gap: 14, marginBottom: 28, flexWrap: "wrap" }}>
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
          {item.badge}
        </span>
        {item.topic && (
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
            {clamp(item.topic, 28)}
          </span>
        )}
      </div>
      <h1
        style={{
          fontSize: item.title.length > 42 ? 76 : 92,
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
        {clamp(item.title, 80)}
      </h1>
      {item.summary && (
        <p style={{ fontSize: 34, lineHeight: 1.45, color: "#b9cabf", marginTop: 36, marginBottom: 0 }}>
          {clamp(item.summary, 200)}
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

function CtaBody({ item }: { item: ShareItem }) {
  return (
    <div>
      <h2 style={{ fontSize: 80, fontWeight: 800, letterSpacing: -2, lineHeight: 1.08, margin: 0 }}>
        {item.kind === "section" ? "Curious how it's built?" : "Want to try it?"}
      </h2>
      <p style={{ fontSize: 36, lineHeight: 1.45, color: "#b9cabf", marginTop: 36 }}>
        {item.cta ||
          `Explore ${clamp(item.title, 48)} and the rest of the platform — free — on `}
        <span style={{ color: "#10e0a0", fontWeight: 700 }}>Praxis924</span>.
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
