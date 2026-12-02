// Copyright © 2026 Jayant Singh <jayantsingh924@gmail.com>. Proprietary — see LICENSE.
"use client"

import { useCallback, useEffect, useRef, useState, type ReactNode } from "react"
import {
  BookOpen,
  CheckCircle2,
  Code2,
  ListChecks,
  MessageSquare,
  PhoneCall,
  Sparkles,
  TrendingUp,
  Users,
} from "lucide-react"
import { useInView, useIsoLayoutEffect, useReducedMotion } from "../../../components/motion/use-motion"
import { TiltPanel } from "../../../components/motion/tilt-panel"
import { CutReveal } from "../../../components/motion/cut-reveal"
import {
  ChatMock,
  CodeMock,
  CommunityMock,
  InterviewMock,
  LessonMock,
  ProgressMock,
  QuizMock,
  SHIPS_TODAY,
} from "./app-mocks"

/**
 * "What you actually get" — the feature view, below the hero tour.
 *
 * The hero tour plays the JOURNEY in order (onboarding → roadmap → … ). This is the
 * same product indexed the other way: by the problem you arrived with. Each tab opens
 * with the learner's own complaint, then shows the surface that answers it —
 * recognition first, feature second, because a feature list does not make anyone feel
 * understood.
 *
 * Mocks come from app-mocks.tsx, shared with the hero tour, so a surface is defined
 * once and cannot drift between the two places the page shows it.
 */

type Tab = {
  key: string
  label: string
  icon: ReactNode
  /** The learner's problem, first person. */
  problem: string
  /** What Praxis does about it. */
  answer: string
  mock: ReactNode
}

const TABS: readonly Tab[] = [
  {
    key: "lucy",
    label: "Lucy, your mentor",
    icon: <Sparkles className="w-4 h-4" />,
    problem: "“Nobody can tell me why I keep making the same mistake.”",
    answer:
      "Lucy grounds herself in the lesson you're on, cites the section she used, and connects today's error to the one you made last week. She won't hand over the answer — she makes you say why it works.",
    mock: <ChatMock />,
  },
  {
    key: "lessons",
    label: "Lessons",
    icon: <BookOpen className="w-4 h-4" />,
    problem: "“I read three tutorials and still can't explain it.”",
    answer:
      "Every lesson is four sections — explanation, in practice, key principles, summary — reviewed and scored before it reaches you, with its sources cited.",
    mock: <LessonMock />,
  },
  {
    key: "practice",
    label: "Graded practice",
    icon: <ListChecks className="w-4 h-4" />,
    problem: "“Quizzes tell me I'm wrong, not why.”",
    answer:
      "Ten graded exercises per lesson. Get one wrong and you get the reasoning — including why the answer you picked was tempting.",
    mock: <QuizMock />,
  },
  {
    key: "code",
    label: "Code review",
    icon: <Code2 className="w-4 h-4" />,
    problem: "“It passed the tests. Is it actually good?”",
    answer:
      "Write real code and get a line-level review: what works, what it costs you, and the specific change that fixes it.",
    mock: <CodeMock />,
  },
  {
    key: "interview",
    label: "Mock interview",
    icon: <PhoneCall className="w-4 h-4" />,
    problem: "“I know the material but freeze in interviews.”",
    answer:
      "A full mock interview that adapts to your answers, then scores it /100 and breaks it down the way a real debrief reads.",
    mock: <InterviewMock />,
  },
  {
    key: "progress",
    label: "Progress",
    icon: <TrendingUp className="w-4 h-4" />,
    problem: "“I've been studying for months. Am I ready?”",
    answer:
      "Completion, accuracy and streak from what you actually did — plus the weak area to attack next. No participation trophies.",
    mock: <ProgressMock />,
  },
  {
    key: "community",
    label: "Ask a human",
    icon: <Users className="w-4 h-4" />,
    problem: "“I'm stuck at 1am with nobody to ask.”",
    answer:
      "Open a discussion under the exact lesson that broke you and reply to anyone else who's there — or message someone who follows you back.",
    mock: <CommunityMock />,
  },
]

const AUTO_MS = 7200

