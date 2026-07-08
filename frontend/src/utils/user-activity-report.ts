/*
 * Praxis924 — PDF export of a learner's admin activity report: a fixed-height
 * single-page report card (rating, progress, login summary, recent activity),
 * styled to match the app's dark theme. Every list is capped to a small fixed
 * row count and every aggregate (totals, last login) is a single computed
 * number — so the layout is identical whether the account is a day old or a
 * year old; it can never spill onto a second page.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
import { jsPDF } from "jspdf"
import { ManagedUser, UserProgress, UserActivity } from "../services/admin-users-service"
import { parseUtc } from "./date"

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

function formatDuration(totalSeconds: number): string {
  if (totalSeconds < 60) return `${totalSeconds}s`
  const hours = Math.floor(totalSeconds / 3600)
  const minutes = Math.floor((totalSeconds % 3600) / 60)
  if (hours > 0) return `${hours}h ${minutes}m`
  return `${minutes}m ${totalSeconds % 60}s`
}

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

interface Rating {
  grade: string
  score: number | null
  color: RGB
  headline: string
  verdict: string
}

/** A single 0-100 engagement score from completion, accuracy, recency of
 * activity, and streak — the "is this learner actually following along"
 * answer the report leads with, instead of making the reader infer it from
 * raw numbers. Brand-new accounts (first 3 days) are called out separately —
 * low completion in week one is expected, not a red flag. */
function computeRating(user: ManagedUser, progress: UserProgress | null, totals: UserActivity["totals"] | undefined): Rating {
  const s = progress?.summary
  const hasAnyActivity = !!s && (s.lessons_completed > 0 || s.exercises_attempted > 0 || !!totals?.session_count)

  if (!hasAnyActivity) {
    return {
      grade: "NEW", score: null, color: COLOR.primary,
      headline: "New learner",
      verdict: "No activity yet — hasn't started their first lesson.",
    }
  }

  const daysSinceJoin = Math.floor((Date.now() - parseUtc(user.created_at).getTime()) / 86_400_000)
  if (daysSinceJoin <= 3) {
    return {
      grade: "S", score: null, color: COLOR.primary,
      headline: "Getting Started",
      verdict: `${daysSinceJoin <= 0 ? "Joined today" : `Day ${daysSinceJoin + 1} on the platform`} — ${s!.completion_pct}% of the curriculum completed so far.`,
    }
  }

  // "Last active" for recency must consider logins too, not just content
  // interactions — otherwise a learner who logs in and reads daily but hasn't
  // completed a lesson or submitted an exercise yet reads as "never active".
  const lastContentActivity = progress?.last_active ? parseUtc(progress.last_active).getTime() : null
  const lastLogin = totals?.last_login_at ? parseUtc(totals.last_login_at).getTime() : null
  const lastActiveMs = Math.max(...([lastContentActivity, lastLogin].filter((v): v is number => v !== null)), -Infinity)
  const daysSince = Number.isFinite(lastActiveMs) ? Math.floor((Date.now() - lastActiveMs) / 86_400_000) : null
  const recencyScore = daysSince === null ? 10
    : daysSince <= 1 ? 100 : daysSince <= 3 ? 85 : daysSince <= 7 ? 65
    : daysSince <= 14 ? 40 : daysSince <= 30 ? 20 : 5
  const accuracy = s!.exercises_attempted > 0 ? s!.accuracy_pct : 70 // neutral — don't punish "no attempts yet"
  const score = Math.round(
    s!.completion_pct * 0.4 + accuracy * 0.3 + recencyScore * 0.2 + Math.min(s!.streak_days * 8, 100) * 0.1,
  )

  let grade: string, color: RGB, headline: string
  if (score >= 85) { grade = "A"; color = COLOR.emerald; headline = "Excellent" }
  else if (score >= 70) { grade = "B"; color = COLOR.primary; headline = "Good" }
  else if (score >= 50) { grade = "C"; color = COLOR.amber; headline = "Needs Improvement" }
  else { grade = "D"; color = COLOR.rose; headline = "At Risk" }

  let verdict: string
  if (daysSince !== null && daysSince > 14) verdict = `No activity in ${daysSince} days — re-engagement recommended.`
  else if (score >= 85) verdict = "Actively progressing with strong accuracy and consistency."
  else if (score >= 70) verdict = "Following the curriculum consistently — on track."
  else verdict = "Engagement has slowed — accuracy or activity is below target."

  return { grade, score, color, headline, verdict }
}

