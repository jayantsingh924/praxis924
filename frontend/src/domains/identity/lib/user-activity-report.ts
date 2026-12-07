/*
 * Praxis924 — PDF export of a learner's admin report card: a fixed-height
 * single-page report, styled to match the app's dark theme. Every list is
 * capped to a small fixed row count so the layout is identical whether the
 * account is a day old or a year old; it can never spill onto a second page.
 *
 * Renders EXCLUSIVELY from the canonical `LearnerReport` (learner-report-card-v2)
 * — no independent grade computation, no re-deriving "last active" from raw
 * progress/activity payloads. That used to happen here (`computeRating()`,
 * deleted), and blending login recency into a "days since activity" figure is
 * exactly how this PDF ended up saying "No activity in 20 days" right next to
 * "Logged in 7/25/2026" for the same learner. Every number below is read
 * straight off the report the admin dashboard also renders from.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import { jsPDF } from "jspdf"
import { LearnerReport } from "../api/admin-users-service"
import { parseUtc, formatDuration } from "@/shared/lib/date"

// Praxis924 dark theme tokens (tailwind.config.js), as RGB triples for jsPDF.
const COLOR = {
  bg: [15, 23, 20] as const,               // #0f1714 page background
  card: [24, 34, 29] as const,             // #18221d surface-container-low
  cardHigh: [35, 48, 41] as const,         // #233029 surface-container-high
  border: [58, 74, 64] as const,           // #3a4a40 outline-variant
  primary: [16, 224, 160] as const,        // #10e0a0
  onPrimary: [4, 38, 27] as const,         // #04261b
  text: [234, 242, 237] as const,          // #eaf2ed on-surface
  muted: [170, 184, 174] as const,         // #aab8ae on-surface-variant
  emerald: [52, 211, 153] as const,        // excellent / online
  amber: [251, 191, 36] as const,          // needs improvement / challenge
  rose: [248, 113, 113] as const,          // at risk / inactive
}
type RGB = readonly [number, number, number]

const ENGAGEMENT_COLOR: Record<LearnerReport["engagement"]["grade"], RGB> = {
  NEW: COLOR.primary, S: COLOR.primary, A: COLOR.emerald, B: COLOR.primary, C: COLOR.amber, D: COLOR.rose,
}

const PAGE_W = 210
const PAGE_H = 297
const MARGIN = 14
const CONTENT_W = PAGE_W - MARGIN * 2
const COL_GAP = 6
const COL_W = (CONTENT_W - COL_GAP) / 2
// Hard caps — independent of how much history exists, so the page height is
// deterministic. Large accounts get a "recent N of M" note, never more rows.
const TOP_LIST_ROWS = 4
const FEED_ROWS = 4

function relativeDays(dateStr: string | null): string {
  if (!dateStr) return "Never"
  const days = Math.floor((Date.now() - parseUtc(dateStr).getTime()) / 86_400_000)
  if (days <= 0) return "Today"
  if (days === 1) return "Yesterday"
  if (days < 7) return `${days}d ago`
  if (days < 30) return `${Math.floor(days / 7)}w ago`
  return `${Math.floor(days / 30)}mo ago`
}

// Timeline rows use the backend's own label verbatim (already a full sentence,
// e.g. 'Completed "Intro to C"') — only the accent color is type-specific.
const TIMELINE_COLOR: Record<string, RGB> = {
  login: COLOR.emerald,
  logout: COLOR.muted,
  lesson_completed: COLOR.primary,
  exercise_attempt: COLOR.amber,
}

interface LoadedImage {
  dataUrl: string
  format: "PNG" | "JPEG" | "WEBP"
  width: number
  height: number
}

/** Fetches the learner's avatar and returns it ready for jsPDF's addImage, or
 * null on ANY failure (missing file, network error, unsupported/corrupt
 * image) — a broken avatar must never break the whole report; it just falls
 * back to initials, same as having no avatar_url at all. */
