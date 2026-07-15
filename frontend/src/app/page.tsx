// Copyright © 2026 Jayant Singh <jayantsingh924@gmail.com>. Proprietary — see LICENSE.
"use client"

import { useEffect, useState } from "react"
import Link from "next/link"
import { useAuthStore } from "../store/use-auth-store"
import { BrandLogo } from "../components/brand-logo"
import { BlogPreview } from "../components/blog-preview"
import {
  Zap,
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
  GraduationCap,
  BarChart3,
  Shield,
  Clock,
  Layers3,
  NotebookPen,
  Heart,
  MessageCircle,
  Lightbulb,
  UserPlus,
  HeartHandshake,
} from "lucide-react"

// ── Data ────────────────────────────────────────────────────────
const TICKER_ITEMS = [
  { dot: true,  text: "New: Personal Lesson Notes" },
  { text: "New: Discussion Threads on Every Lesson" },
  { text: "New: Like & Save Lessons for Later" },
  { text: "New: Suggest an Edit — Flag Anything Wrong" },
  { dot: true,  text: "Built in the open — early-stage, growing daily" },
  { text: "AI-Generated Curriculum · RAG-Grounded" },
  { text: "Mock Interviews Scored Like Real Debriefs" },
  { text: "Free while we build this together" },
  { dot: true,  text: "Multi-Provider LLM Routing — no single point of failure" },
  { text: "Your feedback shapes what ships next" },
]

const CAPABILITIES = [
  { value: "Basics → Advanced", label: "AI-Structured Curriculum", icon: <GraduationCap className="w-4 h-4" /> },
  { value: "Line-Level", label: "AI-Graded Feedback",     icon: <Code2 className="w-4 h-4" /> },
  { value: "/100 Scored", label: "Mock Interview Debriefs", icon: <BarChart3 className="w-4 h-4" /> },
  { value: "Always Free", label: "While We Build Together", icon: <HeartHandshake className="w-4 h-4" /> },
]

const HOW_IT_WORKS = [
  {
    step: "01",
    icon: <BookOpen className="w-6 h-6 text-primary" />,
    title: "Pick a topic, get a full syllabus",
    body: "Choose a technology — Python, Go, System Design, anything. Praxis924 generates a structured syllabus from basics to advanced, grounded in real documentation via RAG. Every lesson is AI-reviewed and scored before you see it. No filler content.",
    tag: "RAG-grounded lessons",
    detail: "Each lesson is built from 4 sections: explanation, practical walkthrough, key principles, and a summary — plus MCQ, fill-in-the-blank, and coding exercises.",
  },
  {
    step: "02",
    icon: <Code2 className="w-6 h-6 text-secondary" />,
    title: "Solve challenges with line-level feedback",
    body: "Every exercise is AI-graded — not just pass/fail. You get line-level feedback, Big-O analysis for coding problems, and a score out of 100. Wrong answer? The AI explains the gap between your solution and the optimal one.",
    tag: "Auto-graded exercises",
    detail: "Exercises cover three types: multiple-choice concept checks, fill-in-the-blank for syntax fluency, and open-ended coding for algorithmic depth.",
  },
  {
    step: "03",
    icon: <PhoneCall className="w-6 h-6 text-tertiary" />,
    title: "Run a full mock interview, get a score",
    body: "Simulate a real L5 technical loop. The AI adapts follow-up questions to your answers, escalates pressure when you're comfortable, and at the end delivers a structured /100 score with signal breakdown — exactly how a real debrief reads.",
    tag: "Scored /100 session",
    detail: "The AI tracks your answers across the full session and calculates sub-scores for correctness, depth, communication, and time management.",
  },
]

