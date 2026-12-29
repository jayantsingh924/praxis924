// Copyright © 2026 Jayant Singh <jayantsingh924@gmail.com>. Proprietary — see LICENSE.
"use client"

// The landing page's interactive half. Split out of app/page.tsx so that page can
// stay a server component: `export const metadata` and the JSON-LD it emits are
// server-only, and a "use client" page can declare neither.

import { useEffect, useRef, useState, type ReactNode } from "react"
import Link from "next/link"
import { useAuthStore } from "@/shared/session/use-auth-store"
import { BlogPreview } from "@/domains/marketing/components/blog-preview"
import type { PostCard } from "@/domains/marketing/blog/types"
import { FAQS } from "./landing-faqs"
// Shared with /about and the Organization JSON-LD — see the note in domains/marketing/lib/team.ts.
import { BUILDERS } from "@/domains/marketing/lib/team"
// Shared public chrome — the header, footer and ambient backdrop this page uses
// are the SAME components /about, /blog, /contact and the legal pages use. This
// page used to own bespoke copies of all three; that is what let them drift.
import { SiteHeader, SiteFooter, AuroraBackdrop } from "@/shared/layout/site-chrome"
// Shared motion layer — dependency-free; see globals.css for the CSS half.
import { Reveal } from "@/shared/motion/reveal"
import { CutReveal } from "@/shared/motion/cut-reveal"
import { usePointerRatio, useReducedMotion } from "@/shared/motion/use-motion"
import { useGlassSpotlight } from "@/shared/motion/use-glass-spotlight"
// Landing-specific motion content (not reused elsewhere, so it stays local).
import { Typewriter } from "./landing/typewriter"
// import { HeroTour } from "./landing/hero-tour" // Product tour temporarily hidden — see the commented block below.
import { HeroIntroVideo } from "./landing/hero-intro-video"
import { ProductShowcase } from "./landing/product-showcase"
import { ToolMarquee } from "./landing/tool-marquee"
import {
  ArrowRight,
  Terminal,
  BookOpen,
  PhoneCall,
  Code2,
  ChevronRight,
  Sparkles,
  Route,
  Smartphone,
  BellRing,
  Users,
} from "lucide-react"

// ── Data ────────────────────────────────────────────────────────
// Design ruling (docs/product/design-benchmark-chai-visual.md): the page sells
// ONE idea — a mentor that knows what you know — and each screen has one
// dominant action. Copy stays short; deeper capability reveals happen
// progressively down-page, never in the hero.
const HOW_IT_WORKS = [
  {
    step: "01",
    icon: <BookOpen className="w-6 h-6 text-primary" />,
    title: "Learn",
    body: "Pick a technology. Praxis builds a structured path from basics to advanced — every lesson reviewed and scored before you ever see it.",
    tag: "A real curriculum",
  },
  {
    step: "02",
    icon: <Code2 className="w-6 h-6 text-secondary" />,
    title: "Practice",
    body: "Every exercise is graded with line-level feedback, not just pass/fail. When you're wrong, you find out exactly why — and what to do about it.",
    tag: "Feedback that explains",
  },
  {
    step: "03",
    icon: <PhoneCall className="w-6 h-6 text-tertiary" />,
    title: "Prove",
    body: "A full mock interview that adapts to your answers and ends with a /100 score, broken down the way a real debrief reads.",
    tag: "Scored /100",
  },
]

const PLATFORM_FEATURES = [
  {
    icon: <Route className="w-6 h-6 text-primary" />,
    title: "A personal roadmap",
    body: "Stop guessing what to learn next. Follow an ordered path built for the level you're targeting — and let it adapt as you go.",
    cta: "See roadmaps",
    href: "/journey",
  },
  {
    icon: <Smartphone className="w-6 h-6 text-secondary" />,
    title: "Install it like an app",
    body: "A full PWA — add it to your home screen on phone or desktop. No app store, no download wait.",
    cta: "Start free",
    href: "/register",
  },
  {
    icon: <BellRing className="w-6 h-6 text-tertiary" />,
    title: "Quiet reminders",
    body: "Opt in to web push and get a nudge when you've drifted. You control it; turn it off any time.",
    cta: "Create an account",
    href: "/register",
  },
  {
    icon: <Users className="w-6 h-6 text-primary" />,
    title: "A small, real community",
    body: "Follow people, message mutuals, ask questions under any lesson. It's small today — we're honest about that.",
    cta: "Meet the people",
    href: "/messages",
  },
]