async function loadAvatarImage(url: string): Promise<LoadedImage | null> {
  try {
    const res = await fetch(url)
    if (!res.ok) return null
    const blob = await res.blob()
    const format = blob.type === "image/jpeg" ? "JPEG" : blob.type === "image/webp" ? "WEBP" : "PNG"
    const dataUrl = await new Promise<string>((resolve, reject) => {
      const reader = new FileReader()
      reader.onload = () => resolve(reader.result as string)
      reader.onerror = reject
      reader.readAsDataURL(blob)
    })
    const dims = await new Promise<{ width: number; height: number }>((resolve, reject) => {
      const img = new Image()
      img.onload = () => resolve({ width: img.naturalWidth, height: img.naturalHeight })
      img.onerror = reject
      img.src = dataUrl
    })
    return { dataUrl, format, width: dims.width, height: dims.height }
  } catch {
    return null
  }
}

export async function downloadUserActivityReport(report: LearnerReport) {
  const doc = new jsPDF({ unit: "mm", format: "a4" })
  const rgb = (c: RGB) => c as unknown as [number, number, number]

  const truncate = (text: string, maxWidth: number) => {
    const lines = doc.splitTextToSize(text, maxWidth)
    if (lines.length <= 1) return lines[0] || ""
    let t = lines[0]
    while (doc.getTextWidth(t + "…") > maxWidth && t.length > 1) t = t.slice(0, -1)
    return t.trimEnd() + "…"
  }

  const pill = (x: number, yTop: number, text: string, color: RGB, textColor: RGB = COLOR.onPrimary) => {
    doc.setFontSize(8)
    doc.setFont("helvetica", "bold")
    const w = doc.getTextWidth(text) + 6
    doc.setFillColor(...rgb(color))
    doc.roundedRect(x, yTop, w, 5.5, 2.75, 2.75, "F")
    doc.setTextColor(...rgb(textColor))
    doc.text(text, x + w / 2, yTop + 3.7, { align: "center" })
    return w
  }

  const colSectionHeader = (x: number, y: number, title: string, shown: number, total: number) => {
    doc.setFillColor(...rgb(COLOR.primary))
    doc.rect(x, y, 1.4, 4.5, "F")
    doc.setFontSize(10)
    doc.setFont("helvetica", "bold")
    doc.setTextColor(...rgb(COLOR.text))
    doc.text(title.toUpperCase(), x + 3.5, y + 3.6)
    if (total > shown) {
      doc.setFontSize(6.8)
      doc.setFont("helvetica", "normal")
      doc.setTextColor(...rgb(COLOR.muted))
      doc.text(`recent ${shown} of ${total}`, x + COL_W, y + 3.6, { align: "right" })
    }
    return y + 8
  }

  const emptyRow = (x: number, y: number, w: number, text: string) => {
    const h = 10
    doc.setDrawColor(...rgb(COLOR.border))
    doc.setFillColor(...rgb(COLOR.card))
    doc.roundedRect(x, y, w, h, 1.8, 1.8, "FD")
    doc.setFontSize(8)
    doc.setFont("helvetica", "italic")
    doc.setTextColor(...rgb(COLOR.muted))
    doc.text(text, x + 4.5, y + 6.3)
    return y + h + 3
  }

  const compactRow = (x: number, y: number, w: number, opts: {
    accent: RGB; title: string; subtitle?: string; rightText?: string; rightColor?: RGB
  }) => {
    const h = opts.subtitle ? 13 : 9.5
    doc.setDrawColor(...rgb(COLOR.border))
    doc.setFillColor(...rgb(COLOR.card))
    doc.roundedRect(x, y, w, h, 1.8, 1.8, "FD")
    doc.setFillColor(...rgb(opts.accent))
    doc.roundedRect(x, y, 1.4, h, 0.7, 0.7, "F")

    doc.setFontSize(8.6)
    doc.setFont("helvetica", "bold")
    const rightW = opts.rightText ? doc.getTextWidth(opts.rightText) : 0
    const titleMaxW = w - 8 - (rightW ? rightW + 4 : 0)
    doc.setTextColor(...rgb(COLOR.text))
    doc.text(truncate(opts.title, titleMaxW), x + 4.5, y + 5.2)

    if (opts.rightText) {
      doc.setTextColor(...rgb(opts.rightColor || COLOR.primary))
      doc.text(opts.rightText, x + w - 3.5, y + 5.2, { align: "right" })
    }

    if (opts.subtitle) {
      doc.setFontSize(7.2)
      doc.setFont("helvetica", "normal")
      doc.setTextColor(...rgb(COLOR.muted))
      doc.text(truncate(opts.subtitle, w - 8), x + 4.5, y + 9.8)
    }

    return y + h + 3.5
  }

  const renderList = <T,>(
    x: number, yStart: number, title: string, items: T[], maxRows: number,
    toRow: (item: T) => { accent: RGB; title: string; subtitle?: string; rightText?: string; rightColor?: RGB },
    emptyText: string,
  ) => {
    let y = colSectionHeader(x, yStart, title, Math.min(items.length, maxRows), items.length)
    if (items.length === 0) return emptyRow(x, y, COL_W, emptyText)
    items.slice(0, maxRows).forEach((item) => { y = compactRow(x, y, COL_W, toRow(item)) })
    return y
  }

  /** One cell of a 2x2 aggregate stat grid (fixed size regardless of data volume). */
  const miniStat = (x: number, y: number, w: number, h: number, label: string, value: string) => {
    doc.setDrawColor(...rgb(COLOR.border))
    doc.setFillColor(...rgb(COLOR.card))
    doc.roundedRect(x, y, w, h, 1.8, 1.8, "FD")
    doc.setFontSize(6.6)
    doc.setFont("helvetica", "bold")
    doc.setTextColor(...rgb(COLOR.muted))
    doc.text(label, x + 3.5, y + 5)
    doc.setFontSize(11)
    doc.setFont("helvetica", "bold")
    doc.setTextColor(...rgb(COLOR.text))
    doc.text(truncate(value, w - 7), x + 3.5, y + h - 3)
  }

  /** Horizontal fill bar — the "how much of the curriculum is done" visual,
   * read at a glance instead of parsed from a number. */
  const progressBar = (x: number, y: number, w: number, h: number, pct: number, color: RGB) => {
    doc.setFillColor(...rgb(COLOR.cardHigh))
    doc.roundedRect(x, y, w, h, h / 2, h / 2, "F")
    const fillW = Math.max(h, (w * Math.min(100, Math.max(0, pct))) / 100)
    doc.setFillColor(...rgb(color))
    doc.roundedRect(x, y, fillW, h, h / 2, h / 2, "F")
  }

  // ── Page background ───────────────────────────────────────────────────
  doc.setFillColor(...rgb(COLOR.bg))
  doc.rect(0, 0, PAGE_W, PAGE_H, "F")

  // ── Header banner ──────────────────────────────────────────────────────
  doc.setFillColor(...rgb(COLOR.card))
  doc.rect(0, 0, PAGE_W, 28, "F")
  doc.setFillColor(...rgb(COLOR.primary))
  doc.rect(0, 28, PAGE_W, 1, "F")

  doc.setFontSize(10.5)
  doc.setFont("helvetica", "bold")
  doc.setTextColor(...rgb(COLOR.primary))
  doc.text("PRAXIS924", MARGIN, 11)

  doc.setFontSize(16)
  doc.setFont("helvetica", "bold")
  doc.setTextColor(...rgb(COLOR.text))
  doc.text("Learner Report", MARGIN, 21)

  doc.setFontSize(8)
  doc.setFont("helvetica", "normal")
  doc.setTextColor(...rgb(COLOR.muted))
  doc.text(`Generated ${new Date().toLocaleString()}`, PAGE_W - MARGIN, 11, { align: "right" })

  let y = 36

  // ── Profile card ────────────────────────────────────────────────────────
  const { learner } = report
  const profileCardH = 24
  doc.setDrawColor(...rgb(COLOR.border))
  doc.setFillColor(...rgb(COLOR.card))
  doc.roundedRect(MARGIN, y, CONTENT_W, profileCardH, 3, 3, "FD")

  const avatarCx = MARGIN + 12
  const avatarCy = y + profileCardH / 2
  const avatarR = 8
  const avatarImg = learner.avatar_url ? await loadAvatarImage(learner.avatar_url) : null

  if (avatarImg) {
    // saveGraphicsState/restoreGraphicsState SCOPE the clip to just this
    // image draw — without restoring, jsPDF's clip region would persist for
    // every element drawn for the REST OF THE PAGE, silently hiding
    // everything outside this tiny circle.
    doc.saveGraphicsState()
    doc.circle(avatarCx, avatarCy, avatarR)
    doc.clip()
    doc.discardPath()
    // Cover-fit: scale so the shorter edge fills the circle's bounding box,
    // then center-crop the longer edge.
    const side = avatarR * 2
    const scale = Math.max(side / avatarImg.width, side / avatarImg.height)
    const drawW = avatarImg.width * scale
    const drawH = avatarImg.height * scale
    doc.addImage(
      avatarImg.dataUrl, avatarImg.format,
      avatarCx - drawW / 2, avatarCy - drawH / 2, drawW, drawH,
    )
    doc.restoreGraphicsState()
  } else {
    const initials = (learner.full_name || "?").trim().split(/\s+/).map((p) => p[0]).slice(0, 2).join("").toUpperCase()
    doc.setFillColor(...rgb(COLOR.cardHigh))
    doc.circle(avatarCx, avatarCy, avatarR, "F")
    doc.setDrawColor(...rgb(COLOR.primary))
    doc.circle(avatarCx, avatarCy, avatarR, "D")
    doc.setFontSize(10)
    doc.setFont("helvetica", "bold")
    doc.setTextColor(...rgb(COLOR.primary))
    doc.text(initials || "?", avatarCx, avatarCy + 3.3, { align: "center" })
  }

  const infoX = MARGIN + 26
  doc.setFontSize(12.5)
  doc.setFont("helvetica", "bold")
  doc.setTextColor(...rgb(COLOR.text))
  doc.text(truncate(learner.full_name, 75), infoX, y + 9)

  doc.setFontSize(8.5)
  doc.setFont("helvetica", "normal")
  doc.setTextColor(...rgb(COLOR.muted))
  doc.text(truncate(learner.email, 75), infoX, y + 14)

  let bx = infoX
  const by = y + 17.5
  bx += pill(bx, by, learner.role === "admin" ? "ADMIN" : "LEARNER", COLOR.primary) + 2.5
  bx += pill(bx, by, report.account.status === "active" ? "ACTIVE" : "DEACTIVATED", report.account.status === "active" ? COLOR.emerald : COLOR.rose) + 2.5
  if (report.presence.is_online) pill(bx, by, "ONLINE NOW", COLOR.emerald)

  doc.setFontSize(7.5)
  doc.setFont("helvetica", "normal")
  doc.setTextColor(...rgb(COLOR.muted))
  doc.text(`Joined ${parseUtc(learner.joined_at).toLocaleDateString()}`, MARGIN + CONTENT_W - 4.5, y + 9, { align: "right" })

  y += profileCardH + 6

  // ── Status card — ADAPTIVE, per design.md's "renderer never invents
  // interpretation" rule: a learner who has never completed a lesson or
  // attempted an exercise (`learning_progress.status === "not_started"`) gets
  // a factual "NOT STARTED" card, never the scored engagement grade — that
  // grade CAN mathematically land on "At Risk" for a brand-new, simply-
  // hasn't-begun learner (neutral accuracy default + zero completion), which
  // falsely implies they were engaging and then dropped off. No avatar-shaped
  // element in either variant: a lone letter in a circle here used to look
  // like a second, unrelated identity element rather than a grade. ─────────
  const notStarted = report.learning_progress.status === "not_started"
  const statusColor = notStarted ? COLOR.primary : ENGAGEMENT_COLOR[report.engagement.grade]
  const statusCardH = 24
  doc.setDrawColor(...rgb(statusColor))
  doc.setFillColor(...rgb(COLOR.card))
  doc.roundedRect(MARGIN, y, CONTENT_W, statusCardH, 3, 3, "FD")
  doc.setFillColor(...rgb(statusColor))
  doc.roundedRect(MARGIN, y, 2.2, statusCardH, 1.1, 1.1, "F")

  const eX = MARGIN + 6
  doc.setFontSize(6.8)
  doc.setFont("helvetica", "bold")
  doc.setTextColor(...rgb(COLOR.muted))
  doc.text(notStarted ? "LEARNING STATUS" : "ENGAGEMENT", eX, y + 6.5)

  doc.setFontSize(14)
  doc.setFont("helvetica", "bold")
  doc.setTextColor(...rgb(statusColor))
  const headline = notStarted
    ? "Not Started"
    : `${report.engagement.headline}${report.engagement.score !== null ? ` · ${report.engagement.score}/100` : ""}`
  doc.text(truncate(headline, CONTENT_W - 12), eX, y + 13.5)

  doc.setFontSize(8.5)
  doc.setFont("helvetica", "normal")
  doc.setTextColor(...rgb(COLOR.muted))
  const verdict = notStarted
    ? `Joined ${parseUtc(learner.joined_at).toLocaleDateString()}. No lessons or exercises attempted yet.`
    : report.engagement.verdict
  doc.text(truncate(verdict, CONTENT_W - 12), eX, y + 19.5)

  y += statusCardH + 7

  // ── Curriculum — the primary number ("X / Y lessons") gets top billing;
  // percent-complete and the remaining count are secondary. Never a bare
  // "PENDING X%" chip that reads as an unrelated percentage. ───────────────
  const lp = report.learning_progress
  doc.setFontSize(7)
  doc.setFont("helvetica", "bold")
  doc.setTextColor(...rgb(COLOR.muted))
  doc.text("CURRICULUM PROGRESS", MARGIN, y + 4)

  doc.setFontSize(15)
  doc.setFont("helvetica", "bold")
  doc.setTextColor(...rgb(COLOR.text))
  doc.text(`${lp.lessons_completed} / ${lp.lessons_total} lessons`, MARGIN, y + 12)

  doc.setFontSize(8.5)
  doc.setFont("helvetica", "normal")
  doc.setTextColor(...rgb(COLOR.muted))
  doc.text(`${lp.completion_pct}% completed · ${lp.lessons_remaining} remaining`, MARGIN + CONTENT_W, y + 12, { align: "right" })

  progressBar(MARGIN, y + 16, CONTENT_W, 3.5, lp.completion_pct, statusColor)
  y += 25

  // ── Learning snapshot ─────────────────────────────────────────────────────
  // "—" for accuracy rather than "0%" when there are zero attempts — a 0%
  // accuracy reads as "answered everything wrong", not "hasn't tried yet".
  const tiles = [
    { label: "COMPLETION", value: `${lp.completion_pct}%` },
    { label: "ACCURACY", value: report.practice.exercises_attempted > 0 ? `${report.practice.accuracy_pct}%` : "—" },
    { label: "STREAK", value: `${report.consistency.streak_days}d` },
    { label: "ACTIVE DAYS", value: `${report.consistency.active_days}` },
  ]
  doc.setFontSize(7)
  doc.setFont("helvetica", "bold")
  doc.setTextColor(...rgb(COLOR.muted))
  doc.text("LEARNING SNAPSHOT", MARGIN, y)
  y += 4
  const tileGap = 4
  const tileW = (CONTENT_W - tileGap * 3) / 4
  const tileH = 20
  tiles.forEach((t, i) => {
    const tx = MARGIN + i * (tileW + tileGap)
    doc.setDrawColor(...rgb(COLOR.border))
    doc.setFillColor(...rgb(COLOR.card))
    doc.roundedRect(tx, y, tileW, tileH, 2.2, 2.2, "FD")
    doc.setFontSize(6.8)
    doc.setFont("helvetica", "bold")
    doc.setTextColor(...rgb(COLOR.muted))
    doc.text(t.label, tx + 4, y + 6)
    doc.setFontSize(15)
    doc.setFont("helvetica", "bold")
    doc.setTextColor(...rgb(COLOR.primary))
    doc.text(t.value, tx + 4, y + 15)
  })
  y += tileH + 8

  // ── Two-column activity ──────────────────────────────────────────────────
  const leftX = MARGIN
  const rightX = MARGIN + COL_W + COL_GAP
  const colTop = y

  // Left: session summary (fixed 2x2 — never grows with account age), then
  // Top Lessons — but ONLY when there is at least one row to show. An
  // analytics section whose only content is "No lesson time tracked yet." is
  // dead weight, not an empty state worth stating; unlike the two activity
  // feeds on the right, its absence needs no explanation.
  let leftY = colTop
  leftY = colSectionHeader(leftX, leftY, "Session Summary", 0, 0)
  {
    const sess = report.sessions
    const cellGap = 3
    const cellW = (COL_W - cellGap) / 2
    const cellH = 15
    // "Not enough activity"/"Not available" cover BOTH cases that used to
    // render as a bare, broken-looking "0s": genuinely untracked (null, no
    // login ever) and a real but negligible measured value (a login with no
    // meaningful time recorded) — a human reads both the same way.
    const timeLabel = sess.total_time_seconds ? formatDuration(sess.total_time_seconds) : "Not enough activity"
    const avgLabel = sess.avg_session_seconds ? formatDuration(sess.avg_session_seconds) : "Not available"
    miniStat(leftX, leftY, cellW, cellH, "TOTAL LOGINS", `${sess.login_count}`)
    miniStat(leftX + cellW + cellGap, leftY, cellW, cellH, "TIME ON PLATFORM", timeLabel)
    miniStat(leftX, leftY + cellH + cellGap, cellW, cellH, "AVG SESSION", avgLabel)
    miniStat(leftX + cellW + cellGap, leftY + cellH + cellGap, cellW, cellH, "LAST LOGIN", relativeDays(sess.last_login_at))
    leftY += cellH * 2 + cellGap + 6
  }
  if (report.top_lessons.length > 0) {
    leftY = renderList(leftX, leftY, "Top Lessons by Time", report.top_lessons, TOP_LIST_ROWS, (lt) => ({
      accent: COLOR.primary,
      title: lt.title,
      subtitle: `Last viewed ${parseUtc(lt.last_viewed_at).toLocaleDateString()}`,
      rightText: formatDuration(lt.total_seconds),
    }), "")
  }

  // Right: recent LEARNING activity and recent ACCOUNT activity — two
  // sections, never blended (a login-only learner must show an explicit
  // "No learning activity yet" here, not a feed that also lists logins).
  let rightY = colTop
  rightY = renderList(rightX, rightY, "Recent Learning Activity", report.recent_activity.learning, FEED_ROWS, (e) => ({
    accent: TIMELINE_COLOR[e.type] || COLOR.primary,
    title: e.label,
    rightText: parseUtc(e.at).toLocaleDateString(),
    rightColor: COLOR.muted,
  }), "No learning activity yet.")
  rightY += 4
  rightY = renderList(rightX, rightY, "Recent Account Activity", report.recent_activity.account, FEED_ROWS, (e) => ({
    accent: TIMELINE_COLOR[e.type] || COLOR.muted,
    title: e.label,
    rightText: parseUtc(e.at).toLocaleDateString(),
    rightColor: COLOR.muted,
  }), "No account activity recorded.")

  y = Math.max(leftY, rightY) + 4

  // ── Recommended action — its own section (not folded into the status card
  // above), shown only when the canonical report actually names one. Color
  // and title follow the ACTION, not a hardcoded "at risk" framing: a
  // never-started learner gets a neutral nudge, a lapsed one gets the
  // stronger re-engagement framing. ─────────────────────────────────────────
  if (report.recommendation.action !== "none" && report.recommendation.reason) {
    const isReEngage = report.recommendation.action === "re_engage"
    const bandColor = isReEngage ? COLOR.rose : COLOR.primary
    const bandH = 20
    doc.setDrawColor(...rgb(bandColor))
    doc.setFillColor(...rgb(COLOR.card))
    doc.roundedRect(MARGIN, y, CONTENT_W, bandH, 3, 3, "FD")
    doc.setFillColor(...rgb(bandColor))
    doc.roundedRect(MARGIN, y, 2.2, bandH, 1.1, 1.1, "F")

    doc.setFontSize(7)
    doc.setFont("helvetica", "bold")
    doc.setTextColor(...rgb(bandColor))
    doc.text(isReEngage ? "RECOMMENDED ACTION — RE-ENGAGE" : "RECOMMENDED NEXT STEP", MARGIN + 6, y + 7)

    doc.setFontSize(8.5)
    doc.setFont("helvetica", "normal")
    doc.setTextColor(...rgb(COLOR.text))
    doc.text(truncate(report.recommendation.reason, CONTENT_W - 12), MARGIN + 6, y + 14)

    y += bandH
  }

  // ── Footer ──────────────────────────────────────────────────────────────
  doc.setFontSize(7.5)
  doc.setFont("helvetica", "normal")
  doc.setTextColor(...rgb(COLOR.muted))
  doc.text("Praxis924 — Learner Report", MARGIN, PAGE_H - 9)
  doc.text("Page 1 of 1", PAGE_W - MARGIN, PAGE_H - 9, { align: "right" })

  const safeName = learner.full_name.trim().replace(/[^a-z0-9]+/gi, "_").toLowerCase() || "learner"
  doc.save(`${safeName}-report.pdf`)
}