const FEATURES = [
  {
    icon: <GraduationCap className="w-5 h-5 text-primary" />,
    title: "AI-Generated Curriculum",
    body: "Admins define a Technology → Framework → Lesson structure. The AI designs the syllabus, writes every section, runs a review loop (score < 7 triggers automatic improvement), then locks the lesson as generated. You always get quality content, not a first draft.",
  },
  {
    icon: <MessageSquare className="w-5 h-5 text-secondary" />,
    title: "Lesson-Anchored AI Tutor",
    body: "Every lesson has a built-in AI tutor that only draws from the lesson's own sections. No hallucinated off-topic answers. Ask about anything in the lesson — the tutor cites the exact section it's drawing from.",
  },
  {
    icon: <BarChart3 className="w-5 h-5 text-tertiary" />,
    title: "Progress That Means Something",
    body: "Track completion per lesson, exercise accuracy per topic, coding challenge pass rate, and mock interview scores over time. The dashboard gives you a real signal on readiness — not just a green checkmark.",
  },
  {
    icon: <Layers3 className="w-5 h-5 text-primary" />,
    title: "Portable Content Pool",
    body: "Lessons export as Markdown + quiz YAML — a git-friendly curriculum format that can be shared, versioned, and imported into any Praxis924 instance. Contribute to the open content pool or maintain a private company track.",
  },
  {
    icon: <Shield className="w-5 h-5 text-secondary" />,
    title: "Multi-Provider LLM Routing",
    body: "Groq first, Gemini as fallback, Hugging Face as final fallback. No single point of API failure. Free-tier quota limits surface as clean errors, not broken pages — and lessons can be re-generated once quota resets.",
  },
  {
    icon: <Clock className="w-5 h-5 text-tertiary" />,
    title: "Fill Gaps, Don't Regenerate",
    body: "If generation is interrupted mid-lesson, Fill Gaps regenerates only the missing pieces — 0 LLM calls when the lesson is already complete. Never pays twice for the same content.",
  },
]

const NEW_FEATURES = [
  {
    icon: <NotebookPen className="w-6 h-6 text-primary" />,
    title: "Personal Notes",
    body: "Jot down anything worth remembering while you read — anchored to the exact section, or the whole lesson. Private to you, always there when you come back.",
  },
  {
    icon: <Heart className="w-6 h-6 text-secondary" />,
    title: "Like & Save",
    body: "Like a lesson that clicked, save one for later. Your saved list lives on its own page — no more losing a good lesson in a sea of tabs.",
  },
  {
    icon: <MessageCircle className="w-6 h-6 text-tertiary" />,
    title: "Discussion Threads",
    body: "Ask a question, reply to someone else's — right under the lesson that prompted it. Every thread is scoped to the lesson, so context never gets lost.",
  },
  {
    icon: <Lightbulb className="w-6 h-6 text-primary" />,
    title: "Suggest an Edit",
    body: "Spot something wrong, outdated, or unclear? Flag the exact section. We review every report — your fix requests directly shape what gets improved next.",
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
    href: "mailto:jayantsingh924@gmail.com",
  },
]

const FAQS = [
  {
    q: "How is this different from LeetCode or Neetcode?",
    a: "Those platforms are coding-challenge libraries. Praxis924 is a full learning system: structured curriculum, an AI tutor that knows your lesson content, and mock interview sessions with real scoring. The coding challenges are one part of a larger prep pipeline, not the whole product.",
  },
  {
    q: "What technologies are supported?",
    a: "Any technology an admin adds to the syllabus. Out of the box: Python, Go, System Design, and data structures. Admins can create new technology tracks in minutes — the AI handles the content.",
  },
  {
    q: "Is the AI content actually accurate?",
    a: "Lessons can be grounded in uploaded datasets via RAG (pgvector retrieval). When a data source is attached to a framework, every lesson pulls from it. Without a data source, the AI generates from its base training — same as any LLM tool. The review loop (score < 7 → auto-improve) filters out weak first drafts.",
  },
  {
    q: "Can I use this for a team or company?",
    a: "Yes. The content pool allows a company to maintain a private curriculum that any instance can import. Roadmaps can be built per role (L4, L5, L6) and shared across the team.",
  },
  {
    q: "What happens if the LLM API goes down?",
    a: "Praxis924 routes through Groq → Gemini → Hugging Face in priority order. If all three are down or quota-exhausted, lesson generation fails gracefully — the lesson stays in 'pending' state and can be retried. Nothing is corrupted.",
  },
  {
    q: "Why is it free right now — will that change?",
    a: "It's free because we're early and still figuring out what's actually worth paying for. If pricing ever changes, it'll be announced clearly, not sprung on existing accounts — nobody likes a bait-and-switch.",
  },
  {
    q: "How can I actually help this grow?",
    a: "Three ways, in order of impact: contribute a lesson if you know a topic well, tell a friend who's prepping for interviews, and report anything that's wrong, confusing, or missing. All three shape what we build next more than any roadmap doc would.",
  },
]