// Rotating tail of the hero `<h1>`. The FIRST entry is what crawlers and no-JS
// visitors read as the whole headline, so it has to be the strongest claim and a
// complete sentence on its own — see the SEO note in landing/typewriter.tsx.
// Every line must be something the product genuinely does; a headline that rotates
// through aspirations is a promise broken on first login.
//
// "that" is NOT in these phrases. It is passed to <Typewriter> as its `prefix`, so
// it sits at the START OF THE SECOND LINE in white while only the rotating words are
// green — highlighting a word that never changes tells the eye the wrong thing about
// what is being animated. The full h1 still reads as one sentence:
// "Learn with an AI mentor / that knows what you know."
//
// Kept deliberately SHORT and close in length (17–22 chars). The rotating line sits
// at display size, so a long phrase wraps to three lines on a phone; the grid in
// typewriter.tsx then reserves that worst case for every phrase and leaves a band of
// dead space above the CTAs. Short, even-length phrases keep the reserved box tight.
const HERO_PHRASES = [
  "knows what you know.",
  "reviews your code.",
  "runs mock interviews.",
  "builds your path.",
] as const

// NB the nav model lives in shared/layout/site-chrome.tsx, not here — it is shared
// with every other public page, and its in-page anchor (#platform) is rewritten to
// `/#platform` automatically when that header renders anywhere other than this page.

// ── Small presentational helpers ────────────────────────────────
/** Decorated section eyebrow — flanking hairlines that fade into the accent. */
function Eyebrow({ children }: { children: ReactNode }) {
  return (
    <p className="inline-flex items-center gap-3 font-['JetBrains_Mono'] text-[10px] uppercase tracking-[0.3em] text-primary mb-4">
      <span className="h-px w-5 sm:w-8 bg-gradient-to-r from-transparent to-primary/70" />
      {children}
      <span className="h-px w-5 sm:w-8 bg-gradient-to-l from-transparent to-primary/70" />
    </p>
  )
}

