// Copyright © 2026 Jayant Singh <jayantsingh924@gmail.com>. Proprietary — see LICENSE.
"use client"

import { useEffect, useRef, useState } from "react"
import { Pause, Play } from "lucide-react"
import { useInView, useReducedMotion } from "../../../components/motion/use-motion"
import { LucyExpression, type LucyExpressionName } from "../../../components/lucy-expression"
import {
  CodeMock,
  CommunityMock,
  LessonMock,
  MentorNotesMock,
  OnboardingMock,
  QuizMock,
  RoadmapMock,
} from "./app-mocks"

/**
 * The hero's product tour: Lucy walking a visitor through the whole loop.
 *
 * It replaced a single looping chat panel. That panel was honest but showed ONE
 * surface, so a logged-out visitor had no way to learn that onboarding, a roadmap,
 * mentor notes, lessons, graded quizzes, code review or the community existed — and
 * nobody signs up for a product they have only seen a sliver of.
 *
 * Seven scenes, in the order a real learner meets them: Lucy onboards you → shows
 * your route → tracks what trips you up → sits with you through a lesson → explains
 * a wrong answer → reviews your code → and when she is not enough, points you at a
 * human. Lucy's expression and her line change per scene, so she is the through-line
 * rather than seven unrelated screenshots.
 *
 * Every scene renders a mock from app-mocks.tsx, which is the same library the
 * product showcase uses further down the page — one definition per surface.
 *
 * LUCY STANDS OUTSIDE THE WINDOW (owner, 2026-08-13). She used to be a 210px column
 * *inside* the same panel as the app mock, which made the hero read as one crowded box
 * with everything stuffed in it — and, worse, framed her as a widget docked to the
 * product rather than the mentor showing it to you. So the composition is now two
 * things: a chrome-less app window, and Lucy beside it with her line above her head.
 * She carries no card, no border and no background of her own — the moment she gets a
 * panel she is back inside a box.
 *
 * Three things move per scene, and they are deliberately staggered rather than
 * simultaneous: her pose crossfades (400ms, owned by LucyExpression), her figure takes
 * a small settle, and her line retypes — while the window's mock cross-dissolves. All
 * of it is CSS transition/animation on tokens already in globals.css; no motion library.
 */

type Scene = {
  key: string
  /** Rail label. Kept to one or two words — seven of these share a row. */
  label: string
  /** Faux breadcrumb in the window's title bar. */
  crumb: string
  face: LucyExpressionName
  /** What Lucy says. Typed out; must be something she genuinely would. */
  line: string
  mock: React.ReactNode
}

const SCENES: readonly Scene[] = [
  {
    key: "onboarding",
    label: "Onboarding",
    crumb: "onboarding",
    face: "welcome",
    line: "Tell me what you're aiming for — I'll build the path.",
    mock: <OnboardingMock />,
  },
  {
    key: "roadmap",
    label: "Your roadmap",
    crumb: "journey",
    face: "teaching",
    line: "Here's your route. You're on step 3 of 12.",
    mock: <RoadmapMock />,
  },
  {
    key: "notes",
    label: "Mentor notes",
    crumb: "mentor notes",
    face: "curious",
    line: "I keep track of what trips you up, and bring it back later.",
    mock: <MentorNotesMock />,
  },
  {
    key: "lesson",
    label: "Lessons",
    crumb: "lesson",
    face: "teaching",
    line: "Read this one. I'm here if a section doesn't land.",
    mock: <LessonMock />,
  },
  {
    key: "quiz",
    label: "Quiz",
    crumb: "practice",
    face: "concern",
    line: "Wrong — but usefully wrong. Here's why that one felt right.",
    mock: <QuizMock />,
  },
  {
    key: "code",
    label: "Code review",
    crumb: "challenge",
    face: "focus",
    line: "It works and it costs you. Line 3 is the problem.",
    mock: <CodeMock />,
  },
  {
    key: "community",
    label: "Ask a human",
    crumb: "messages",
    face: "encouraging",
    line: "Still stuck? Ask under the lesson, or message a friend.",
    mock: <CommunityMock />,
  },
]