// ── Component ────────────────────────────────────────────────────
export default function Home() {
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
      <header className="w-full sticky top-0 z-50 bg-[#0f1714]/80 backdrop-blur-md border-b border-outline-variant/10">
        <div className="flex justify-between items-center px-6 max-w-[1280px] mx-auto h-20">
          <div onClick={() => window.scrollTo({ top: 0, behavior: "smooth" })}>
            <BrandLogo />
          </div>

          <nav className="hidden md:flex gap-8">
            {[["Platform", "#platform"], ["Curriculum", "#curriculum"], ["Challenges", "#challenges"], ["Pricing", "#pricing"]].map(([label, href]) => (
              <a key={label} href={href} className="text-on-surface-variant text-sm font-medium hover:text-primary transition-colors">{label}</a>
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

          <button className="md:hidden p-2 rounded-lg text-on-surface-variant hover:text-primary transition-colors" onClick={() => setMobileMenuOpen(!mobileMenuOpen)} aria-label="Toggle menu">
            {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
        </div>

        {mobileMenuOpen && (
          <div className="md:hidden border-t border-outline-variant/10 bg-[#0a100d] px-6 py-6 flex flex-col gap-5">
            {[["Platform", "#platform"], ["Curriculum", "#curriculum"], ["Challenges", "#challenges"], ["Pricing", "#pricing"]].map(([label, href]) => (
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

        {/* ── Ticker ──────────────────────────────────────────────── */}
        <div className="w-full bg-surface-container-lowest border-b border-outline-variant/10 py-2.5 overflow-hidden">
          <div className="max-w-[1280px] mx-auto ticker-container">
            <div className="flex gap-12 ticker-content whitespace-nowrap">
              {[...TICKER_ITEMS, ...TICKER_ITEMS].map((item, i) => (
                <span key={i} className="flex items-center gap-2 text-[10px] font-['JetBrains_Mono'] text-on-surface-variant/50 uppercase tracking-widest flex-shrink-0">
                  {item.dot && <span className="w-1.5 h-1.5 rounded-full bg-primary animate-pulse" />}
                  {item.text}
                </span>
              ))}
            </div>
          </div>
        </div>

        {/* ── Hero ────────────────────────────────────────────────── */}
        <section className="relative pt-16 pb-24 lg:pt-24 lg:pb-32 overflow-hidden">
          {/* Ambient glow */}
          <div className="absolute top-0 right-0 w-[600px] h-[600px] rounded-full bg-primary/4 blur-[120px] pointer-events-none" />
          <div className="absolute bottom-0 left-0 w-[400px] h-[400px] rounded-full bg-secondary/3 blur-[100px] pointer-events-none" />

          <div className="relative max-w-[1280px] mx-auto px-6 bento-grid">
            {/* Left */}
            <div className="col-span-12 lg:col-span-6 flex flex-col justify-center" style={{ opacity: 1 }}>
              <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-primary/10 border border-primary/20 text-primary mb-8 w-fit">
                <Zap className="w-3.5 h-3.5 fill-primary" />
                <span className="font-['JetBrains_Mono'] text-[10px] tracking-[0.2em] uppercase font-bold">Skill Practice, Not Just Interview Prep</span>
              </div>
              <h1 className="font-['Geist'] font-bold tracking-tighter text-on-background mb-6" style={{ fontSize: 'clamp(38px, 5vw, 58px)', lineHeight: 1.07 }}>
                The AI-powered<br />
                skill-practice<br />
                <span className="text-transparent bg-clip-text bg-gradient-to-r from-primary via-secondary to-primary bg-[length:200%_auto] animate-gradient-x">learning platform.</span>
              </h1>
              <p className="font-['Geist'] text-lg text-on-surface-variant/80 mb-4 max-w-lg leading-relaxed">
                AI-generated curriculum. A tutor that knows your lesson. Graded challenges. Mock interviews scored like real debriefs.
              </p>
              <p className="font-['Geist'] text-base text-on-surface-variant/60 mb-10 max-w-lg leading-relaxed">
                Pick a technology and learn it from the ground up — not a quiz app, not a flashcard deck. Interview prep is one part of the loop, not the whole product.
              </p>
              <div className="flex flex-wrap gap-4">
                <Link href="/learn" className="bg-primary text-on-primary px-8 py-4 rounded-xl font-bold flex items-center gap-3 hover:shadow-[0_0_30px_rgba(16,224,160,0.35)] transition-all active:scale-95 group">
                  Explore Curriculum
                  <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
                </Link>
              </div>
              <p className="mt-6 text-xs font-['JetBrains_Mono'] text-on-surface-variant/40 uppercase tracking-widest">
                No signup needed to browse · No credit card · Cancel anytime
              </p>
            </div>

            {/* Right — live preview */}
            <div className="col-span-12 lg:col-span-6 grid grid-cols-6 grid-rows-6 gap-3 sm:gap-4 h-[400px] sm:h-[460px] lg:h-[520px] mt-10 lg:mt-0" style={{ opacity: 1 }}>
              {/* Code editor card */}
              <div className="col-span-6 row-span-4 glass-card rounded-2xl overflow-hidden flex flex-col">
                <div className="bg-surface-container-high/50 px-4 py-2.5 border-b border-outline-variant/10 flex items-center justify-between flex-shrink-0">
                  <div className="flex gap-1.5">
                    <div className="w-2.5 h-2.5 rounded-full bg-red-500/50" />
                    <div className="w-2.5 h-2.5 rounded-full bg-yellow-500/50" />
                    <div className="w-2.5 h-2.5 rounded-full bg-green-500/50" />
                  </div>
                  <span className="text-[10px] font-['JetBrains_Mono'] text-on-surface-variant/40">system_design_interview.py</span>
                  <span className="text-[10px] font-['JetBrains_Mono'] text-primary/60 bg-primary/10 px-2 py-0.5 rounded">AI Feedback Active</span>
                </div>
                <div className="p-5 font-['JetBrains_Mono'] text-[12px] leading-relaxed select-none flex-grow overflow-hidden">
                  <div className="flex gap-3 mb-1"><span className="text-on-surface-variant/25 w-5 text-right flex-shrink-0">01</span><span><span className="text-secondary">class</span> <span className="text-primary">LoadBalancer</span>:</span></div>
                  <div className="flex gap-3 mb-1"><span className="text-on-surface-variant/25 w-5 text-right flex-shrink-0">02</span><span className="ml-4"><span className="text-secondary">def</span> <span className="text-primary">__init__</span>(self, strategy=<span className="text-tertiary">&quot;round_robin&quot;</span>):</span></div>
                  <div className="flex gap-3 mb-1"><span className="text-on-surface-variant/25 w-5 text-right flex-shrink-0">03</span><span className="ml-8 text-on-surface-variant">self.strategy = strategy</span></div>
                  <div className="flex gap-3 mb-1"><span className="text-on-surface-variant/25 w-5 text-right flex-shrink-0">04</span><span className="ml-8 text-on-surface-variant">self.servers = []</span></div>
                  <div className="flex gap-3 mb-3"><span className="text-on-surface-variant/25 w-5 text-right flex-shrink-0">05</span><span className="ml-8 text-on-surface-variant">self.current_idx = <span className="text-tertiary">0</span></span></div>
                  <div className="flex gap-3 bg-primary/8 -mx-5 px-5 py-2 rounded-sm border-l-2 border-primary">
                    <span className="text-on-surface-variant/25 w-5 text-right flex-shrink-0">06</span>
                    <div className="min-w-0">
                      <span className="text-primary font-semibold text-[11px]">AI: </span>
                      <span className="text-on-surface-variant/80 text-[11px]">Round-robin causes hot spots in time-series workloads. Consider <span className="text-secondary font-semibold">Consistent Hashing + VNodes</span> — distributes load by key hash, not arrival order.</span>
                    </div>
                  </div>
                </div>
              </div>

              {/* Score card */}
              <div className="col-span-3 row-span-2 glass-card rounded-2xl p-5 flex flex-col justify-between">
                <div className="text-[10px] font-['JetBrains_Mono'] uppercase tracking-widest text-on-surface-variant/50 mb-2">Mock Session Score</div>
                <div className="text-primary text-[36px] font-bold leading-none">87<span className="text-on-surface-variant/40 text-lg font-normal">/100</span></div>
                <div className="w-full bg-surface-container mt-3 h-1.5 rounded-full overflow-hidden">
                  <div className="h-full bg-gradient-to-r from-primary to-secondary rounded-full" style={{ width: '87%' }} />
                </div>
                <div className="text-[10px] font-['JetBrains_Mono'] text-green-400 mt-1">↑ 12 pts from last session</div>
              </div>

              {/* Signal card */}
              <div className="col-span-3 row-span-2 glass-card rounded-2xl p-5 flex flex-col justify-between">
                <div className="text-[10px] font-['JetBrains_Mono'] uppercase tracking-widest text-on-surface-variant/50 mb-2">Interview Signals</div>
                {[["Architecture", 92], ["Depth", 84], ["Clarity", 79]].map(([label, val]) => (
                  <div key={label}>
                    <div className="flex justify-between text-[10px] font-['JetBrains_Mono'] text-on-surface-variant/60 mb-1">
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

        {/* ── Capabilities Bar ────────────────────────────────────── */}
        <section className="py-14 border-y border-outline-variant/10 bg-surface-container-lowest/60 fade-in-up">
          <div className="max-w-[1280px] mx-auto px-6">
            <div className="grid grid-cols-2 md:grid-cols-4 gap-10 md:gap-0 md:divide-x divide-outline-variant/20">
              {CAPABILITIES.map((s, i) => (
                <div key={i} className="flex flex-col items-center text-center px-6">
                  <div className="flex items-center gap-2 text-on-surface-variant/50 mb-2 font-['JetBrains_Mono'] text-[10px] uppercase tracking-widest">
                    <span className="text-primary">{s.icon}</span>
                    {s.label}
                  </div>
                  <div className="text-xl font-bold text-on-surface tracking-tight">{s.value}</div>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* ── How It Works ────────────────────────────────────────── */}
        <section id="platform" className="py-24 fade-in-up">
          <div className="max-w-[1280px] mx-auto px-6">
            <div className="text-center mb-16">
              <p className="font-['JetBrains_Mono'] text-[10px] uppercase tracking-[0.3em] text-primary mb-4">The Practice Loop</p>
              <h2 className="font-['Geist'] text-4xl font-bold text-on-surface mb-4 tracking-tight">Three steps. One complete practice loop.</h2>
              <p className="text-on-surface-variant max-w-xl mx-auto">Learn the material, prove you can use it, then test it under pressure — no busy work, no generic content. The loop closes when you're actually ready.</p>
            </div>

            <div className="relative grid grid-cols-1 md:grid-cols-3 gap-6">
              <div className="hidden md:block absolute top-[52px] left-[calc(16.67%+20px)] right-[calc(16.67%+20px)] h-px bg-gradient-to-r from-transparent via-outline-variant/40 to-transparent" />

              {HOW_IT_WORKS.map((s, i) => (
                <div key={i} className="glass-card rounded-3xl p-8 flex flex-col gap-5">
                  <div className="flex items-start justify-between">
                    <div className="w-12 h-12 rounded-xl bg-surface-container-high/60 flex items-center justify-center border border-outline-variant/20">
                      {s.icon}
                    </div>
                    <span className="font-['JetBrains_Mono'] text-[44px] font-bold text-on-surface-variant/8 leading-none select-none">{s.step}</span>
                  </div>
                  <div>
                    <h3 className="font-['Geist'] text-xl font-bold text-on-surface mb-3">{s.title}</h3>
                    <p className="text-on-surface-variant text-sm leading-relaxed mb-4">{s.body}</p>
                    <p className="text-on-surface-variant/50 text-xs leading-relaxed italic">{s.detail}</p>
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
        <section id="curriculum" className="py-24 bg-surface-container-low/20 fade-in-up">
          <div className="max-w-[1280px] mx-auto px-6">
            <div className="text-center mb-16">
              <p className="font-['JetBrains_Mono'] text-[10px] uppercase tracking-[0.3em] text-primary mb-4">Under the Hood</p>
              <h2 className="font-['Geist'] text-4xl font-bold text-on-surface mb-4 tracking-tight">Every feature earned its place.</h2>
              <p className="text-on-surface-variant max-w-2xl mx-auto">No feature exists for a demo. Each one solves a specific failure mode engineers hit during interview prep — the AI generating garbage, the tutor hallucinating, progress that tells you nothing.</p>
            </div>

            {/* Large showcase */}
            <div className="grid grid-cols-1 md:grid-cols-12 gap-6 mb-6">
              <div id="challenges" className="md:col-span-7 glass-card rounded-3xl p-8 flex flex-col md:flex-row gap-8">
                <div className="flex-grow flex flex-col justify-between min-w-0">
                  <div>
                    <div className="w-12 h-12 rounded-xl bg-primary-container/20 flex items-center justify-center mb-6 flex-shrink-0">
                      <BookOpen className="w-6 h-6 text-primary" />
                    </div>
                    <h3 className="font-['Geist'] text-2xl font-bold mb-4">AI Tutor — anchored to your lesson</h3>
                    <p className="text-on-surface-variant leading-relaxed mb-6 text-sm">Ask anything about the current lesson. The tutor only draws from the lesson's own sections — no off-topic tangents, no hallucinated explanations. Every answer cites the section it came from.</p>
                    <p className="text-on-surface-variant/60 text-sm leading-relaxed mb-6">This matters because generic AI tutors confidently explain the wrong thing. When the tutor is lesson-scoped, you can trust the answer without verifying it elsewhere.</p>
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
                  <div className="text-secondary/60 mb-3 text-[10px] font-['JetBrains_Mono'] uppercase tracking-wider flex-shrink-0">// Tutor Chat</div>
                  <div className="space-y-3 flex-grow min-h-0 overflow-hidden">
                    <div className="bg-surface-container/60 rounded-lg p-2.5 text-on-surface-variant/70 text-[10px] font-['JetBrains_Mono'] break-words">
                      Why use consistent hashing over round-robin?
                    </div>
                    <div className="bg-primary/10 border-l-2 border-primary rounded-r-lg p-2.5 text-[10px] font-['JetBrains_Mono'] break-words">
                      <span className="text-primary font-bold">AI: </span>
                      <span className="text-on-surface-variant/80">From <span className="text-secondary">§ Key Principles</span> — consistent hashing maps only ~1/N keys when a server is added, not all of them.</span>
                    </div>
                  </div>
                </div>
              </div>

              <div className="md:col-span-5 glass-card rounded-3xl p-8 flex flex-col justify-between">
                <div>
                  <div className="w-12 h-12 rounded-xl bg-secondary-container/20 flex items-center justify-center mb-6">
                    <PhoneCall className="w-6 h-6 text-secondary" />
                  </div>
                  <h3 className="font-['Geist'] text-2xl font-bold mb-4">Mock Interviews that score like real debriefs</h3>
                  <p className="text-on-surface-variant leading-relaxed mb-6 text-sm">
                    The AI tracks all your answers, escalates follow-ups when you're comfortable, and delivers a structured /100 score at the end — broken down by correctness, depth, communication, and time management. Exactly how real debrief notes read.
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

            {/* Feature grid */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              {FEATURES.map((f, i) => (
                <div key={i} className="glass-card rounded-2xl p-6 flex flex-col gap-4">
                  <div className="w-10 h-10 rounded-lg bg-surface-container-high/50 flex items-center justify-center border border-outline-variant/15 flex-shrink-0">
                    {f.icon}
                  </div>
                  <h4 className="font-['Geist'] text-base font-bold text-on-surface">{f.title}</h4>
                  <p className="text-on-surface-variant text-sm leading-relaxed">{f.body}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* ── New: engagement features ────────────────────────────── */}
        <section className="py-24 fade-in-up">
          <div className="max-w-[1280px] mx-auto px-6">
            <div className="text-center mb-16">
              <p className="font-['JetBrains_Mono'] text-[10px] uppercase tracking-[0.3em] text-primary mb-4">Just Shipped</p>
              <h2 className="font-['Geist'] text-4xl font-bold text-on-surface mb-4 tracking-tight">Reading a lesson is now a conversation.</h2>
              <p className="text-on-surface-variant max-w-xl mx-auto">Four additions that turn the lesson viewer from a one-way read into somewhere you actually work.</p>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
              {NEW_FEATURES.map((f, i) => (
                <div key={i} className="glass-card rounded-2xl p-6 flex flex-col gap-4 relative overflow-hidden">
                  <span className="absolute top-4 right-4 text-[9px] font-['JetBrains_Mono'] uppercase tracking-widest text-primary bg-primary/10 border border-primary/20 px-2 py-0.5 rounded-full">New</span>
                  <div className="w-11 h-11 rounded-xl bg-surface-container-high/60 flex items-center justify-center border border-outline-variant/20 flex-shrink-0">
                    {f.icon}
                  </div>
                  <h4 className="font-['Geist'] text-base font-bold text-on-surface">{f.title}</h4>
                  <p className="text-on-surface-variant text-sm leading-relaxed">{f.body}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* ── Build journal preview ───────────────────────────────── */}
        <BlogPreview />

        {/* ── Help us grow ─────────────────────────────────────────── */}
        <section className="py-24 fade-in-up">
          <div className="max-w-[1280px] mx-auto px-6">
            <div className="text-center mb-16">
              <p className="font-['JetBrains_Mono'] text-[10px] uppercase tracking-[0.3em] text-primary mb-4">Early Stage, By Design</p>
              <h2 className="font-['Geist'] text-4xl font-bold text-on-surface tracking-tight">We're building this in the open — help us grow it.</h2>
              <p className="text-on-surface-variant max-w-xl mx-auto mt-4">Praxis924 is small and early. No fake numbers, no polish over substance — just a real practice loop, growing one contribution and one honest bug report at a time.</p>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              {GROW_CARDS.map((g, i) => (
                <div key={i} className="glass-card rounded-3xl p-8 flex flex-col gap-5">
                  <div className="w-12 h-12 rounded-xl bg-surface-container-high/60 flex items-center justify-center border border-outline-variant/20">
                    {g.icon}
                  </div>
                  <h3 className="font-['Geist'] text-xl font-bold text-on-surface">{g.title}</h3>
                  <p className="text-on-surface-variant text-sm leading-relaxed flex-grow">{g.body}</p>
                  <a href={g.href} className="inline-flex items-center gap-1.5 text-sm font-bold text-primary hover:gap-2.5 transition-all w-fit">
                    {g.cta} <ArrowRight className="w-4 h-4" />
                  </a>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* ── Pricing ─────────────────────────────────────────────── */}
        <section id="pricing" className="py-24 bg-surface-container-low/20 fade-in-up">
          <div className="max-w-[1280px] mx-auto px-6">
            <div className="text-center mb-16">
              <p className="font-['JetBrains_Mono'] text-[10px] uppercase tracking-[0.3em] text-primary mb-4">Pricing</p>
              <h2 className="font-['Geist'] text-4xl font-bold text-on-surface mb-4 tracking-tight">Free. No catch, because there's no billing to catch you with.</h2>
              <p className="text-on-surface-variant max-w-xl mx-auto">We're not charging while we're this early — the honest version of pricing right now is: it costs nothing, and we'll tell you clearly if that ever changes.</p>
            </div>

            <div className="max-w-lg mx-auto">
              <div className="glass-card rounded-3xl p-8 md:p-10 flex flex-col border-primary/30 relative shadow-2xl shadow-primary/8">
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
                <p className="text-center mt-4 text-[10px] font-['JetBrains_Mono'] text-on-surface-variant/40 uppercase tracking-widest">No card · No trial clock · Cancel by just leaving</p>
              </div>
            </div>
          </div>
        </section>

        {/* ── FAQ ─────────────────────────────────────────────────── */}
        <section className="py-24 fade-in-up">
          <div className="max-w-[800px] mx-auto px-6">
            <div className="text-center mb-16">
              <p className="font-['JetBrains_Mono'] text-[10px] uppercase tracking-[0.3em] text-primary mb-4">FAQ</p>
              <h2 className="font-['Geist'] text-4xl font-bold text-on-surface tracking-tight">Honest answers.</h2>
            </div>
            <div className="space-y-3">
              {FAQS.map((faq, i) => (
                <div key={i} className="glass-card rounded-2xl overflow-hidden">
                  <button
                    className="w-full px-6 py-5 flex items-center justify-between text-left gap-4"
                    onClick={() => setOpenFaq(openFaq === i ? null : i)}
                  >
                    <span className="font-['Geist'] font-semibold text-on-surface text-sm">{faq.q}</span>
                    <ChevronRight className={`w-4 h-4 text-primary flex-shrink-0 transition-transform duration-200 ${openFaq === i ? 'rotate-90' : ''}`} />
                  </button>
                  {openFaq === i && (
                    <div className="px-6 pb-5 border-t border-outline-variant/10">
                      <p className="text-on-surface-variant text-sm leading-relaxed pt-4">{faq.a}</p>
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* ── CTA ─────────────────────────────────────────────────── */}
        <section className="py-24 fade-in-up">
          <div className="max-w-[1280px] mx-auto px-6">
            <div className="glass-card rounded-3xl p-12 md:p-20 text-center relative overflow-hidden border-primary/20">
              <div className="absolute inset-0 bg-gradient-to-br from-primary/5 via-transparent to-secondary/5 pointer-events-none" />
              <div className="absolute -top-32 -right-32 w-80 h-80 rounded-full bg-primary/6 blur-3xl pointer-events-none" />
              <div className="absolute -bottom-32 -left-32 w-80 h-80 rounded-full bg-secondary/5 blur-3xl pointer-events-none" />
              <div className="relative z-10">
                <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-primary/10 border border-primary/20 text-primary mb-8 font-['JetBrains_Mono'] text-[10px] uppercase tracking-widest">
                  <Sparkles className="w-3.5 h-3.5" />
                  Free to start
                </div>
                <h2 className="font-['Geist'] font-bold text-on-surface mb-6 tracking-tight max-w-2xl mx-auto" style={{ fontSize: 'clamp(32px, 4vw, 48px)' }}>
                  Your next skill starts with one lesson.
                </h2>
                <p className="text-on-surface-variant text-lg mb-10 max-w-xl mx-auto">
                  Pick a technology. Get a full AI-generated curriculum. Run your first graded practice session in under 5 minutes. No setup, no credit card.
                </p>
                <div className="flex flex-wrap gap-4 justify-center">
                  <Link href="/register" className="bg-primary text-on-primary px-10 py-4 rounded-xl font-bold flex items-center gap-3 hover:shadow-[0_0_30px_rgba(16,224,160,0.4)] transition-all active:scale-95 group text-base">
                    Start Practicing Free
                    <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
                  </Link>
                  <Link href="/login" className="glass-card px-10 py-4 rounded-xl font-bold text-on-surface-variant hover:text-on-surface transition-colors text-base">
                    Already have an account
                  </Link>
                </div>
                <p className="mt-8 text-xs font-['JetBrains_Mono'] text-on-surface-variant/40 uppercase tracking-widest">
                  Or help it grow — <a href="/register" className="text-primary/70 hover:text-primary underline underline-offset-2">contribute a lesson</a>
                </p>
              </div>
            </div>
          </div>
        </section>

      </main>

      {/* ── Footer ──────────────────────────────────────────────── */}
      <footer className="w-full pt-20 pb-12 bg-surface-container-lowest/50 border-t border-outline-variant/10 fade-in-up">
        <div className="max-w-[1280px] mx-auto px-6">
          <div className="grid grid-cols-1 md:grid-cols-4 gap-12 mb-16">
            <div className="col-span-1 md:col-span-2">
              <div className="mb-6">
                <BrandLogo size="sm" />
              </div>
              <p className="text-on-surface-variant leading-relaxed max-w-sm mb-8 text-sm">
                Early-stage and built in the open with the people using it. AI-grounded curriculum, real mock interviews, and progress that tells you the truth about your readiness.
              </p>
              <div className="flex gap-4">
                <a className="w-10 h-10 rounded-lg glass-card flex items-center justify-center hover:text-primary transition-colors" href="mailto:jayantsingh924@gmail.com" aria-label="Email"><Mail className="w-5 h-5" /></a>
                <a className="w-10 h-10 rounded-lg glass-card flex items-center justify-center hover:text-primary transition-colors" href="/register" aria-label="Contribute a lesson"><Workflow className="w-5 h-5" /></a>
              </div>
            </div>
            <div>
              <h4 className="font-['JetBrains_Mono'] text-[10px] tracking-[0.2em] uppercase text-on-surface-variant mb-6">Product</h4>
              <nav className="flex flex-col gap-4">
                <a className="text-sm text-on-surface-variant hover:text-primary transition-colors" href="#platform">Platform</a>
                <a className="text-sm text-on-surface-variant hover:text-primary transition-colors" href="#pricing">Pricing</a>
                <a className="text-sm text-on-surface-variant hover:text-primary transition-colors" href="mailto:jayantsingh924@gmail.com">Get in touch</a>
              </nav>
            </div>
            <div>
              <h4 className="font-['JetBrains_Mono'] text-[10px] tracking-[0.2em] uppercase text-on-surface-variant mb-6">Legal</h4>
              <nav className="flex flex-col gap-4">
                {["Terms", "Privacy", "Security"].map(l => <a key={l} className="text-sm text-on-surface-variant hover:text-primary transition-colors" href="#">{l}</a>)}
              </nav>
            </div>
          </div>
          <div className="pt-8 border-t border-outline-variant/10 flex flex-col md:flex-row justify-between items-center gap-4">
            <p className="text-[11px] font-['JetBrains_Mono'] text-on-surface-variant/40 uppercase tracking-widest">© 2026 Praxis924 · Jayant Singh · All rights reserved.</p>
            <span className="text-[11px] font-['JetBrains_Mono'] text-on-surface-variant/40">v2.4.0-stable</span>
          </div>
        </div>
      </footer>
    </div>
  )
}
