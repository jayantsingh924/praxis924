/*
 * Praxis924 — /security
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * States only measures that are actually implemented, and says plainly where the
 * gaps are. Claiming controls we don't have (SOC 2, a security team, tested
 * restores) is the one thing a security page must never do — it's what turns an
 * incident into a misrepresentation. Deliberately describes weaknesses at the
 * level of "don't over-trust this yet" rather than publishing an attack map.
 */
import type { Metadata } from "next"
import Link from "next/link"
import { ShieldCheck, KeyRound, Lock, Bug, AlertTriangle } from "lucide-react"
import { MarketingShell, LegalSection } from "@/shared/layout/marketing-shell"
import { CONTACT_EMAIL, SITE_NAME, absoluteUrl } from "@/shared/lib/site"

const DESCRIPTION = `How ${SITE_NAME} protects your account and data, what we don't yet do, and how to report a vulnerability.`

export const metadata: Metadata = {
  title: "Security",
  description: DESCRIPTION,
  alternates: { canonical: "/security" },
  openGraph: { title: `Security · ${SITE_NAME}`, description: DESCRIPTION, url: absoluteUrl("/security") },
}

const MEASURES = [
  {
    icon: <KeyRound className="w-5 h-5 text-primary" />,
    title: "Password handling",
    body: "Passwords are hashed with bcrypt and never stored in plaintext. We can't read your password, and a database leak wouldn't hand them over directly.",
  },
  {
    icon: <Lock className="w-5 h-5 text-secondary" />,
    title: "Encrypted transport",
    body: "All traffic runs over HTTPS with TLS certificates from Let's Encrypt. Nothing you submit travels in the clear.",
  },
  {
    icon: <ShieldCheck className="w-5 h-5 text-tertiary" />,
    title: "Short-lived sessions",
    body: "Access tokens expire after 15 minutes and are renewed with a refresh token that expires after 7 days. A stolen token has a small window.",
  },
  {
    icon: <Bug className="w-5 h-5 text-primary" />,
    title: "Access control",
    body: "Admin capabilities are gated behind a server-side role check on every request — not by hiding buttons in the UI.",
  },
]

export default function SecurityPage() {
  return (
    <MarketingShell
      title="Security"
      subtitle="What we actually do to protect your data, what we don't do yet, and how to tell us if you find a hole."
      lastUpdated="16 July 2026"
    >
      <div className="max-w-3xl">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mb-12">
          {MEASURES.map((m) => (
            <div key={m.title} className="glass-card rounded-2xl p-5 flex flex-col gap-3">
              <div className="w-10 h-10 rounded-lg bg-surface-container-high/50 flex items-center justify-center border border-outline-variant/15">
                {m.icon}
              </div>
              <h2 className="font-['Geist'] text-sm font-bold text-on-surface">{m.title}</h2>
              <p className="text-xs text-on-surface-variant leading-relaxed">{m.body}</p>
            </div>
          ))}
        </div>

        <LegalSection heading="What we don't claim">
          <p>
            Most security pages are a list of reassuring nouns. Here&apos;s the other half, because you deserve to calibrate
            your trust accurately:
          </p>
          <ul>
            <li><strong>No compliance certification.</strong> We are not SOC 2, ISO 27001, or HIPAA certified, and we&apos;ve had no third-party security audit or penetration test.</li>
            <li><strong>No security team.</strong> This is an early-stage project maintained by one person. There is no 24/7 on-call rotation and no formal incident response programme.</li>
            <li><strong>No durability guarantee.</strong> Please don&apos;t treat {SITE_NAME} as the only home for anything important. Keep your own copy of work you&apos;d be upset to lose.</li>
            <li><strong>No two-factor authentication yet.</strong> Use a strong, unique password — ideally from a password manager.</li>
          </ul>
          <p>
            None of this means we&apos;re careless. It means we&apos;d rather tell you where the edges are than let you assume
            guarantees that don&apos;t exist.
          </p>
        </LegalSection>

        <LegalSection heading="What you send to AI providers">
          <p>
            Worth repeating from the <Link href="/privacy">privacy policy</Link>, because it&apos;s a security decision you make
            every time you type: text you send to the AI tutor, mock interviews, or code grading is transmitted to third-party
            AI providers (Groq, Google Gemini, Hugging Face, or NVIDIA), and code you run is executed on a third-party sandbox
            service.
          </p>
          <p>
            <strong>Never paste credentials, API keys, personal data, or your employer&apos;s proprietary code</strong> into
            those features. We can&apos;t un-send it on your behalf.
          </p>
        </LegalSection>

        <LegalSection heading="Your side of it">
          <ul>
            <li>Use a unique password you don&apos;t reuse anywhere else.</li>
            <li>Don&apos;t share your account.</li>
            <li>If you suspect your account is compromised, change your password and <Link href="/contact">tell us</Link> immediately.</li>
          </ul>
        </LegalSection>

        <LegalSection heading="Reporting a vulnerability">
          <p>
            If you find a security issue, please report it privately to{" "}
            <a href={`mailto:${CONTACT_EMAIL}`}>{CONTACT_EMAIL}</a> or through the{" "}
            <Link href="/contact">contact form</Link>. Include what you found, how to reproduce it, and what an attacker could
            do with it.
          </p>
          <p>
            <strong>Our commitment:</strong> we&apos;ll acknowledge your report, keep you updated on the fix, and credit you
            publicly if you&apos;d like. We will not pursue legal action against good-faith research that follows the rules
            below. There&apos;s no bug bounty — no money, just genuine gratitude and credit.
          </p>
          <p><strong>Please do:</strong></p>
          <ul>
            <li>Give us a reasonable window to fix it before disclosing publicly.</li>
            <li>Use only your own test accounts.</li>
            <li>Stop as soon as you&apos;ve confirmed a vulnerability exists — proving access is enough; you don&apos;t need to explore it.</li>
          </ul>
          <p><strong>Please don&apos;t:</strong></p>
          <ul>
            <li>Access, modify, or delete other people&apos;s data.</li>
            <li>Run denial-of-service tests, spam, or automated scanning that degrades the service for real users.</li>
            <li>Use social engineering against users or the operator.</li>
          </ul>
        </LegalSection>

        <LegalSection heading="If something goes wrong">
          <p>
            If a breach affects your data, we&apos;ll tell affected account holders by email with what we know, what was
            affected, and what to do — promptly, and without waiting for a perfect narrative.
          </p>
        </LegalSection>

        <div className="glass-card rounded-2xl p-5 border-amber-500/25 bg-amber-500/[0.04] flex items-start gap-3">
          <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
          <p className="text-xs text-on-surface-variant leading-relaxed">
            <strong className="text-on-surface">Evaluating this for a team?</strong> Talk to us first via the{" "}
            <Link href="/contact">contact form</Link>. We&apos;ll give you a straight answer about what {SITE_NAME} is and
            isn&apos;t ready for, rather than letting you find out later.
          </p>
        </div>
      </div>
    </MarketingShell>
  )
}
