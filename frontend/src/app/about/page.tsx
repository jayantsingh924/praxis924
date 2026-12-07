/*
 * Praxis924 — About page (public). The story, philosophy and people behind the
 * platform. Server component so `metadata` is emitted for SEO.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import type { Metadata } from "next"
import Link from "next/link"
import { ArrowRight, Target, BookOpen, HeartHandshake, GitBranch, Mail } from "lucide-react"
import { PublicShell } from "@/shared/layout/public-shell"
import { SITE_NAME, CONTACT_EMAIL } from "@/shared/lib/site"
// Shared with the landing page's Builders section and the Organization JSON-LD.
import { BUILDERS } from "@/domains/marketing/lib/team"

export const metadata: Metadata = {
  title: "About — Praxis924",
  description:
    "Why Praxis924 exists: an honest, AI-powered skill-practice platform built in the open — learn a technology from the ground up, prove it, and test it under pressure.",
  alternates: { canonical: "/about" },
}

const VALUES = [
  {
    icon: <Target className="w-6 h-6 text-primary" />,
    title: "Practice over passive reading",
    body: "Most learning tools stop at content. Praxis924 is a loop: learn the material, prove you can use it with graded exercises, then test it under pressure in a scored mock interview. Reading alone was never the point.",
  },
  {
    icon: <BookOpen className="w-6 h-6 text-secondary" />,
    title: "Grounded, reviewed content",
    body: "Lessons are AI-generated, grounded in real documentation via RAG, and run through a review loop before you ever see them. When a data source is attached, every lesson pulls from it — not from a model's guesswork.",
  },
  {
    icon: <HeartHandshake className="w-6 h-6 text-tertiary" />,
    title: "Honest while we're early",
    body: "It's free because we're early and still figuring out what's genuinely worth paying for. No fake user counts, no dark patterns. If pricing ever changes, it'll be announced clearly — never sprung on existing accounts.",
  },
  {
    icon: <GitBranch className="w-6 h-6 text-primary" />,
    title: "Built in the open",
    body: "Every feature and architecture decision is written up in the build journal as it ships. That public record — not vanity metrics — is the proof this is real and moving.",
  },
]

export default function AboutPage() {
  return (
    <PublicShell>
      <div className="max-w-[820px] mx-auto">
        {/* Hero */}
        <section className="border-b border-outline-variant/15 pb-10 mb-12">
          <p className="inline-flex items-center gap-3 font-['JetBrains_Mono'] text-[10px] uppercase tracking-[0.3em] text-primary mb-4">
            <span className="h-px w-8 bg-gradient-to-r from-transparent to-primary/70" />
            About {SITE_NAME}
          </p>
          <h1 className="font-['Geist'] font-bold tracking-tighter text-on-background mb-6" style={{ fontSize: "clamp(30px, 5vw, 46px)", lineHeight: 1.1 }}>
            A skill-practice platform,{" "}
            <span className="text-gradient">not another quiz app.</span>
          </h1>
          <p className="text-on-surface-variant text-base sm:text-lg leading-relaxed">
            {SITE_NAME} exists because interview prep and real learning got split into separate,
            joyless products — flashcards on one side, a wall of coding puzzles on the other, and
            nothing that actually teaches you a technology from the ground up. This is the thing we
            wished existed: pick a topic, get a structured AI-generated curriculum, practice it,
            and test it like a real interview.
          </p>
        </section>

        {/* Why it exists */}
        <section className="mb-14 space-y-5">
          <h2 className="font-['Geist'] text-2xl font-bold text-on-surface tracking-tight">Why it exists</h2>
          <p className="text-on-surface-variant leading-relaxed">
            Engineers hit the same failure modes during prep: AI tools that confidently generate
            wrong content, a tutor that hallucinates off-topic answers, and progress bars that tell
            you nothing about whether you&apos;re actually ready. {SITE_NAME} was built to close
            each of those gaps — reviewed lessons, a tutor (Lucy) that only answers from the lesson
            in front of you, and progress that reflects real readiness instead of a green checkmark.
          </p>
          <p className="text-on-surface-variant leading-relaxed">
            It&apos;s deliberately one complete loop rather than a pile of features: learn → prove →
            pressure-test. Interview prep is one part of that loop, not the whole product.
          </p>
        </section>

        {/* Values */}
        <section className="mb-14">
          <h2 className="font-['Geist'] text-2xl font-bold text-on-surface tracking-tight mb-6">What we care about</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-5">
            {VALUES.map((v, i) => (
              <div key={i} className="glass-card rounded-2xl p-6 flex flex-col gap-4">
                <div className="w-11 h-11 rounded-xl bg-surface-container-high/60 flex items-center justify-center border border-primary/15 flex-shrink-0">
                  {v.icon}
                </div>
                <h3 className="font-['Geist'] text-base font-bold text-on-surface">{v.title}</h3>
                <p className="text-on-surface-variant text-sm leading-relaxed">{v.body}</p>
              </div>
            ))}
          </div>
        </section>

        {/* Who's behind it */}
        <section className="mb-14 glass-card rounded-3xl p-6 sm:p-8">
          <h2 className="font-['Geist'] text-2xl font-bold text-on-surface tracking-tight mb-4">Who&apos;s behind it</h2>
          <p className="text-on-surface-variant leading-relaxed mb-4">
            {SITE_NAME} is built by{" "}
            {BUILDERS.map((b, i) => (
              <span key={b.name}>
                {i > 0 && (i === BUILDERS.length - 1 ? " and " : ", ")}
                <span className="text-on-surface font-semibold">{b.name}</span>
              </span>
            ))}{" "}
            — early-stage, small, and growing with the people using it. It&apos;s honest about being
            early: rough edges exist, and the fastest way it improves is people trying it, asking
            questions, and flagging what&apos;s wrong or missing.
          </p>
          <p className="text-on-surface-variant leading-relaxed">
            Have feedback, a lesson to contribute, or found something broken? That&apos;s the most
            useful thing you can send — every report gets read by an actual person.
          </p>
          <div className="flex flex-wrap gap-3 mt-6">
            <Link href="/contact" className="inline-flex items-center gap-2 bg-primary text-on-primary px-6 py-3 rounded-xl font-bold hover:shadow-[0_0_25px_rgba(16,224,160,0.3)] transition-all active:scale-95">
              Get in touch <ArrowRight className="w-4 h-4" />
            </Link>
            <a href={`mailto:${CONTACT_EMAIL}`} className="inline-flex items-center gap-2 glass-card px-6 py-3 rounded-xl font-bold text-on-surface-variant hover:text-on-surface transition-colors">
              <Mail className="w-4 h-4" /> {CONTACT_EMAIL}
            </a>
          </div>
        </section>

        {/* CTA */}
        <section className="text-center border-t border-outline-variant/15 pt-12">
          <h2 className="font-['Geist'] text-2xl sm:text-3xl font-bold text-on-surface tracking-tight mb-4">
            Your next skill starts with one lesson.
          </h2>
          <p className="text-on-surface-variant mb-8 max-w-xl mx-auto">
            Pick a technology, get a full AI-generated curriculum, and run your first graded
            practice session in minutes. No card, free while we&apos;re early.
          </p>
          <div className="flex flex-col sm:flex-row gap-3 justify-center">
            <Link href="/register" className="bg-primary text-on-primary px-8 py-4 rounded-xl font-bold inline-flex items-center justify-center gap-3 hover:shadow-[0_0_30px_rgba(16,224,160,0.4)] transition-all active:scale-95 group">
              Start practicing free
              <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
            </Link>
            <Link href="/learn" className="glass-card px-8 py-4 rounded-xl font-bold text-on-surface-variant hover:text-on-surface transition-colors inline-flex items-center justify-center">
              Browse the curriculum
            </Link>
          </div>
        </section>
      </div>
    </PublicShell>
  )
}
