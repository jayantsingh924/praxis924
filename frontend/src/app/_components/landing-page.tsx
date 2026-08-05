// Copyright © 2026 Jayant Singh <jayantsingh924@gmail.com>. Proprietary — see LICENSE.
"use client"

// The landing page's interactive half. Split out of app/page.tsx so that page can
// stay a server component: `export const metadata` and the JSON-LD it emits are
// server-only, and a "use client" page can declare neither.

import { useEffect, useState, type ReactNode } from "react"
import Link from "next/link"
import { useAuthStore } from "../../store/use-auth-store"
import { BrandLogo } from "../../components/brand-logo"
import { BlogPreview } from "../../components/blog-preview"
import { FAQS } from "./landing-faqs"
import {
  ArrowRight,
  BookOpen,
  PhoneCall,
  Code2,
  CheckCircle2,
  Workflow,
  Mail,
  Menu,
  X,
  MessageSquare,
  ChevronRight,
  Sparkles,
  UserPlus,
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
    href: "/roadmap",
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

const GROW_CARDS = [
  {
    icon: <BookOpen className="w-6 h-6 text-primary" />,
    title: "Contribute a lesson",
    body: "Know a topic cold? Write it up and submit it for review. Approved lessons join the curriculum, credited to you — help build the thing you wish existed when you were learning.",
    cta: "Start contributing",
    href: "/register",
  },
  {
    icon: <UserPlus className="w-6 h-6 text-secondary" />,
    title: "Bring a friend",
    body: "This gets better with more people using it, asking questions, and flagging what's missing. If it's helped you, the fastest way to help back is to tell someone who'd use it too.",
    cta: "Invite someone",
    href: "/register",
  },
  {
    icon: <MessageSquare className="w-6 h-6 text-tertiary" />,
    title: "Tell us what's broken",
    body: "Early means rough edges. If a lesson's wrong, a feature's confusing, or something you needed doesn't exist yet — say so. Every report gets read by an actual person.",
    cta: "Get in touch",
    href: "/contact",
  },
]

const NAV_LINKS: [string, string][] = [
  ["Platform", "#platform"],
  ["Curriculum", "#curriculum"],
  ["Pricing", "#pricing"],
  ["Blog", "/blog"],
  ["About", "/about"],
  ["Contact", "/contact"],
]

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
export default function LandingPage() {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)
  const [openFaq, setOpenFaq] = useState<number | null>(null)

  // Auth-aware header CTA. Read from localStorage-backed store, but gate behind
  // `mounted` so the server render and the client's first paint match (#418).
  const token = useAuthStore((s) => s.token)
  const role = useAuthStore((s) => s.user?.role)
  const [authMounted, setAuthMounted] = useState(false)
  useEffect(() => { setAuthMounted(true) }, [])
  const loggedIn = authMounted && !!token
  const appHref = role === "admin" ? "/admin" : "/dashboard"

  // Mobile sticky CTA — reveal once the visitor has scrolled past the hero, so
  // it reinforces (rather than duplicates) the hero's call to action.
  const [showStickyCta, setShowStickyCta] = useState(false)
  useEffect(() => {
    const onScroll = () => setShowStickyCta(window.scrollY > 640)
    window.addEventListener("scroll", onScroll, { passive: true })
    onScroll()
    return () => window.removeEventListener("scroll", onScroll)
  }, [])

  useEffect(() => {
    const cards = document.querySelectorAll('.glass-card') as NodeListOf<HTMLElement>
    const cleanups: Array<() => void> = []
    cards.forEach(card => {
      const onMove = (e: MouseEvent) => {
        const r = card.getBoundingClientRect()
        card.style.setProperty('--mouse-x', `${e.clientX - r.left}px`)
        card.style.setProperty('--mouse-y', `${e.clientY - r.top}px`)
      }
      card.addEventListener('mousemove', onMove)
      cleanups.push(() => card.removeEventListener('mousemove', onMove))
    })
    const obs = new IntersectionObserver(
      entries => entries.forEach(e => { if (e.isIntersecting) e.target.classList.add('visible') }),
      { threshold: 0.08 }
    )
    document.querySelectorAll('.fade-in-up').forEach(el => obs.observe(el))
    return () => { cleanups.forEach(fn => fn()); document.querySelectorAll('.fade-in-up').forEach(el => obs.unobserve(el)) }
  }, [])

  return (
    <div className="min-h-screen flex flex-col bg-[#0f1714] text-[#eaf2ed]">

      {/* ── Header ──────────────────────────────────────────────── */}
      <header className="w-full sticky top-0 z-50 bg-[#0f1714]/80 backdrop-blur-md border-b border-primary/10">
        <div className="flex justify-between items-center px-4 sm:px-6 max-w-[1280px] mx-auto h-16 sm:h-20">
          <div onClick={() => window.scrollTo({ top: 0, behavior: "smooth" })}>
            <BrandLogo />
          </div>

          <nav className="hidden md:flex gap-4 lg:gap-7">
            {NAV_LINKS.map(([label, href]) => (
              <a key={label} href={href} className="text-on-surface-variant text-sm font-medium hover:text-primary transition-colors whitespace-nowrap">{label}</a>
            ))}
          </nav>

          <div className="hidden md:flex items-center gap-4">
            {loggedIn ? (
              <Link href={appHref} className="bg-primary text-on-primary px-5 py-2 rounded-lg text-sm font-bold hover:brightness-110 transition-all active:scale-95 shadow-lg shadow-primary/20">Go to Dashboard</Link>
            ) : (
              <>
                <Link href="/login" className="text-sm font-medium text-on-surface-variant hover:text-primary transition-colors">Sign In</Link>
                <Link href="/register" className="bg-primary text-on-primary px-5 py-2 rounded-lg text-sm font-bold hover:brightness-110 transition-all active:scale-95 shadow-lg shadow-primary/20">Get Started Free</Link>
              </>
            )}
          </div>

          <button className="md:hidden p-2 -mr-2 rounded-lg text-on-surface-variant hover:text-primary transition-colors" onClick={() => setMobileMenuOpen(!mobileMenuOpen)} aria-label="Toggle menu" aria-expanded={mobileMenuOpen}>
            {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
        </div>

        {mobileMenuOpen && (
          <div className="md:hidden border-t border-primary/10 bg-[#0a100d] px-6 py-6 flex flex-col gap-5 animate-slide-in-up">
            {NAV_LINKS.map(([label, href]) => (
              <a key={label} href={href} className="text-on-surface-variant text-sm font-medium hover:text-primary transition-colors" onClick={() => setMobileMenuOpen(false)}>{label}</a>
            ))}
            <div className="flex flex-col gap-3 pt-4 border-t border-outline-variant/10">
              {loggedIn ? (
                <Link href={appHref} className="bg-primary text-on-primary px-5 py-3 rounded-lg text-sm font-bold text-center hover:brightness-110 transition-all">Go to Dashboard</Link>
              ) : (
                <>
                  <Link href="/login" className="text-sm font-medium text-center text-on-surface-variant py-2">Sign In</Link>
                  <Link href="/register" className="bg-primary text-on-primary px-5 py-3 rounded-lg text-sm font-bold text-center hover:brightness-110 transition-all">Get Started Free</Link>
                </>
              )}
            </div>
          </div>
        )}
      </header>

      <main className="flex-grow">

        {/* ── Hero ────────────────────────────────────────────────── */}
        <section className="relative pt-12 pb-20 sm:pt-16 sm:pb-24 lg:pt-24 lg:pb-32 overflow-hidden">
          {/* Masked animated grid + drifting aurora glows */}
          <div className="absolute inset-0 hero-grid pointer-events-none" aria-hidden />
          <div className="absolute top-[-12%] right-[-8%] w-[70vw] max-w-[620px] aspect-square rounded-full bg-primary/10 blur-[130px] pointer-events-none animate-aurora" aria-hidden />
          <div className="absolute bottom-[-18%] left-[-12%] w-[55vw] max-w-[460px] aspect-square rounded-full bg-secondary/8 blur-[120px] pointer-events-none animate-aurora-slow" aria-hidden />
          <div className="absolute top-[28%] left-[38%] w-[42vw] max-w-[380px] aspect-square rounded-full bg-tertiary/5 blur-[130px] pointer-events-none animate-aurora" aria-hidden />

          <div className="relative max-w-[1280px] mx-auto px-4 sm:px-6 bento-grid">
            {/* Left */}
            <div className="col-span-12 lg:col-span-6 flex flex-col justify-center" style={{ opacity: 1 }}>
              <p className="font-['JetBrains_Mono'] text-[10px] sm:text-[11px] uppercase tracking-[0.25em] text-primary/80 mb-4">For developers</p>
              <h1 className="font-['Geist'] font-bold tracking-tighter text-on-background mb-6" style={{ fontSize: 'clamp(36px, 7vw, 62px)', lineHeight: 1.07 }}>
                Learn with an AI mentor<br />
                <span className="text-gradient bg-[length:200%_auto] animate-gradient-x">that knows what you know.</span>
              </h1>
              <p className="font-['Geist'] text-base sm:text-lg text-on-surface-variant/80 mb-8 sm:mb-10 max-w-lg leading-relaxed">
                Praxis follows what you learn and where you struggle — then tells you exactly what to practice next.
              </p>
              <div className="flex flex-col sm:flex-row items-start sm:items-center gap-4 sm:gap-6">
                {loggedIn ? (
                  <Link href={appHref} className="w-full sm:w-auto bg-primary text-on-primary px-8 py-4 rounded-xl font-bold flex items-center justify-center gap-3 hover:shadow-[0_0_30px_rgba(16,224,160,0.35)] transition-all active:scale-95 group">
                    Go to your dashboard
                    <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
                  </Link>
                ) : (
                  <Link href="/register" className="w-full sm:w-auto bg-primary text-on-primary px-8 py-4 rounded-xl font-bold flex items-center justify-center gap-3 hover:shadow-[0_0_30px_rgba(16,224,160,0.35)] transition-all active:scale-95 group">
                    Start free
                    <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
                  </Link>
                )}
                <Link href="/learn" className="text-sm font-bold text-on-surface-variant hover:text-primary transition-colors inline-flex items-center gap-1.5">
                  Browse the curriculum first <ChevronRight className="w-4 h-4" />
                </Link>
              </div>
              <p className="mt-6 text-[11px] sm:text-xs font-['JetBrains_Mono'] text-on-surface-variant/40 uppercase tracking-widest">
                No card · Free while we&apos;re early
              </p>
            </div>

            {/* Right — live preview */}
            <div className="col-span-12 lg:col-span-6 grid grid-cols-6 grid-rows-6 gap-3 sm:gap-4 h-[380px] sm:h-[460px] lg:h-[520px] mt-10 lg:mt-0" style={{ opacity: 1 }}>
              {/* Code editor card */}
              <div className="col-span-6 row-span-4 glass-card rounded-2xl overflow-hidden flex flex-col">
                <div className="bg-surface-container-high/50 px-4 py-2.5 border-b border-outline-variant/10 flex items-center justify-between flex-shrink-0">
                  <div className="flex gap-1.5">
                    <div className="w-2.5 h-2.5 rounded-full bg-red-500/50" />
                    <div className="w-2.5 h-2.5 rounded-full bg-yellow-500/50" />
                    <div className="w-2.5 h-2.5 rounded-full bg-green-500/50" />
                  </div>
                  <span className="text-[10px] font-['JetBrains_Mono'] text-on-surface-variant/40 hidden sm:inline">system_design_interview.py</span>
                  <span className="text-[9px] sm:text-[10px] font-['JetBrains_Mono'] text-primary/70 bg-primary/10 px-2 py-0.5 rounded inline-flex items-center gap-1">
                    <span className="w-1.5 h-1.5 rounded-full bg-primary animate-pulse" />AI Feedback
                  </span>
                </div>
                <div className="p-4 sm:p-5 font-['JetBrains_Mono'] text-[11px] sm:text-[12px] leading-relaxed select-none flex-grow overflow-hidden">
                  <div className="flex gap-3 mb-1"><span className="text-on-surface-variant/25 w-5 text-right flex-shrink-0">01</span><span><span className="text-secondary">class</span> <span className="text-primary">LoadBalancer</span>:</span></div>
                  <div className="flex gap-3 mb-1"><span className="text-on-surface-variant/25 w-5 text-right flex-shrink-0">02</span><span className="ml-4"><span className="text-secondary">def</span> <span className="text-primary">__init__</span>(self, strategy=<span className="text-tertiary">&quot;round_robin&quot;</span>):</span></div>
                  <div className="flex gap-3 mb-1"><span className="text-on-surface-variant/25 w-5 text-right flex-shrink-0">03</span><span className="ml-8 text-on-surface-variant">self.strategy = strategy</span></div>
                  <div className="flex gap-3 mb-1"><span className="text-on-surface-variant/25 w-5 text-right flex-shrink-0">04</span><span className="ml-8 text-on-surface-variant">self.servers = []</span></div>
                  <div className="flex gap-3 mb-3"><span className="text-on-surface-variant/25 w-5 text-right flex-shrink-0">05</span><span className="ml-8 text-on-surface-variant">self.current_idx = <span className="text-tertiary">0</span></span></div>
                  <div className="flex gap-3 bg-primary/8 -mx-4 sm:-mx-5 px-4 sm:px-5 py-2 rounded-sm border-l-2 border-primary">
                    <span className="text-on-surface-variant/25 w-5 text-right flex-shrink-0">06</span>
                    <div className="min-w-0">
                      <span className="text-primary font-semibold text-[11px]">AI: </span>
                      <span className="text-on-surface-variant/80 text-[11px]">Round-robin causes hot spots in time-series workloads. Consider <span className="text-secondary font-semibold">Consistent Hashing + VNodes</span> — distributes load by key hash, not arrival order.</span>
                    </div>
                  </div>
                </div>
              </div>

              {/* Score card */}
              <div className="col-span-3 row-span-2 glass-card rounded-2xl p-4 sm:p-5 flex flex-col justify-between">
                <div className="text-[9px] sm:text-[10px] font-['JetBrains_Mono'] uppercase tracking-widest text-on-surface-variant/50 mb-2">Mock Session Score</div>
                <div className="text-primary text-[30px] sm:text-[36px] font-bold leading-none">87<span className="text-on-surface-variant/40 text-base sm:text-lg font-normal">/100</span></div>
                <div className="w-full bg-surface-container mt-3 h-1.5 rounded-full overflow-hidden">
                  <div className="h-full bg-gradient-to-r from-primary to-secondary rounded-full" style={{ width: '87%' }} />
                </div>
                <div className="text-[9px] sm:text-[10px] font-['JetBrains_Mono'] text-green-400 mt-1">↑ 12 pts from last session</div>
              </div>

              {/* Signal card */}
              <div className="col-span-3 row-span-2 glass-card rounded-2xl p-4 sm:p-5 flex flex-col justify-between">
                <div className="text-[9px] sm:text-[10px] font-['JetBrains_Mono'] uppercase tracking-widest text-on-surface-variant/50 mb-2">Interview Signals</div>
                {[["Architecture", 92], ["Depth", 84], ["Clarity", 79]].map(([label, val]) => (
                  <div key={label}>
                    <div className="flex justify-between text-[9px] sm:text-[10px] font-['JetBrains_Mono'] text-on-surface-variant/60 mb-1">
                      <span>{label}</span><span className="text-primary">{val}%</span>
                    </div>
                    <div className="w-full bg-surface-container h-1 rounded-full overflow-hidden">
                      <div className="h-full bg-primary/60 rounded-full" style={{ width: `${val}%` }} />
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </section>

        {/* ── How It Works ────────────────────────────────────────── */}
        <section id="platform" className="py-16 sm:py-24 fade-in-up scroll-mt-20">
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

        {/* ── Feature Grid ────────────────────────────────────────── */}
        <section id="curriculum" className="py-16 sm:py-24 bg-surface-container-low/20 fade-in-up scroll-mt-20">
          <div className="max-w-[1280px] mx-auto px-4 sm:px-6">
            <div className="text-center mb-12 sm:mb-16">
              <Eyebrow>The Mentor</Eyebrow>
              <h2 className="font-['Geist'] text-3xl sm:text-4xl font-bold text-on-surface mb-4 tracking-tight">Not a course library. A mentor.</h2>
              <p className="text-on-surface-variant max-w-2xl mx-auto text-sm sm:text-base">Courses hand you content and wish you luck. Praxis pays attention — to what you&apos;ve read, what you got wrong, and what that says about what you need next.</p>
            </div>

            {/* Large showcase */}
            <div className="grid grid-cols-1 md:grid-cols-12 gap-6">
              <div id="challenges" className="md:col-span-7 glass-card rounded-3xl p-6 sm:p-8 flex flex-col md:flex-row gap-6 sm:gap-8 scroll-mt-20">
                <div className="flex-grow flex flex-col justify-between min-w-0">
                  <div>
                    <div className="w-12 h-12 rounded-xl bg-primary-container/20 flex items-center justify-center mb-6 flex-shrink-0">
                      <BookOpen className="w-6 h-6 text-primary" />
                    </div>
                    <h3 className="font-['Geist'] text-xl sm:text-2xl font-bold mb-4">Meet Lucy — an AI teacher anchored to your lesson</h3>
                    <p className="text-on-surface-variant leading-relaxed mb-6 text-sm">Ask Lucy anything about the current lesson. She only draws from the lesson&apos;s own sections — no off-topic tangents, no hallucinated explanations. Every answer cites the section it came from.</p>
                    <p className="text-on-surface-variant/60 text-sm leading-relaxed mb-6">This matters because generic AI tutors confidently explain the wrong thing. Because Lucy is lesson-scoped, you can trust the answer without verifying it elsewhere.</p>
                  </div>
                  <ul className="space-y-2">
                    {["Scoped to lesson content via RAG", "Streams responses in real-time", "Cites lesson section in every answer"].map(item => (
                      <li key={item} className="flex items-center gap-2 text-xs font-['JetBrains_Mono'] text-on-surface-variant/70">
                        <span className="w-1 h-1 bg-primary rounded-full flex-shrink-0" />{item}
                      </li>
                    ))}
                  </ul>
                </div>
                <div className="w-full md:w-52 flex-shrink-0 bg-[#0a100d] rounded-2xl p-4 border border-outline-variant/10 flex flex-col overflow-hidden">
                  <div className="text-secondary/60 mb-3 text-[10px] font-['JetBrains_Mono'] uppercase tracking-wider flex-shrink-0">// Ask Lucy</div>
                  <div className="space-y-3 flex-grow min-h-0 overflow-hidden">
                    <div className="bg-surface-container/60 rounded-lg p-2.5 text-on-surface-variant/70 text-[10px] font-['JetBrains_Mono'] break-words">
                      Why use consistent hashing over round-robin?
                    </div>
                    <div className="bg-primary/10 border-l-2 border-primary rounded-r-lg p-2.5 text-[10px] font-['JetBrains_Mono'] break-words">
                      <span className="text-primary font-bold">Lucy: </span>
                      <span className="text-on-surface-variant/80">From <span className="text-secondary">§ Key Principles</span> — consistent hashing maps only ~1/N keys when a server is added, not all of them.</span>
                    </div>
                  </div>
                </div>
              </div>

              <div className="md:col-span-5 glass-card rounded-3xl p-6 sm:p-8 flex flex-col justify-between">
                <div>
                  <div className="w-12 h-12 rounded-xl bg-secondary-container/20 flex items-center justify-center mb-6">
                    <PhoneCall className="w-6 h-6 text-secondary" />
                  </div>
                  <h3 className="font-['Geist'] text-xl sm:text-2xl font-bold mb-4">Mock Interviews that score like real debriefs</h3>
                  <p className="text-on-surface-variant leading-relaxed mb-6 text-sm">
                    The AI tracks all your answers, escalates follow-ups when you&apos;re comfortable, and delivers a structured /100 score at the end — broken down by correctness, depth, communication, and time management. Exactly how real debrief notes read.
                  </p>
                </div>
                <div className="bg-[#0a100d] p-4 rounded-xl border border-outline-variant/10">
                  <div className="flex justify-between items-center mb-4">
                    <span className="text-[10px] font-['JetBrains_Mono'] text-on-surface-variant uppercase">Session Breakdown</span>
                    <span className="text-[10px] font-['JetBrains_Mono'] text-primary font-bold">87 / 100</span>
                  </div>
                  {[["Correctness", 91], ["Depth", 85], ["Communication", 82], ["Time Mgmt", 78]].map(([label, pct]) => (
                    <div key={label} className="mb-2">
                      <div className="flex justify-between text-[9px] font-['JetBrains_Mono'] text-on-surface-variant/50 mb-0.5">
                        <span>{label}</span><span>{pct}%</span>
                      </div>
                      <div className="h-1 bg-surface-container rounded-full overflow-hidden">
                        <div className="h-full bg-primary/70 rounded-full" style={{ width: `${pct}%` }} />
                      </div>
                    </div>
                  ))}
                </div>
              </div>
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
        <BlogPreview />

        {/* ── Help us grow ─────────────────────────────────────────── */}
        <section className="py-16 sm:py-24 fade-in-up">
          <div className="max-w-[1280px] mx-auto px-4 sm:px-6">
            <div className="text-center mb-12 sm:mb-16">
              <Eyebrow>Early Stage, By Design</Eyebrow>
              <h2 className="font-['Geist'] text-3xl sm:text-4xl font-bold text-on-surface tracking-tight">We&apos;re building this in the open — help us grow it.</h2>
              <p className="text-on-surface-variant max-w-xl mx-auto mt-4 text-sm sm:text-base">Praxis924 is small and early. No fake numbers, no polish over substance — just a real practice loop, growing one contribution and one honest bug report at a time.</p>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              {GROW_CARDS.map((g, i) => (
                <div key={i} className="glass-card rounded-3xl p-6 sm:p-8 flex flex-col gap-5">
                  <div className="w-12 h-12 rounded-xl bg-surface-container-high/60 flex items-center justify-center border border-primary/15">
                    {g.icon}
                  </div>
                  <h3 className="font-['Geist'] text-lg sm:text-xl font-bold text-on-surface">{g.title}</h3>
                  <p className="text-on-surface-variant text-sm leading-relaxed flex-grow">{g.body}</p>
                  <Link href={g.href} className="inline-flex items-center gap-1.5 text-sm font-bold text-primary hover:gap-2.5 transition-all w-fit">
                    {g.cta} <ArrowRight className="w-4 h-4" />
                  </Link>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* ── Pricing ─────────────────────────────────────────────── */}
        <section id="pricing" className="py-16 sm:py-24 bg-surface-container-low/20 fade-in-up scroll-mt-20">
          <div className="max-w-[1280px] mx-auto px-4 sm:px-6">
            <div className="text-center mb-12 sm:mb-16">
              <Eyebrow>Pricing</Eyebrow>
              <h2 className="font-['Geist'] text-3xl sm:text-4xl font-bold text-on-surface mb-4 tracking-tight">Free. No catch, because there&apos;s no billing to catch you with.</h2>
              <p className="text-on-surface-variant max-w-xl mx-auto text-sm sm:text-base">We&apos;re not charging while we&apos;re this early — the honest version of pricing right now is: it costs nothing, and we&apos;ll tell you clearly if that ever changes.</p>
            </div>

            <div className="max-w-lg mx-auto">
              <div className="glass-card rounded-3xl p-6 sm:p-8 md:p-10 flex flex-col border-primary/30 relative shadow-2xl shadow-primary/8">
                <div className="mb-8">
                  <div className="font-['JetBrains_Mono'] text-[10px] uppercase tracking-widest text-primary mb-3">Everything, right now</div>
                  <div className="flex items-baseline gap-1 mb-2">
                    <span className="text-4xl font-bold text-on-surface">$0</span>
                    <span className="text-on-surface-variant">/ forever, for now</span>
                  </div>
                  <p className="text-on-surface-variant/60 text-sm">One account. No feature gating. No trial clock.</p>
                </div>
                <ul className="space-y-3 mb-8">
                  {[
                    "Full AI-generated curriculum, every lesson",
                    "AI-graded coding challenges + mock interviews",
                    "Lesson-scoped AI tutor",
                    "Personal notes, likes, saved lessons",
                    "Discussion threads on every lesson",
                    "Progress tracking that reflects real readiness",
                  ].map(item => (
                    <li key={item} className="flex items-start gap-3 text-sm text-on-surface-variant">
                      <CheckCircle2 className="text-primary w-4 h-4 fill-primary/10 flex-shrink-0 mt-0.5" />
                      {item}
                    </li>
                  ))}
                </ul>
                <Link href="/register" className="w-full bg-primary text-on-primary py-3.5 rounded-xl font-bold hover:shadow-[0_0_25px_rgba(16,224,160,0.3)] transition-all active:scale-95 text-center flex items-center justify-center gap-2 group">
                  Create your free account
                  <ChevronRight className="w-4 h-4 group-hover:translate-x-0.5 transition-transform" />
                </Link>
                <p className="text-center mt-4 text-[10px] font-['JetBrains_Mono'] text-on-surface-variant/40 uppercase tracking-widest">No card · No trial clock · Free to walk away</p>
              </div>
            </div>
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

      {/* ── Footer ──────────────────────────────────────────────── */}
      <footer className="w-full pt-16 sm:pt-20 pb-12 bg-surface-container-lowest/50 border-t border-outline-variant/10 fade-in-up">
        <div className="max-w-[1280px] mx-auto px-4 sm:px-6">
          <div className="grid grid-cols-1 md:grid-cols-4 gap-10 sm:gap-12 mb-12 sm:mb-16">
            <div className="col-span-1 md:col-span-2">
              <div className="mb-6">
                <BrandLogo size="sm" />
              </div>
              <p className="text-on-surface-variant leading-relaxed max-w-sm mb-8 text-sm">
                Early-stage and built in the open with the people using it. AI-grounded curriculum, real mock interviews, and progress that tells you the truth about your readiness.
              </p>
              <div className="flex gap-4">
                <Link className="w-10 h-10 rounded-lg glass-card flex items-center justify-center hover:text-primary transition-colors" href="/contact" aria-label="Contact us"><Mail className="w-5 h-5" /></Link>
                <Link className="w-10 h-10 rounded-lg glass-card flex items-center justify-center hover:text-primary transition-colors" href="/register" aria-label="Contribute a lesson"><Workflow className="w-5 h-5" /></Link>
              </div>
            </div>
            <div>
              <h4 className="font-['JetBrains_Mono'] text-[10px] tracking-[0.2em] uppercase text-on-surface-variant mb-6">Product</h4>
              <nav className="flex flex-col gap-4">
                <a className="text-sm text-on-surface-variant hover:text-primary transition-colors" href="#platform">Platform</a>
                <a className="text-sm text-on-surface-variant hover:text-primary transition-colors" href="#pricing">Pricing</a>
                <Link className="text-sm text-on-surface-variant hover:text-primary transition-colors" href="/learn">Curriculum</Link>
                <Link className="text-sm text-on-surface-variant hover:text-primary transition-colors" href="/blog">Build journal</Link>
                <Link className="text-sm text-on-surface-variant hover:text-primary transition-colors" href="/about">About</Link>
                <Link className="text-sm text-on-surface-variant hover:text-primary transition-colors" href="/contact">Get in touch</Link>
              </nav>
            </div>
            <div>
              <h4 className="font-['JetBrains_Mono'] text-[10px] tracking-[0.2em] uppercase text-on-surface-variant mb-6">Legal</h4>
              <nav className="flex flex-col gap-4">
                <Link className="text-sm text-on-surface-variant hover:text-primary transition-colors" href="/terms">Terms</Link>
                <Link className="text-sm text-on-surface-variant hover:text-primary transition-colors" href="/privacy">Privacy</Link>
                <Link className="text-sm text-on-surface-variant hover:text-primary transition-colors" href="/security">Security</Link>
              </nav>
            </div>
          </div>
          <div className="pt-8 border-t border-outline-variant/10 flex flex-col md:flex-row justify-between items-center gap-4">
            <p className="text-[11px] font-['JetBrains_Mono'] text-on-surface-variant/40 uppercase tracking-widest text-center">© 2026 Praxis924 · Jayant Singh · All rights reserved.</p>
            <span className="text-[11px] font-['JetBrains_Mono'] text-on-surface-variant/40">Built in the open</span>
          </div>
        </div>
      </footer>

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
