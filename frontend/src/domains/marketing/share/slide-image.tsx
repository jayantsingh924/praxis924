/*
 * Praxis924 — draws journal slides and link-preview cards as PNGs with next/og.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Rendered on the server at build time, not in the visitor's browser. The previous version
 * screenshotted DOM nodes with html-to-image, which could not load the brand font (it is a
 * cross-origin stylesheet, and production CSP blocks fetching it), so posts came out in a
 * fallback font and differed between browsers.
 *
 * Satori supports flexbox only: every element with more than one child needs display:flex,
 * and there is no grid. Fonts and images are read from ./assets.
 */
import { readFile } from "node:fs/promises"
import path from "node:path"
import type { CSSProperties, ReactNode } from "react"
import { ImageResponse } from "next/og"
import type { BlogPost, LucyPose } from "../blog/types"
import { carouselSlides, PUBLIC_HOST, SLIDE_SIZE, type CarouselSlide } from "./carousel"

const C = {
  bg: "#0f1714", card: "#18221d", line: "#2c3a32", text: "#eaf2ed", muted: "#aab8ae",
  primary: "#10e0a0", ink: "#04261b", amber: "#ffb783",
}
const MONO = "JetBrains Mono"
const PAD = 84

const ASSETS = path.join(process.cwd(), "src/domains/marketing/share/assets")

async function dataUri(file: string): Promise<string> {
  return `data:image/png;base64,${(await readFile(file)).toString("base64")}`
}

function loadFonts() {
  const font = async (file: string, name: string, weight: 400 | 500 | 600 | 800) => ({
    name, weight, style: "normal" as const, data: await readFile(path.join(ASSETS, file)),
  })
  return Promise.all([
    font("Geist-400.ttf", "Geist", 400),
    font("Geist-600.ttf", "Geist", 600),
    font("Geist-800.ttf", "Geist", 800),
    font("JetBrainsMono-500.ttf", MONO, 500),
  ])
}

const lucyImage = (pose: LucyPose) => dataUri(path.join(ASSETS, `lucy-${pose}.png`))
const brandIcon = () => dataUri(path.join(process.cwd(), "public/icon-192.png"))

const col: CSSProperties = { display: "flex", flexDirection: "column" }

function Img({ src, height }: { src: string; height: number }) {
  // eslint-disable-next-line @next/next/no-img-element, jsx-a11y/alt-text -- Satori, not the DOM
  return <img src={src} height={height} />
}

/** Lucy wears black on a near-black page: the green light behind her is what separates the two. */
function Lucy({ src, height }: { src: string; height: number }) {
  return (
    <div
      style={{
        display: "flex", position: "absolute", right: 0, bottom: 0, paddingRight: 60, paddingLeft: 140, paddingTop: 140,
        backgroundImage: "radial-gradient(circle at 55% 60%, rgba(16,224,160,0.34) 0%, rgba(16,224,160,0) 62%)",
      }}
    >
      <Img src={src} height={height} />
    </div>
  )
}

function Brand({ icon, dark = false }: { icon: string; dark?: boolean }) {
  return (
    <div style={{ display: "flex", alignItems: "center", gap: 18, fontSize: 36, fontWeight: 800, letterSpacing: -1 }}>
      <Img src={icon} height={60} />
      <div style={{ display: "flex" }}>
        Praxis<span style={{ color: dark ? C.ink : C.primary, marginLeft: -6 }}>924</span>
      </div>
    </div>
  )
}

function Title({ children, size = 72 }: { children: string; size?: number }) {
  return (
    <div style={{ display: "flex", fontSize: size, fontWeight: 800, lineHeight: 1.1, letterSpacing: -size * 0.03 }}>
      {children}
    </div>
  )
}

function Body({ children, size = 40 }: { children: string; size?: number }) {
  return <div style={{ display: "flex", fontSize: size, lineHeight: 1.42, color: C.muted }}>{children}</div>
}

function Points({ label, points, good }: { label: string; points: string[]; good: boolean }) {
  return (
    <div
      style={{
        ...col, gap: 24, padding: "38px 42px", borderRadius: 32,
        background: good ? "#10352a" : C.card, border: `2px solid ${good ? "#1c6b52" : C.line}`,
      }}
    >
      <div style={{ display: "flex", fontSize: 34, fontWeight: 600, color: good ? C.primary : C.amber }}>{label}</div>
      {points.map((p) => (
        <div key={p} style={{ display: "flex", gap: 22 }}>
          <div
            style={{
              display: "flex", width: 14, height: 14, borderRadius: 7, marginTop: 18, flexShrink: 0,
              background: good ? C.primary : C.amber,
            }}
          />
          <div style={{ display: "flex", flex: 1, fontSize: 38, lineHeight: 1.32 }}>{p}</div>
        </div>
      ))}
    </div>
  )
}

