/*
 * Praxis924 — the social link preview card (also reused as the Twitter image).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Rendered by next/og at request time rather than shipped as a PNG, so the card
 * can't drift out of sync with the brand tokens the way a hand-exported image does.
 * Kept to plain flexbox + system fonts on purpose: Satori (next/og's renderer)
 * supports only a subset of CSS — no Tailwind classes, no grid, no external fonts
 * without loading the bytes ourselves.
 */
import { ImageResponse } from "next/og"
import { SITE_NAME, SITE_TAGLINE } from "@/shared/lib/site"
import { BRAND_MARK_PATH, BRAND_MARK_VIEWBOX } from "@/shared/ui/brand-mark"

export const alt = `${SITE_NAME} — ${SITE_TAGLINE}`
export const size = { width: 1200, height: 630 }
export const contentType = "image/png"

const BG = "#0f1714"
const PRIMARY = "#10e0a0"
const TEXT = "#eaf2ed"
const MUTED = "#9db3a8"

export default async function OpengraphImage() {
  return new ImageResponse(
    (
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          background: BG,
          padding: "72px",
          // Satori has no blur filter, so the hero's ambient glow is approximated
          // with a radial gradient — same read at thumbnail size.
          backgroundImage: `radial-gradient(circle at 85% 15%, rgba(16,224,160,0.18) 0%, rgba(15,23,20,0) 45%)`,
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 20 }}>
          <div
            style={{
              width: 64,
              height: 64,
              borderRadius: 16,
              background: PRIMARY,
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
            }}
          >
            <svg width={29} height={40} viewBox={BRAND_MARK_VIEWBOX}>
              <path fill="#04261b" fillRule="evenodd" d={BRAND_MARK_PATH} />
            </svg>
          </div>
          <div style={{ display: "flex", fontSize: 40, fontWeight: 700, color: TEXT }}>
            Praxis<span style={{ color: PRIMARY }}>924</span>
          </div>
        </div>

        <div style={{ display: "flex", flexDirection: "column" }}>
          <div
            style={{
              fontSize: 68,
              fontWeight: 700,
              color: TEXT,
              lineHeight: 1.1,
              letterSpacing: "-0.03em",
              maxWidth: 940,
            }}
          >
            The AI-powered skill-practice learning platform.
          </div>
          <div style={{ fontSize: 30, color: MUTED, marginTop: 28, maxWidth: 880, lineHeight: 1.4 }}>
            AI-generated curriculum. A tutor that knows your lesson. Mock interviews scored like real debriefs.
          </div>
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
          <div style={{ width: 10, height: 10, borderRadius: 5, background: PRIMARY }} />
          <div style={{ fontSize: 22, color: MUTED, letterSpacing: "0.12em", textTransform: "uppercase" }}>
            Free while we build it
          </div>
        </div>
      </div>
    ),
    size,
  )
}