export function downloadUserActivityReport(
  user: ManagedUser,
  progress: UserProgress | null,
  activity: UserActivity | null,
) {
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
  doc.text("Learner Activity Report", MARGIN, 21)

  doc.setFontSize(8)
  doc.setFont("helvetica", "normal")
  doc.setTextColor(...rgb(COLOR.muted))
  doc.text(`Generated ${new Date().toLocaleString()}`, PAGE_W - MARGIN, 11, { align: "right" })

  let y = 36

  // ── Profile card ────────────────────────────────────────────────────────
  const profileCardH = 24
  doc.setDrawColor(...rgb(COLOR.border))
  doc.setFillColor(...rgb(COLOR.card))
  doc.roundedRect(MARGIN, y, CONTENT_W, profileCardH, 3, 3, "FD")

  const initials = (user.full_name || "?").trim().split(/\s+/).map((p) => p[0]).slice(0, 2).join("").toUpperCase()
  const avatarCx = MARGIN + 12
  const avatarCy = y + profileCardH / 2
  doc.setFillColor(...rgb(COLOR.cardHigh))
  doc.circle(avatarCx, avatarCy, 8, "F")
  doc.setDrawColor(...rgb(COLOR.primary))
  doc.circle(avatarCx, avatarCy, 8, "D")
  doc.setFontSize(10)
  doc.setFont("helvetica", "bold")
  doc.setTextColor(...rgb(COLOR.primary))
  doc.text(initials || "?", avatarCx, avatarCy + 3.3, { align: "center" })

  const infoX = MARGIN + 26
  doc.setFontSize(12.5)
  doc.setFont("helvetica", "bold")
  doc.setTextColor(...rgb(COLOR.text))
  doc.text(truncate(user.full_name, 75), infoX, y + 9)

  doc.setFontSize(8.5)
  doc.setFont("helvetica", "normal")
  doc.setTextColor(...rgb(COLOR.muted))
  doc.text(truncate(user.email, 75), infoX, y + 14)

  let bx = infoX
  const by = y + 17.5
  bx += pill(bx, by, user.role === "admin" ? "ADMIN" : "LEARNER", COLOR.primary) + 2.5
  pill(bx, by, user.is_active ? "ACTIVE" : "INACTIVE", user.is_active ? COLOR.emerald : COLOR.rose)

  doc.setFontSize(7.5)
  doc.setFont("helvetica", "normal")
  doc.setTextColor(...rgb(COLOR.muted))
  doc.text(`Joined ${parseUtc(user.created_at).toLocaleDateString()}`, MARGIN + CONTENT_W - 4.5, y + 9, { align: "right" })
  if (user.target_role) {
    doc.text(truncate(`Target: ${user.target_role}`, 65), MARGIN + CONTENT_W - 4.5, y + 14, { align: "right" })
  }

  y += profileCardH + 6

  // ── Rating card — the headline "is this learner on track" verdict ───────
  const rating = computeRating(user, progress, activity?.totals)
  const completionPct = progress?.summary?.completion_pct ?? null
  const ratingCardH = 28
  doc.setDrawColor(...rgb(rating.color))
  doc.setFillColor(...rgb(COLOR.card))
  doc.roundedRect(MARGIN, y, CONTENT_W, ratingCardH, 3, 3, "FD")
  doc.setFillColor(...rgb(rating.color))
  doc.roundedRect(MARGIN, y, 2.2, ratingCardH, 1.1, 1.1, "F")

  const gradeCx = MARGIN + 16
  const gradeCy = y + 12
  doc.setFillColor(...rgb(rating.color))
  doc.circle(gradeCx, gradeCy, 9.5, "F")
  doc.setFontSize(15)
  doc.setFont("helvetica", "bold")
  doc.setTextColor(...rgb(COLOR.onPrimary))
  doc.text(rating.grade, gradeCx, gradeCy + 4.5, { align: "center" })

  const rInfoX = MARGIN + 32
  const rInfoMaxW = CONTENT_W - 32 - 38
  doc.setFontSize(13)
  doc.setFont("helvetica", "bold")
  doc.setTextColor(...rgb(rating.color))
  doc.text(
    truncate(rating.score !== null ? `${rating.headline} · ${rating.score}/100` : rating.headline, rInfoMaxW),
    rInfoX, y + 9,
  )
  doc.setFontSize(8.5)
  doc.setFont("helvetica", "normal")
  doc.setTextColor(...rgb(COLOR.muted))
  doc.text(truncate(rating.verdict, rInfoMaxW), rInfoX, y + 15)

  // Pending % chip, top-right of the rating card — the direct "kitna baaki hai" answer.
  if (completionPct !== null) {
    const pendingX = MARGIN + CONTENT_W - 22
    doc.setFontSize(6.8)
    doc.setFont("helvetica", "bold")
    doc.setTextColor(...rgb(COLOR.muted))
    doc.text("PENDING", pendingX, y + 8, { align: "center" })
    doc.setFontSize(13)
    doc.setTextColor(...rgb(COLOR.text))
    doc.text(`${100 - completionPct}%`, pendingX, y + 16, { align: "center" })
  }

  // Curriculum-completion bar spanning the card, under the verdict.
  if (completionPct !== null) {
    doc.setFontSize(6.5)
    doc.setFont("helvetica", "bold")
    doc.setTextColor(...rgb(COLOR.muted))
    doc.text(`CURRICULUM PROGRESS — ${completionPct}%`, rInfoX, y + 21)
    progressBar(rInfoX, y + 23, CONTENT_W - 32 - 8, 3, completionPct, rating.color)
  }

  y += ratingCardH + 7

  // ── Stat tiles ──────────────────────────────────────────────────────────
  const s = progress?.summary
  const tiles = s ? [
    { label: "COMPLETION", value: `${s.completion_pct}%` },
    { label: "ACCURACY", value: `${s.accuracy_pct}%` },
    { label: "STREAK", value: `${s.streak_days}d` },
    { label: "ACTIVE DAYS", value: `${s.active_days}` },
  ] : []
  const tileGap = 4
  const tileW = (CONTENT_W - tileGap * 3) / 4
  const tileH = 20
  if (tiles.length > 0) {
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
  } else {
    y = emptyRow(MARGIN, y, CONTENT_W, "No progress data.") + 5
  }

  // ── Two-column detail ────────────────────────────────────────────────────
  const leftX = MARGIN
  const rightX = MARGIN + COL_W + COL_GAP
  const colTop = y

  // Left: aggregate login summary (fixed 2x2 — never grows with account age) + top lessons.
  let leftY = colTop
  leftY = colSectionHeader(leftX, leftY, "Login Summary", 0, 0)
  {
    const t = activity?.totals
    const cellGap = 3
    const cellW = (COL_W - cellGap) / 2
    const cellH = 15
    miniStat(leftX, leftY, cellW, cellH, "TOTAL LOGINS", `${t?.session_count ?? 0}`)
    miniStat(leftX + cellW + cellGap, leftY, cellW, cellH, "TIME ON PLATFORM", formatDuration(t?.total_login_seconds ?? 0))
    miniStat(leftX, leftY + cellH + cellGap, cellW, cellH, "AVG SESSION", formatDuration(t?.avg_session_seconds ?? 0))
    miniStat(leftX + cellW + cellGap, leftY + cellH + cellGap, cellW, cellH, "LAST LOGIN", relativeDays(t?.last_login_at ?? null))
    leftY += cellH * 2 + cellGap + 6
  }
  leftY = renderList(leftX, leftY, "Top Lessons by Time", activity?.lesson_time || [], TOP_LIST_ROWS, (lt) => ({
    accent: COLOR.primary,
    title: lt.title,
    subtitle: `Last viewed ${parseUtc(lt.last_heartbeat_at).toLocaleDateString()}`,
    rightText: formatDuration(lt.total_seconds),
  }), "No lesson time tracked yet.")

  // Right: recent completions + a compact recent-activity feed.
  let rightY = colTop
  rightY = renderList(rightX, rightY, "Recent Completions", progress?.recent_completions || [], TOP_LIST_ROWS, (c) => ({
    accent: c.challenge_passed ? COLOR.amber : COLOR.primary,
    title: c.title,
    subtitle: c.completed_at ? parseUtc(c.completed_at).toLocaleString() : "—",
    rightText: c.challenge_passed ? "✓ challenge" : undefined,
    rightColor: COLOR.amber,
  }), "No lessons completed yet.")
  rightY += 4

  {
    const items = activity?.timeline || []
    let ty = colSectionHeader(rightX, rightY, "Recent Activity", Math.min(items.length, FEED_ROWS), items.length)
    if (items.length === 0) {
      emptyRow(rightX, ty, COL_W, "No activity recorded yet.")
    } else {
      items.slice(0, FEED_ROWS).forEach((e) => {
        ty = compactRow(rightX, ty, COL_W, {
          accent: TIMELINE_COLOR[e.type] || COLOR.muted,
          title: e.label,
          rightText: parseUtc(e.at).toLocaleDateString(),
          rightColor: COLOR.muted,
        })
      })
    }
  }

  // ── Footer ──────────────────────────────────────────────────────────────
  doc.setFontSize(7.5)
  doc.setFont("helvetica", "normal")
  doc.setTextColor(...rgb(COLOR.muted))
  doc.text("Praxis924 — Learner Activity Report", MARGIN, PAGE_H - 9)
  doc.text("Page 1 of 1", PAGE_W - MARGIN, PAGE_H - 9, { align: "right" })

  const safeName = user.full_name.trim().replace(/[^a-z0-9]+/gi, "_").toLowerCase() || "learner"
  doc.save(`${safeName}-activity-report.pdf`)
}