// ── Component ────────────────────────────────────────────────────
export default function LandingPage({ latestPosts }: { latestPosts: PostCard[] }) {
  const [openFaq, setOpenFaq] = useState<number | null>(null)

  // Auth-aware in-page CTAs (the hero button and the mobile sticky bar; the
  // header's own CTA is handled inside SiteHeader). Read from the
  // localStorage-backed store, but gate behind `mounted` so the server render
  // and the client's first paint match (#418).
  const token = useAuthStore((s) => s.token)
  const role = useAuthStore((s) => s.user?.role)
  const [authMounted, setAuthMounted] = useState(false)
  useEffect(() => { setAuthMounted(true) }, [])
  const loggedIn = authMounted && !!token
  const appHref = role === "admin" ? "/admin/dashboard" : "/dashboard"

  // Hero pointer parallax. The aurora glows drift slightly with the cursor, which
  // is what makes the hero feel like it has depth rather than being a flat gradient.
  // Written as CSS custom properties so the handler never re-renders the hero —
  // pointermove fires far too often for state.
  //
  // TWO refs, and the split matters: the pointer is TRACKED over the hero section
  // (`heroRef` — that is the region whose geometry the -0.5…0.5 ratio is relative
  // to), but the properties are WRITTEN to the backdrop wrapper (`backdropRef`),
  // which now lives at the page root rather than inside the hero. `.pointer-drift`
  // reads them via inheritance, so they have to be set on an ancestor of the glow
  // layers; setting them on the hero would no longer reach the backdrop at all.
  const heroRef = useRef<HTMLElement>(null)
  const backdropRef = useRef<HTMLDivElement>(null)
  const reducedMotion = useReducedMotion()
  const pointer = usePointerRatio(heroRef, !reducedMotion)
  useEffect(() => {
    if (reducedMotion) return
    const el = backdropRef.current
    if (!el) return
    let frame = 0
    const loop = () => {
      const { x, y } = pointer.current
      el.style.setProperty("--pointer-dx", `${(x * 46).toFixed(1)}px`)
      el.style.setProperty("--pointer-dy", `${(y * 28).toFixed(1)}px`)
      frame = requestAnimationFrame(loop)
    }
    frame = requestAnimationFrame(loop)
    return () => cancelAnimationFrame(frame)
  }, [pointer, reducedMotion])

  // Mobile sticky CTA — reveal once the visitor has scrolled past the hero, so
  // it reinforces (rather than duplicates) the hero's call to action.
  const [showStickyCta, setShowStickyCta] = useState(false)
  useEffect(() => {
    const onScroll = () => setShowStickyCta(window.scrollY > 640)
    window.addEventListener("scroll", onScroll, { passive: true })
    onScroll()
    return () => window.removeEventListener("scroll", onScroll)
  }, [])

  // Cursor spotlight on every `.glass-card`. Shared with /login and /register, which
  // had each grown their own divergent copy — see the hook's own comment.
  useGlassSpotlight()

  // Drives the older `.fade-in-up` sections (the ones that predate <Reveal>). Kept
  // rather than converted en masse: both end in the same visible state, and
  // rewriting nine working sections buys no visual change.
  useEffect(() => {
    const obs = new IntersectionObserver(
      entries => entries.forEach(e => { if (e.isIntersecting) e.target.classList.add('visible') }),
      { threshold: 0.08 }
    )
    const nodes = document.querySelectorAll('.fade-in-up')
    nodes.forEach(el => obs.observe(el))
    return () => obs.disconnect()
  }, [])

  return (
    <div className="relative min-h-screen flex flex-col bg-[#0f1714] text-[#eaf2ed]">

      {/* ── Ambient backdrop ──────────────────────────────────────
          Masked grid + drifting aurora glows + motes, at hero strength.

          Mounted at the PAGE ROOT and anchored to `top-0` — deliberately not inside
          the hero section. The header is `sticky`, so it occupies flow space *above*
          the hero; a backdrop that starts at the hero therefore begins below the
          header and leaves the nav sitting on bare page colour, with a hard seam
          where the hero starts. Anchored here it runs underneath the header and off
          the top of the viewport, so the header is genuinely transparent and the
          grid/aurora read continuously through it.

          The glows carry `pointer-drift`, reading the `--pointer-dx/dy` written to
          this wrapper by the rAF loop above (see the two-ref note there). */}
      <div
        ref={backdropRef}
        className="absolute inset-x-0 top-0 h-[900px] sm:h-[1080px] overflow-hidden pointer-events-none"
        aria-hidden
      >
        <AuroraBackdrop variant="hero" pointerDrift particles={26} />
      </div>

      {/* ── Header ────────────────────────────────────────────────
          Shared with every other public page (shared/layout/site-chrome.tsx).
          It owns its own auth-aware CTA, mobile sheet and scroll-progress bar. */}
      <SiteHeader />

      {/* z-10: the backdrop is a sibling in this stacking context, so the content
          has to be lifted out from behind it. */}
      <main className="relative z-10 flex-grow">

        {/* ── Hero ────────────────────────────────────────────────── */}
        {/* Tight vertical rhythm on purpose: the terminal is the page's first piece of
            proof, and it has to be VISIBLE on landing rather than a scroll away. Every
            gap above it — hero padding, badge margin, subhead margin — was trimmed to
            buy that, which is worth more than breathing room nobody sees. */}
        <section ref={heroRef} className="relative pt-8 pb-14 sm:pt-10 sm:pb-16 lg:pt-14 lg:pb-20">
          {/* Centered, single-column hero. One column rather than the previous
              text-left / preview-right split: the page sells ONE idea, and a split
              hero forces the eye to choose between the headline and a screenshot.
              The preview cards moved to their own section below, where they get full
              width instead of being squeezed into six columns. */}
          <div className="relative max-w-[880px] mx-auto px-4 sm:px-6 text-center flex flex-col items-center">
            {/* Badge. Replaces the old "For developers" eyebrow AND the microcopy that
                used to sit under the CTAs — both said a version of this, and saying it
                once, up front, is stronger than twice. */}
            <div className="inline-flex items-center gap-2 rounded-full border border-primary/25 bg-primary/8 px-4 py-1.5 mb-5 sm:mb-6">
              <Sparkles className="w-3.5 h-3.5 text-primary shrink-0" />
              <span className="text-[11px] sm:text-xs font-medium text-primary/90">
                Free while early — no card required
              </span>
            </div>

            {/* min-h on the rotating line, not the h1: the phrases differ in length,
                and without reserved space every rotation reflows the CTA row below it
                — a continuous layout shift that also tanks CLS. The value steps down
                at sm because the longest phrase wraps to two lines on a phone. */}
            <h1
              className="font-['Geist'] font-bold tracking-tighter text-on-background mb-6"
              style={{ fontSize: "clamp(34px, 7.4vw, 66px)", lineHeight: 1.06 }}
            >
              {/* Word-by-word cut reveal (ported from 21st.dev). It keeps an sr-only
                  copy of the full string, so the <h1> stays intact for crawlers and
                  screen readers, and renders unparked during SSR so a JS failure
                  cannot blank the headline. */}
              <CutReveal text="Learn with an AI mentor" className="justify-center" stagger={80} />
              {/* Second line: white "that" then the rotating green. "that" is the
                  Typewriter's `prefix`, not a sibling, so the measuring ghosts size the
                  cell to include it and it never slides when they mount. */}
              <span className="block">
                <Typewriter
                  phrases={HERO_PHRASES}
                  prefix="that "
                  prefixClassName="text-on-background"
                  className="text-primary"
                />
              </span>
            </h1>

            <p className="font-['Geist'] text-base sm:text-lg text-on-surface-variant/85 mb-7 sm:mb-8 max-w-[600px] leading-relaxed">
              Praxis follows what you learn and where you struggle — then tells you exactly what to practice next.
            </p>

            <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-center gap-3 sm:gap-4 w-full sm:w-auto">
              {loggedIn ? (
                <Link href={appHref} className="cta-sheen bg-primary text-on-primary px-8 py-4 rounded-full font-bold flex items-center justify-center gap-2.5 hover:shadow-[0_0_38px_rgba(16,224,160,0.4)] transition-all active:scale-95 group">
                  Go to your dashboard
                  <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
                </Link>
              ) : (
                <Link href="/register" className="cta-sheen bg-primary text-on-primary px-8 py-4 rounded-full font-bold flex items-center justify-center gap-2.5 hover:shadow-[0_0_38px_rgba(16,224,160,0.4)] transition-all active:scale-95 group">
                  Start practising
                  <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
                </Link>
              )}
              {/* Secondary points at /learn, not at Lucy. Lucy needs an account, so a
                  "see Lucy" button would send every logged-out visitor — the entire
                  audience for this page — straight to a login wall. Browsing the
                  curriculum is the thing that actually works unauthenticated. */}
              <Link href="/learn" className="px-8 py-4 rounded-full font-bold border border-primary/20 text-on-surface hover:border-primary/45 hover:bg-primary/5 transition-all active:scale-95 flex items-center justify-center gap-2.5">
                <Terminal className="w-4 h-4 text-primary shrink-0" />
                Browse the curriculum
              </Link>
            </div>
          </div>

          {/* Replayed Lucy session, centred directly under the CTAs — the first proof
              the visitor meets, before any feature copy. */}
          {/* The tour, not a single screenshot: Lucy walks the whole loop — onboarding,
              roadmap, mentor notes, a lesson, a quiz, a code review, and asking a
              human. It is the page's main job, so it gets the width. */}
          {/* Narrated intro video directly under the CTAs: 60 seconds showing the full loop
              from career track and JD upload through lessons, progress, and community.
              Rendered from scripts/intro-video/; see hero-intro-video.tsx. */}
          <div className="relative max-w-[1060px] mx-auto px-4 sm:px-6 mt-10 sm:mt-12">
            <Reveal>
              <HeroIntroVideo />
            </Reveal>
          </div>
        </section>

        {/* Lucy's interactive tour, moved down from the hero slot when the intro video
            took it. Visitors who want more than the video can click through every
            surface here. */}
        {/* TEMPORARILY HIDDEN — the Product tour is commented out, not removed.
            To restore: uncomment this block and the `HeroTour` import at the top.
        <section aria-label="Product tour" className="relative pb-14 sm:pb-16">
          <div className="relative max-w-[1060px] mx-auto px-4 sm:px-6">
            <Reveal>
              <HeroTour />
            </Reveal>
          </div>
        </section>
        */}

        <ToolMarquee />

        {/* ── What you actually get ─────────────────────────────────
            Six real surfaces — lesson, graded practice, code review, mock
            interview, progress, community — each led by the problem it solves.

            This REPLACED a "graded workspace" block (a code editor + a score card +
            an interview-signals card). Two reasons it went: the showcase now covers
            both of those as its Code review and Mock interview tabs, and the old
            cards carried invented numbers — "↑ 12 pts from last session" is a metric
            no logged-out visitor has, on a page that promises no vanity metrics. */}
        <ProductShowcase />

        {/* ── How It Works ──────────────────────────────────────────
            Top padding trimmed: the workspace cards immediately above are this
            section's illustration, so a full section gap between them would read
            as two unrelated blocks. */}
        <section id="platform" className="pt-10 pb-16 sm:pt-14 sm:pb-24 fade-in-up scroll-mt-20">
          <div className="max-w-[1280px] mx-auto px-4 sm:px-6">
            <div className="text-center mb-12 sm:mb-16">
              <Eyebrow>How It Works</Eyebrow>
              <h2 className="font-['Geist'] text-3xl sm:text-4xl font-bold text-on-surface mb-4 tracking-tight">Learn. Practice. Prove.</h2>
              <p className="text-on-surface-variant max-w-xl mx-auto text-sm sm:text-base">Three steps, one loop — with a mentor watching how you move through it.</p>
            </div>

            <div className="relative grid grid-cols-1 md:grid-cols-3 gap-6">
              <div className="hidden md:block absolute top-[52px] left-[calc(16.67%+20px)] right-[calc(16.67%+20px)] h-px bg-gradient-to-r from-transparent via-primary/40 to-transparent" />

              {HOW_IT_WORKS.map((s, i) => (
                <div key={i} className="glass-card rounded-3xl p-6 sm:p-8 flex flex-col gap-5">
                  <div className="flex items-start justify-between">
                    <div className="w-12 h-12 rounded-xl bg-surface-container-high/60 flex items-center justify-center border border-primary/15">
                      {s.icon}
                    </div>
                    <span className="font-['JetBrains_Mono'] text-[44px] font-bold text-gradient opacity-15 leading-none select-none">{s.step}</span>
                  </div>
                  <div>
                    <h3 className="font-['Geist'] text-lg sm:text-xl font-bold text-on-surface mb-3">{s.title}</h3>
                    <p className="text-on-surface-variant text-sm leading-relaxed">{s.body}</p>
                  </div>
                  <div className="mt-auto pt-2">
                    <span className="inline-flex items-center gap-1.5 text-[10px] font-['JetBrains_Mono'] uppercase tracking-widest text-primary bg-primary/10 border border-primary/20 px-3 py-1 rounded-full">
                      <span className="w-1 h-1 rounded-full bg-primary flex-shrink-0" />
                      {s.tag}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </section>


        {/* ── The full platform ───────────────────────────────────── */}
        <section id="platform-extras" className="py-16 sm:py-24 fade-in-up scroll-mt-20">
          <div className="max-w-[1280px] mx-auto px-4 sm:px-6">
            <div className="text-center mb-12 sm:mb-16">
              <Eyebrow>The Full Platform</Eyebrow>
              <h2 className="font-['Geist'] text-3xl sm:text-4xl font-bold text-on-surface mb-4 tracking-tight">Everything around the loop.</h2>
              <p className="text-on-surface-variant max-w-2xl mx-auto text-sm sm:text-base">A roadmap so you know where to start, an app you can install, and a small community learning alongside you.</p>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
              {PLATFORM_FEATURES.map((f, i) => (
                <div key={i} className="glass-card rounded-2xl p-6 flex flex-col gap-4">
                  <div className="w-11 h-11 rounded-xl bg-surface-container-high/60 flex items-center justify-center border border-primary/15 flex-shrink-0">
                    {f.icon}
                  </div>
                  <h4 className="font-['Geist'] text-base font-bold text-on-surface">{f.title}</h4>
                  <p className="text-on-surface-variant text-sm leading-relaxed flex-grow">{f.body}</p>
                  <Link href={f.href} className="inline-flex items-center gap-1.5 text-sm font-bold text-primary hover:gap-2.5 transition-all w-fit">
                    {f.cta} <ArrowRight className="w-4 h-4" />
                  </Link>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* ── Build journal preview ───────────────────────────────── */}
        <BlogPreview posts={latestPosts} />

        {/* ── Who builds it ─────────────────────────────────────────
            Sits directly after the build journal on purpose: the journal is the
            page's claim to being built in the open, and the obvious next
            question is "by whom". Names only — no per-person email, and no
            invented split of responsibilities (see domains/marketing/lib/team.ts).

            Narrow container (880px, same as the FAQ) rather than the 1280px the
            feature grids use: two cards stretched across full width read as a
            gap with people in it. */}
        <section id="builders" className="py-16 sm:py-24 fade-in-up scroll-mt-20">
          <div className="max-w-[880px] mx-auto px-4 sm:px-6">
            <div className="text-center mb-10 sm:mb-14">
              <Eyebrow>The Builders</Eyebrow>
              <h2 className="font-['Geist'] text-3xl sm:text-4xl font-bold text-on-surface mb-4 tracking-tight">Two people build this.</h2>
              <p className="text-on-surface-variant max-w-xl mx-auto text-sm sm:text-base">
                No company behind it, no growth department — just the two of us, in the open. When you
                report something broken, one of us reads it.
              </p>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 sm:gap-6">
              {BUILDERS.map((b) => (
                <div key={b.name} className="glass-card rounded-2xl p-5 sm:p-6 flex items-center gap-4">
                  {/* Monogram, not a photo — there are none to use, and a stock
                      avatar for a real person is worse than initials. aria-hidden
                      because the name is right beside it in text. */}
                  <span
                    aria-hidden
                    className="w-14 h-14 shrink-0 rounded-full flex items-center justify-center border border-primary/20 bg-gradient-to-br from-primary/25 to-secondary/15 font-['Geist'] font-bold text-on-surface"
                  >
                    {b.initials}
                  </span>
                  {/* min-w-0 so the truncate below can actually engage — a flex
                      child defaults to min-width:auto and refuses to shrink. */}
                  <div className="min-w-0">
                    <h3 className="font-['Geist'] text-base font-bold text-on-surface truncate">{b.name}</h3>
                    <p className="mt-1 font-['JetBrains_Mono'] text-[10px] uppercase tracking-[0.2em] text-primary/80">
                      {b.role}
                    </p>
                  </div>
                </div>
              ))}
            </div>

            <p className="text-center text-sm text-on-surface-variant/70 mt-8">
              Curious how it gets built?{" "}
              <Link href="/blog" className="text-primary hover:underline underline-offset-2">
                The build journal
              </Link>{" "}
              is where the decisions get written up.
            </p>
          </div>
        </section>

        {/* ── FAQ ─────────────────────────────────────────────────── */}
        <section className="py-16 sm:py-24 fade-in-up">
          <div className="max-w-[800px] mx-auto px-4 sm:px-6">
            <div className="text-center mb-12 sm:mb-16">
              <Eyebrow>FAQ</Eyebrow>
              <h2 className="font-['Geist'] text-3xl sm:text-4xl font-bold text-on-surface tracking-tight">Honest answers.</h2>
            </div>
            <div className="space-y-3">
              {FAQS.map((faq, i) => (
                <div key={i} className="glass-card rounded-2xl overflow-hidden">
                  <button
                    className="w-full px-5 sm:px-6 py-5 flex items-center justify-between text-left gap-4"
                    onClick={() => setOpenFaq(openFaq === i ? null : i)}
                    aria-expanded={openFaq === i}
                    aria-controls={`faq-answer-${i}`}
                    id={`faq-question-${i}`}
                  >
                    <span className="font-['Geist'] font-semibold text-on-surface text-sm">{faq.q}</span>
                    <ChevronRight className={`w-4 h-4 text-primary flex-shrink-0 transition-transform duration-200 ${openFaq === i ? 'rotate-90' : ''}`} />
                  </button>
                  {openFaq === i && (
                    <div className="px-5 sm:px-6 pb-5 border-t border-outline-variant/10" id={`faq-answer-${i}`} role="region" aria-labelledby={`faq-question-${i}`}>
                      <p className="text-on-surface-variant text-sm leading-relaxed pt-4">{faq.a}</p>
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* ── CTA ─────────────────────────────────────────────────── */}
        <section className="py-16 sm:py-24 fade-in-up">
          <div className="max-w-[1280px] mx-auto px-4 sm:px-6">
            <div className="glass-card rounded-3xl p-8 sm:p-12 md:p-20 text-center relative overflow-hidden border-primary/20">
              <div className="absolute inset-0 bg-gradient-to-br from-primary/5 via-transparent to-secondary/5 pointer-events-none" />
              <div className="absolute -top-32 -right-32 w-80 h-80 rounded-full bg-primary/6 blur-3xl pointer-events-none animate-aurora" />
              <div className="absolute -bottom-32 -left-32 w-80 h-80 rounded-full bg-secondary/5 blur-3xl pointer-events-none animate-aurora-slow" />
              <div className="relative z-10">
                <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-primary/10 border border-primary/20 text-primary mb-6 sm:mb-8 font-['JetBrains_Mono'] text-[10px] uppercase tracking-widest">
                  <Sparkles className="w-3.5 h-3.5" />
                  Free to start
                </div>
                <h2 className="font-['Geist'] font-bold text-on-surface mb-6 tracking-tight max-w-2xl mx-auto" style={{ fontSize: 'clamp(28px, 5vw, 48px)' }}>
                  Your next skill starts with one lesson.
                </h2>
                <p className="text-on-surface-variant text-base sm:text-lg mb-8 sm:mb-10 max-w-xl mx-auto">
                  Pick a technology. Get a full AI-generated curriculum. Run your first graded practice session in under 5 minutes. No setup, no credit card.
                </p>
                <div className="flex flex-col sm:flex-row flex-wrap gap-3 sm:gap-4 justify-center">
                  <Link href="/register" className="w-full sm:w-auto bg-primary text-on-primary px-8 sm:px-10 py-4 rounded-xl font-bold flex items-center justify-center gap-3 hover:shadow-[0_0_30px_rgba(16,224,160,0.4)] transition-all active:scale-95 group text-base">
                    Start Practicing Free
                    <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
                  </Link>
                  <Link href="/login" className="w-full sm:w-auto glass-card px-8 sm:px-10 py-4 rounded-xl font-bold text-on-surface-variant hover:text-on-surface transition-colors text-base text-center">
                    Already have an account
                  </Link>
                </div>
                <p className="mt-8 text-xs font-['JetBrains_Mono'] text-on-surface-variant/40 uppercase tracking-widest">
                  Or help it grow — <Link href="/register" className="text-primary/70 hover:text-primary underline underline-offset-2">contribute a lesson</Link>
                </p>
              </div>
            </div>
          </div>
        </section>

      </main>

      {/* ── Footer ────────────────────────────────────────────────
          Shared with every other public page (shared/layout/site-chrome.tsx). */}
      <SiteFooter />

      {/* ── Mobile sticky CTA ───────────────────────────────────────
          Landing sits outside the (dashboard) layout, so there is no fixed
          bottom nav to clear — it anchors to bottom-0. Logged-out only, and it
          slides in only after the hero scrolls away. */}
      {!loggedIn && (
        <div
          className={`md:hidden fixed inset-x-0 bottom-0 z-40 px-4 pt-3 pb-[calc(0.75rem+env(safe-area-inset-bottom))] bg-[#0a100d]/95 backdrop-blur-md border-t border-primary/15 transition-all duration-300 ${showStickyCta ? "translate-y-0 opacity-100" : "translate-y-full opacity-0 pointer-events-none"}`}
        >
          <div className="flex items-center gap-3">
            <div className="flex-1 min-w-0">
              <p className="text-sm font-bold text-on-surface truncate">Start practicing free</p>
              <p className="text-[11px] text-on-surface-variant/60 truncate">No card · Free while we&apos;re early</p>
            </div>
            <Link href="/register" className="shrink-0 bg-primary text-on-primary px-5 py-3 rounded-xl text-sm font-bold flex items-center gap-2 active:scale-95 transition-transform">
              Get started <ArrowRight className="w-4 h-4" />
            </Link>
          </div>
        </div>
      )}
    </div>
  )
}