export function ProductShowcase() {
  const [active, setActive] = useState(0)
  const [pinned, setPinned] = useState(false)
  const ref = useRef<HTMLDivElement>(null)
  const inView = useInView(ref, { rootMargin: "-12%" })
  const reduced = useReducedMotion()

  // Which way the panel should enter from. A ref, not state: it is read during the
  // same render in which `active` changes, and state would need a second render to
  // take effect — the panel would animate the wrong way once on every switch.
  const dirRef = useRef(1)

  // Auto-advance so all seven surfaces are discoverable without a click, but STOP
  // permanently once the visitor picks a tab — a rotation that keeps yanking the panel
  // away from a deliberate choice is actively hostile. Paused off-screen, and never
  // started under reduced motion.
  useEffect(() => {
    if (pinned || reduced || !inView) return
    const t = setTimeout(() => {
      // Always "forward", including the wrap from last back to first: the rotation
      // reads as one continuous direction, so entering from the left on the wrap
      // would be the only backwards-feeling step in the loop.
      dirRef.current = 1
      setActive((i) => (i + 1) % TABS.length)
    }, AUTO_MS)
    return () => clearTimeout(t)
  }, [active, pinned, reduced, inView])

  // ── Sliding indicator (ported from 21st.dev Tabs, ddoemonn) ──────────────
  // Measure the active tab's box and let CSS transition the indicator to it.
  // Three details came from that component and all three matter:
  //   1. an isomorphic LAYOUT effect, so the first measurement lands before paint;
  //   2. a `ready` flag, so the indicator is invisible until measured — otherwise
  //      it flies in from (0,0) on first render;
  //   3. a ResizeObserver on the rail, so the indicator follows when the layout
  //      reflows (breakpoint change, font swap, the rail scrolling on a phone).
  // Both axes are measured because the rail is a row on phones and a column at lg.
  const railRef = useRef<HTMLDivElement>(null)
  const tabRefs = useRef<(HTMLButtonElement | null)[]>([])
  const [ind, setInd] = useState({ x: 0, y: 0, w: 0, h: 0, ready: false })

  useIsoLayoutEffect(() => {
    const node = tabRefs.current[active]
    const rail = railRef.current
    if (!node || !rail) return

    const read = () =>
      setInd((prev) =>
        prev.x === node.offsetLeft &&
        prev.y === node.offsetTop &&
        prev.w === node.offsetWidth &&
        prev.h === node.offsetHeight &&
        prev.ready
          ? prev // bail out rather than setState with an identical object
          : { x: node.offsetLeft, y: node.offsetTop, w: node.offsetWidth, h: node.offsetHeight, ready: true },
      )

    read()
    const ro = new ResizeObserver(read)
    ro.observe(rail)
    return () => ro.disconnect()
  }, [active])

  const choose = useCallback((i: number) => {
    setActive((prev) => {
      dirRef.current = i < prev ? -1 : 1
      return i
    })
    setPinned(true)
  }, [])

  // Full tablist keyboard contract: arrows wrap, Home/End jump to the ends.
  // Home/End came from the 21st component and is genuinely expected of
  // role="tablist" — with seven tabs, arrowing from the last to the first is six
  // keystrokes otherwise.
  const onKeyDown = (e: React.KeyboardEvent) => {
    const { key } = e
    if (key === "Home") {
      e.preventDefault()
      choose(0)
      return
    }
    if (key === "End") {
      e.preventDefault()
      choose(TABS.length - 1)
      return
    }
    const delta = key === "ArrowDown" || key === "ArrowRight" ? 1 : key === "ArrowUp" || key === "ArrowLeft" ? -1 : 0
    if (!delta) return
    e.preventDefault()
    choose((active + delta + TABS.length) % TABS.length)
  }

  const tab = TABS[active]

  return (
    <section id="product" ref={ref} className="relative py-16 sm:py-24 fade-in-up scroll-mt-20">
      <div className="max-w-[1180px] mx-auto px-4 sm:px-6">
        <div className="text-center mb-10 sm:mb-14">
          <p className="inline-flex items-center gap-3 font-['JetBrains_Mono'] text-[10px] uppercase tracking-[0.3em] text-primary mb-4">
            <span className="h-px w-5 sm:w-8 bg-gradient-to-r from-transparent to-primary/70" />
            What you actually get
            <span className="h-px w-5 sm:w-8 bg-gradient-to-l from-transparent to-primary/70" />
          </p>
          <h2 className="font-['Geist'] text-3xl sm:text-4xl font-bold tracking-tight mb-4 justify-center">
            <CutReveal text="See all of it" className="text-on-surface justify-center" />{" "}
            <CutReveal
              text="before you sign up."
              delay={180}
              className="text-gradient-bright bg-[length:200%_auto] animate-gradient-x justify-center"
            />
          </h2>
          <p className="text-on-surface-variant max-w-xl mx-auto text-sm sm:text-base">
            Seven surfaces, one loop. Pick whichever one sounds like your week.
          </p>
        </div>

        <div className="grid lg:grid-cols-[286px_1fr] gap-6 lg:gap-8">
          {/* ── Tab rail ─────────────────────────────────────────────────
              Horizontally scrollable on phones: seven labels cannot stack into a
              375px column without becoming a wall of buttons. */}
          <div
            role="tablist"
            aria-label="Product surfaces"
            onKeyDown={onKeyDown}
            ref={railRef}
            className="relative flex lg:flex-col gap-2 overflow-x-auto lg:overflow-visible pb-2 lg:pb-0 -mx-4 px-4 lg:mx-0 lg:px-0"
          >
            {/* ONE highlight that travels between tabs, rather than a background on
                each active button. The buttons are transparent now — two highlights
                (a static one plus a sliding one) read as a rendering bug. */}
            <span
              aria-hidden
              className="tab-indicator absolute rounded-xl border border-primary/35 bg-primary/10 tab-glow pointer-events-none"
              style={{
                left: ind.x,
                top: ind.y,
                width: ind.w,
                height: ind.h,
                opacity: ind.ready ? 1 : 0,
              }}
            />

            {TABS.map((t, i) => {
              const on = i === active
              return (
                <button
                  key={t.key}
                  role="tab"
                  id={`showcase-tab-${t.key}`}
                  aria-selected={on}
                  aria-controls={`showcase-panel-${t.key}`}
                  tabIndex={on ? 0 : -1}
                  onClick={() => choose(i)}
                  ref={(node) => {
                    tabRefs.current[i] = node
                  }}
                  className={`shrink-0 lg:shrink relative z-10 group flex items-center gap-3 rounded-xl px-4 py-3 text-left transition-colors duration-300 ${
                    on ? "text-on-surface" : "text-on-surface-variant/65 hover:text-on-surface"
                  }`}
                >
                  <span
                    className={`shrink-0 transition-transform duration-300 ${
                      on ? "text-primary scale-110" : "text-on-surface-variant/40 group-hover:text-primary/70"
                    }`}
                  >
                    {t.icon}
                  </span>
                  <span className="text-sm font-bold whitespace-nowrap lg:whitespace-normal">{t.label}</span>

                  {/* Dwell indicator, pinned to the active tab's bottom edge. Fed the
                      same constant as the advance timer so they cannot disagree. */}
                  {on && !pinned && !reduced && (
                    <span
                      key={`fill-${t.key}-${active}`}
                      className="tour-fill absolute bottom-0 left-0 h-[2px] w-full rounded-full bg-primary/70"
                      style={{ "--tour-dur": `${AUTO_MS}ms` } as React.CSSProperties}
                    />
                  )}
                </button>
              )
            })}
          </div>

          {/* ── Panel ────────────────────────────────────────────────────
              TiltPanel adds a slight lean toward the cursor on fine pointers only —
              it no-ops on touch, where a tilting card just feels like the page is
              wobbling while you try to scroll past it. */}
          <TiltPanel max={4} glare className="glass-slab rounded-3xl">
            <div
              role="tabpanel"
              id={`showcase-panel-${tab.key}`}
              aria-labelledby={`showcase-tab-${tab.key}`}
              className="p-5 sm:p-7"
            >
              {/* Remounting on `key` is what re-fires the entrance animation and the
                  staggered children inside the mock on every switch. The panel enters
                  from the side you came FROM (ported from 21st.dev Tabs), so moving
                  down the rail and moving up it feel different. */}
              <div key={tab.key} className={dirRef.current < 0 ? "panel-back" : "panel-fwd"}>
                <div className="flex items-start gap-3 mb-2">
                  <span className="font-['Geist'] text-3xl leading-none text-primary/30 select-none" aria-hidden>
                    “
                  </span>
                  <p className="text-base sm:text-lg font-bold text-on-surface leading-snug pt-1">
                    {tab.problem.replace(/^“|”$/g, "")}
                  </p>
                </div>
                <p className="text-sm text-on-surface-variant/80 leading-relaxed mb-5 max-w-2xl">{tab.answer}</p>

                {/* Fixed stage height so switching tabs never reflows the page. */}
                <div className="h-[262px] sm:h-[284px]">{tab.mock}</div>
              </div>
            </div>
          </TiltPanel>
        </div>

        <p className="flex items-center justify-center gap-2 text-center mt-8 text-xs text-on-surface-variant/45">
          <CheckCircle2 className="w-3.5 h-3.5 text-primary/60 shrink-0" />
          {SHIPS_TODAY}
        </p>
      </div>
    </section>
  )
}

export default ProductShowcase