/** Dwell per scene. Shared with the CSS drain bar via `--tour-dur`, so the timer
 *  and the indicator cannot drift apart. */
const SCENE_MS = 5200
const CHAR_MS = 20
/** Must match `.scene-out`'s duration in globals.css, or the outgoing copy is
 *  either unmounted mid-fade or left sitting on top of the new scene. */
const SCENE_OUT_MS = 420

export function HeroTour({ className = "" }: { className?: string }) {
  const ref = useRef<HTMLDivElement>(null)
  const inView = useInView(ref, { rootMargin: "0px" })
  const reduced = useReducedMotion()

  const [i, setI] = useState(0)
  const [typed, setTyped] = useState("")
  const [paused, setPaused] = useState(false)

  const scene = SCENES[i]

  // Advance. Held when off-screen (nothing to watch), when paused, and never started
  // under reduced motion — an auto-rotating panel is itself the kind of unrequested
  // motion that setting asks us to stop. The rail stays clickable either way, so
  // reduced-motion visitors can still walk the whole tour by hand.
  useEffect(() => {
    if (reduced || paused || !inView) return
    const t = setTimeout(() => setI((n) => (n + 1) % SCENES.length), SCENE_MS)
    return () => clearTimeout(t)
  }, [i, reduced, paused, inView])

  // ── Crossfade bookkeeping ────────────────────────────────────────────────
  // Hold the scene we just left so it can animate OUT while the new one animates
  // in. Without this the old panel is unmounted on the same frame the new one
  // mounts, i.e. a hard cut — and because this tour advances itself every 5.2s,
  // that cut is precisely where the eye already is.
  const shownRef = useRef(i)
  const [outgoing, setOutgoing] = useState<number | null>(null)
  useEffect(() => {
    if (shownRef.current === i) return
    const from = shownRef.current
    shownRef.current = i
    // Reduced motion gets a plain swap: crossfading is itself motion, and CSS has
    // already disabled both halves.
    if (reduced) return
    setOutgoing(from)
    const t = setTimeout(() => setOutgoing(null), SCENE_OUT_MS)
    return () => clearTimeout(t)
  }, [i, reduced])

  // ── Lucy's settle ────────────────────────────────────────────────────────
  // A short dip-and-recover on her figure each time the scene turns, so the pose
  // crossfade reads as HER changing stance rather than one image dissolving into
  // another. It is a transition, not a keyframe animation, precisely because it has
  // to restart mid-flight when a visitor clicks through the rail quickly — a
  // keyframed version would need a remount, and remounting kills LucyExpression's
  // own crossfade.
  const [settling, setSettling] = useState(false)
  useEffect(() => {
    if (reduced) return
    setSettling(true)
    const t = setTimeout(() => setSettling(false), 130)
    return () => clearTimeout(t)
  }, [i, reduced])

  // Type Lucy's line for the current scene.
  useEffect(() => {
    if (reduced) {
      setTyped(scene.line)
      return
    }
    setTyped("")
    let idx = 0
    let timer: ReturnType<typeof setTimeout>
    const tick = () => {
      idx += 1
      setTyped(scene.line.slice(0, idx))
      if (idx < scene.line.length) timer = setTimeout(tick, CHAR_MS)
    }
    timer = setTimeout(tick, 260)
    return () => clearTimeout(timer)
  }, [scene.line, reduced])

  const caret = typed.length < scene.line.length ? <span className="type-caret ml-0.5" /> : null

  /* Her line. Re-keyed per scene so `animate-rise` re-fires — the words being retyped
     is not enough on its own; the bubble has to arrive as a new utterance. */
  const bubble = (
    <div key={scene.key} className="animate-rise relative">
      {/* `min-h` covers two lines: without it the bubble grows from one line to two
          mid-type, which nudges everything above it on every single scene. */}
      <p className="min-h-[52px] rounded-2xl border border-primary/15 bg-primary/10 px-3.5 py-2.5 text-[11px] sm:text-xs leading-snug text-on-surface/90">
        {typed}
        {caret}
      </p>
      {/* The tail is what makes this a line SPOKEN by the figure below rather than a
          caption floating near it. Rotated square, same translucent fill, so it
          composites over the page exactly as the bubble body does. */}
      <span
        aria-hidden
        className="hidden md:block absolute -bottom-[6px] right-10 w-3 h-3 rotate-45 rounded-[2px] border-b border-r border-primary/15 bg-primary/10"
      />
    </div>
  )

  /* Wrapper around the figure, never around LucyExpression's internals: it owns the
     per-scene settle, while the component inside owns the pose crossfade. The two
     durations are asymmetric on purpose — she dips quickly and recovers slowly, which
     is what makes it read as weight rather than a bounce. */
  const lucy = (px: number) => (
    <div
      className={`transition-transform ease-[cubic-bezier(0.22,1,0.36,1)] ${
        settling ? "duration-150 translate-y-2 scale-[0.985]" : "duration-[720ms] translate-y-0 scale-100"
      }`}
    >
      <LucyExpression expression={scene.face} size={px} />
    </div>
  )

  return (
    // NO card on this wrapper. It is a layout container only — the window below carries
    // the single surface, and Lucy sits on the page beside it.
    <div ref={ref} className={`text-left ${className}`}>
      {/* ── Lucy on phones ─────────────────────────────────────────────── */}
      {/* Above the window, not inside it, and small: a 375px screen cannot spare a
          200px column, but it can spare 68px of her beside her line. */}
      {/* Mirrored to match desktop: line on the left, Lucy on the right. The two
          breakpoints must agree on which side she is on, or she appears to jump across
          the hero when a phone is rotated. */}
      <div className="md:hidden flex items-end gap-3 mb-3 px-0.5">
        <div className="flex-1 min-w-0 pb-1">{bubble}</div>
        <div className="shrink-0">{lucy(68)}</div>
      </div>

      <div className="flex items-end gap-2 xl:gap-4">
        {/* ── The app window ───────────────────────────────────────────── */}
        {/* ONE box, and no outline on it. `glass-card`'s flat green border and the later
            `beam-border` gradient ring were both removed — at this size either one reads
            as a drawn edge. Separation comes from `glass-slab`'s top-lip highlight and
            shadow alone. Internal structure is hairlines, never nested boxes. */}
        <div className="glass-slab rounded-3xl overflow-hidden flex-1 min-w-0">
          {/* ── Title bar ────────────────────────────────────────────── */}
          {/* Hairline only — no background tint. A tinted bar plus a border made this
              read as a separate strip stacked on the panel rather than part of it.
              The dots replaced Lucy's avatar + name, which duplicated the figure
              standing outside and made the window look like her chat widget. */}
          <div className="flex items-center gap-3 px-4 sm:px-5 py-3 border-b border-white/[0.06]">
            <span aria-hidden className="flex gap-1.5 shrink-0">
              <span className="w-2.5 h-2.5 rounded-full bg-on-surface-variant/15" />
              <span className="w-2.5 h-2.5 rounded-full bg-on-surface-variant/15" />
              <span className="w-2.5 h-2.5 rounded-full bg-primary/30" />
            </span>

            <span
              key={scene.crumb}
              className="animate-fade ml-auto font-['JetBrains_Mono'] text-[10px] text-primary/80 border border-primary/20 bg-primary/8 rounded-full px-2.5 py-1 shrink-0 truncate max-w-[52%]"
            >
              praxis924 / {scene.crumb}
            </span>

            {/* Pause is not decoration: this panel is the first thing on the page and it
                moves on its own. Anyone who wants to actually read a scene needs a way to
                stop it, and a hover-to-pause would be undiscoverable and useless on touch. */}
            <button
              type="button"
              onClick={() => setPaused((p) => !p)}
              aria-label={paused ? "Resume tour" : "Pause tour"}
              className="shrink-0 w-7 h-7 rounded-full border border-outline-variant/20 text-on-surface-variant/60 hover:text-primary hover:border-primary/30 transition-colors flex items-center justify-center"
            >
              {paused ? <Play className="w-3 h-3" /> : <Pause className="w-3 h-3" />}
            </button>
          </div>

          {/* ── Stage ────────────────────────────────────────────────── */}
          {/* FIXED height. The seven mocks differ in content length, and an auto-height
              stage would make the hero jump on every scene change — the exact pumping the
              old terminal did on every loop restart.
              `relative` + absolutely-stacked children: the two scenes must occupy the
              same box during the crossfade. In normal flow they would sit side by side
              and the stage would visibly double in width mid-transition. */}
          <div className="relative h-[320px] sm:h-[352px]">
            {outgoing !== null && (
              <div key={`out-${SCENES[outgoing].key}`} className="scene-out absolute inset-0 p-3.5 sm:p-4">
                {SCENES[outgoing].mock}
              </div>
            )}
            {/* `key` remounts on scene change, which is what re-fires `scene-in` and the
                staggered children inside the mock. */}
            <div key={scene.key} className="scene-in absolute inset-0 p-3.5 sm:p-4">
              {scene.mock}
            </div>
          </div>

          {/* ── Scene rail ───────────────────────────────────────────── */}
          <div className="border-t border-white/[0.06] px-3 sm:px-4 py-2.5">
            <div className="flex gap-1.5 overflow-x-auto">
              {SCENES.map((s, n) => {
                const on = n === i
                return (
                  <button
                    key={s.key}
                    type="button"
                    onClick={() => {
                      setI(n)
                      setPaused(true)
                    }}
                    aria-current={on ? "step" : undefined}
                    className={`group shrink-0 flex flex-col gap-1.5 rounded-lg px-2.5 py-1.5 transition-colors ${
                      on ? "bg-primary/10" : "hover:bg-on-surface-variant/5"
                    }`}
                  >
                    <span
                      className={`text-[10px] whitespace-nowrap ${
                        on ? "text-primary font-bold" : "text-on-surface-variant/45 group-hover:text-on-surface-variant/70"
                      }`}
                    >
                      {s.label}
                    </span>
                    {/* Drain bar under the active scene only. Re-keyed per scene so the
                        animation restarts; duration is fed from the same constant as the
                        advance timer. */}
                    <span className="h-0.5 w-full rounded-full bg-on-surface-variant/10 overflow-hidden">
                      {on && !paused && (
                        <span
                          key={`${s.key}-${i}`}
                          className="tour-fill block h-full w-full rounded-full bg-primary"
                          style={{ "--tour-dur": `${SCENE_MS}ms` } as React.CSSProperties}
                        />
                      )}
                      {on && paused && <span className="block h-full w-full rounded-full bg-primary/40" />}
                    </span>
                  </button>
                )
              })}
            </div>
          </div>
        </div>

        {/* ── Lucy on desktop, OUTSIDE the window ──────────────────────── */}
        {/* On the RIGHT (owner, 2026-08-13), and reordered in the JSX rather than
            flipped with `flex-row-reverse` so DOM order still matches reading order —
            a visual-only flip would have a screen reader meet her line before the
            window it refers to. */}
        {/* `items-end` on the row + no bottom padding here: she stands on the same
            baseline as the window's lower edge, which is what sells "beside it"
            instead of "floating next to it". */}
        {/* `md`, not `lg`: the old inner Lucy column also started at md, so the window's
            remaining width at 768px is already proven. The column stays ≥190px because
            her widest pose (`teaching`, ratio 0.793) is 182px at 230px tall — a narrower
            column would let her overflow into the window. */}
        <div className="hidden md:flex w-[190px] xl:w-[220px] shrink-0 flex-col items-center">
          {/* Her name goes ABOVE the bubble, not under her feet. Below, it became part of
              the column's box and lifted her ~35px off the window's baseline, which is
              exactly the "floating beside it" the outside-placement is meant to avoid. */}
          <p className="mb-1.5 text-center text-[10px] leading-tight text-on-surface-variant/45">
            <span className="text-on-surface-variant/70 font-bold">Lucy</span> — your mentor, from day one
          </p>
          <div className="w-full pb-4">{bubble}</div>
          {lucy(230)}
        </div>
      </div>
    </div>
  )
}

export default HeroTour