function Middle({ slide }: { slide: Exclude<CarouselSlide, { kind: "cover" | "takeaway" | "end" }> }) {
  switch (slide.kind) {
    case "statement":
      return (
        <div style={{ ...col, gap: 40 }}>
          <div style={{ display: "flex", fontSize: 36, fontWeight: 600, color: C.primary }}>{slide.label}</div>
          <Title size={slide.title.length > 58 ? 76 : 90}>{slide.title}</Title>
          <Body size={44}>{slide.body}</Body>
        </div>
      )
    case "steps":
      return (
        <div style={{ ...col, gap: 56 }}>
          <Title>{slide.title}</Title>
          <div style={{ ...col, gap: 48 }}>
            {slide.steps.map((s, i) => (
              <div key={s.title} style={{ display: "flex", gap: 34 }}>
                <div
                  style={{
                    display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0,
                    width: 80, height: 80, borderRadius: 24, background: C.primary, color: C.ink,
                    fontSize: 42, fontWeight: 800,
                  }}
                >
                  {i + 1}
                </div>
                <div style={{ ...col, flex: 1, gap: 10 }}>
                  <div style={{ display: "flex", fontSize: 46, fontWeight: 600, lineHeight: 1.2 }}>{s.title}</div>
                  <Body size={38}>{s.body}</Body>
                </div>
              </div>
            ))}
          </div>
        </div>
      )
    case "flow":
      return (
        <div style={{ ...col, gap: 50 }}>
          <Title>{slide.title}</Title>
          <div style={col}>
            {slide.nodes.map((n, i) => {
              const last = i === slide.nodes.length - 1
              return (
                <div key={n.title} style={{ ...col, alignItems: "center" }}>
                  <div
                    style={{
                      ...col, width: "100%", gap: 6, padding: "28px 40px", borderRadius: 28,
                      background: last ? C.primary : C.card, color: last ? C.ink : C.text,
                      border: `2px solid ${last ? C.primary : C.line}`,
                    }}
                  >
                    <div style={{ display: "flex", fontSize: 43, fontWeight: 600, lineHeight: 1.2 }}>{n.title}</div>
                    <div style={{ display: "flex", fontSize: 34, color: last ? "#0b4a36" : C.muted }}>{n.note}</div>
                  </div>
                  {!last && <div style={{ display: "flex", width: 4, height: 36, background: C.primary }} />}
                </div>
              )
            })}
          </div>
        </div>
      )
    case "compare":
      return (
        <div style={{ ...col, gap: 44 }}>
          <Title>{slide.title}</Title>
          <div style={{ ...col, gap: 28 }}>
            <Points {...slide.before} good={false} />
            <Points {...slide.after} good />
          </div>
        </div>
      )
    case "code": {
      const lines = slide.code.split("\n")
      // Fit the longest line: JetBrains Mono advances 0.6em per character.
      const fontSize = Math.min(38, Math.floor(820 / (Math.max(...lines.map((l) => l.length)) * 0.6)))
      return (
        <div style={{ ...col, gap: 44 }}>
          <Title>{slide.title}</Title>
          <div style={{ ...col, borderRadius: 28, background: "#0a100d", border: `2px solid ${C.line}` }}>
            <div
              style={{
                display: "flex", padding: "22px 40px", fontFamily: MONO, fontSize: 28, color: C.muted,
                borderBottom: `2px solid ${C.line}`,
              }}
            >
              {slide.file}
            </div>
            <div style={{ ...col, padding: "34px 40px", fontFamily: MONO, fontSize, lineHeight: 1.6 }}>
              {lines.map((line, i) => (
                <div
                  key={i}
                  style={{ display: "flex", whiteSpace: "pre", color: line.trim().startsWith("#") ? C.primary : C.text }}
                >
                  {line || " "}
                </div>
              ))}
            </div>
          </div>
          <Body size={36}>{slide.note}</Body>
        </div>
      )
    }
  }
}

function Frame({ children, footer, icon, emerald = false, cover = false }: {
  children: ReactNode; footer: [left: string, right?: string]; icon: string; emerald?: boolean; cover?: boolean
}) {
  return (
    <div
      style={{
        ...col, width: "100%", height: "100%", padding: PAD, justifyContent: "space-between",
        position: "relative", fontFamily: "Geist",
        background: emerald ? C.primary : C.bg, color: emerald ? C.ink : C.text,
      }}
    >
      <Brand icon={icon} dark={emerald} />
      {children}
      <div
        style={{
          display: "flex", justifyContent: "space-between", alignItems: "center", fontSize: 32,
          color: emerald ? "#0b4a36" : cover ? C.primary : C.muted,
          ...(cover ? { fontSize: 38, fontWeight: 600 } : {}),
        }}
      >
        {/* Two real children: Satori does not flatten fragments, so one would defeat space-between. */}
        <span>{footer[0]}</span>
        <span>{footer[1] ?? ""}</span>
      </div>
    </div>
  )
}

function SlideView({ post, slide, index, total, icon, lucy }: {
  post: BlogPost; slide: CarouselSlide; index: number; total: number; icon: string; lucy: string
}) {
  const count = `${index + 1} / ${total}`
  if (slide.kind === "cover") {
    const size = post.hook.length > 46 ? 100 : 116
    return (
      <Frame icon={icon} cover footer={["Swipe →"]}>
        <div style={{ ...col, flex: 1, paddingTop: 90 }}>
          <Title size={size}>{post.hook}</Title>
        </div>
        <Lucy src={lucy} height={560} />
      </Frame>
    )
  }
  if (slide.kind === "takeaway") {
    return (
      <Frame icon={icon} emerald footer={["Save this for later", count]}>
        <div style={{ ...col, gap: 44 }}>
          <div style={{ display: "flex", fontSize: 40, fontWeight: 600, color: "#0b4a36" }}>Use this in your own work</div>
          <Title size={post.takeaway.length > 125 ? 68 : 76}>{post.takeaway}</Title>
        </div>
      </Frame>
    )
  }
  if (slide.kind === "end") {
    return (
      <Frame icon={icon} footer={[count]}>
        <div style={{ ...col, flex: 1, paddingTop: 90, gap: 36 }}>
          <Title size={92}>Read the full story</Title>
          <Body size={42}>{post.title}</Body>
          <div
            style={{
              display: "flex", alignSelf: "flex-start", marginTop: 12, padding: "26px 44px", borderRadius: 999,
              background: C.primary, color: C.ink, fontSize: 42, fontWeight: 600,
            }}
          >
            {`${PUBLIC_HOST}/blog`}
          </div>
        </div>
        <Lucy src={lucy} height={500} />
      </Frame>
    )
  }
  return (
    <Frame icon={icon} footer={[PUBLIC_HOST, count]}>
      <Middle slide={slide} />
    </Frame>
  )
}

export async function renderSlide(post: BlogPost, index: number): Promise<ImageResponse> {
  const slides = carouselSlides(post)
  const slide = slides[index]
  const [fonts, icon, lucy] = await Promise.all([
    loadFonts(), brandIcon(), lucyImage(slide.kind === "end" ? "welcome" : post.lucy),
  ])
  return new ImageResponse(
    <SlideView post={post} slide={slide} index={index} total={slides.length} icon={icon} lucy={lucy} />,
    { ...SLIDE_SIZE, fonts },
  )
}

/** The 1200×630 card shown when a post's link is shared. */
export async function renderLinkCard(post: BlogPost): Promise<ImageResponse> {
  const [fonts, icon, lucy] = await Promise.all([loadFonts(), brandIcon(), lucyImage(post.lucy)])
  return new ImageResponse(
    (
      <div
        style={{
          ...col, width: "100%", height: "100%", padding: 64, justifyContent: "space-between",
          position: "relative", fontFamily: "Geist", background: C.bg, color: C.text,
        }}
      >
        <Brand icon={icon} />
        <div style={{ display: "flex", width: 740 }}>
          <Title size={66}>{post.title}</Title>
        </div>
        <div style={{ display: "flex", fontSize: 28, color: C.muted }}>{`${PUBLIC_HOST}/blog`}</div>
        <div style={{ display: "flex", position: "absolute", right: 40, bottom: 0 }}>
          <Img src={lucy} height={460} />
        </div>
      </div>
    ),
    { width: 1200, height: 630, fonts },
  )
}
