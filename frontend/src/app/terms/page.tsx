/*
 * Praxis924 — /terms
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * A good-faith plain-language draft matched to how the service actually runs
 * today (free, early-stage, single operator, AI-generated content). It has not
 * been reviewed by a lawyer — see the note in the page body, which stays until
 * one has looked at it.
 */
import type { Metadata } from "next"
import Link from "next/link"
import { MarketingShell, LegalSection } from "@/shared/layout/marketing-shell"
import { CONTACT_EMAIL, SITE_NAME, absoluteUrl } from "@/shared/lib/site"

const DESCRIPTION = `The terms you agree to when you use ${SITE_NAME} — plain language, no billing, no lock-in.`

export const metadata: Metadata = {
  title: "Terms of Service",
  description: DESCRIPTION,
  alternates: { canonical: "/terms" },
  openGraph: { title: `Terms of Service · ${SITE_NAME}`, description: DESCRIPTION, url: absoluteUrl("/terms") },
}

export default function TermsPage() {
  return (
    <MarketingShell
      title="Terms of Service"
      subtitle="The deal between you and Praxis924. It's free, it's early, and we're not going to pretend otherwise in the fine print."
      lastUpdated="16 July 2026"
    >
      <div className="max-w-3xl">
        <LegalSection heading="The short version">
          <ul>
            <li>Use it for free. Don&apos;t abuse it, attack it, or use it to harm other people.</li>
            <li>AI writes the lessons and grades your work. <strong>It can be wrong.</strong> Verify anything that matters.</li>
            <li>It&apos;s early-stage software. Things will break. We don&apos;t promise uptime or that your data survives.</li>
            <li>You keep ownership of what you write. Contributing a lesson gives us permission to publish it.</li>
            <li>Either of us can end this at any time.</li>
          </ul>
        </LegalSection>

        <LegalSection heading="1. Accepting these terms">
          <p>
            By creating an account or using {SITE_NAME} (&quot;the Service&quot;), you agree to these terms. If you don&apos;t
            agree, please don&apos;t use the Service. If you&apos;re using it on behalf of an organisation, you confirm you&apos;re
            allowed to accept these terms for them.
          </p>
          <p>You need to be at least 16 to use the Service.</p>
        </LegalSection>

        <LegalSection heading="2. What the Service is">
          <p>
            {SITE_NAME} is an AI-powered learning and practice platform: it generates a curriculum, provides an AI tutor,
            grades exercises and coding challenges, and simulates mock interviews. It is operated by Jayant Singh as an
            independent, early-stage project.
          </p>
        </LegalSection>

        <LegalSection heading="3. It's free — and that can change">
          <p>
            The Service currently costs nothing and has no billing system. We may introduce paid plans in the future. If we do,
            we&apos;ll announce it clearly and give existing account holders reasonable notice by email. We won&apos;t silently
            start charging an account, and we won&apos;t hold your existing data hostage behind a new paywall.
          </p>
        </LegalSection>

        <LegalSection heading="4. Your account">
          <p>
            Keep your password to yourself and your account details accurate. You&apos;re responsible for what happens under
            your account. Tell us at <a href={`mailto:${CONTACT_EMAIL}`}>{CONTACT_EMAIL}</a> if you think it&apos;s been
            compromised.
          </p>
        </LegalSection>

        <LegalSection heading="5. AI-generated content — important">
          <p>
            Lessons, tutor answers, exercise grading, code feedback, and interview scores are produced by large language models.
            They are generated, not authored or fact-checked line by line by a human. <strong>They can be confidently
            wrong.</strong>
          </p>
          <p>
            Treat everything here as study material, not as authoritative reference, and definitely not as professional advice —
            legal, financial, medical, or otherwise. A mock interview score is a practice signal, not a prediction of any real
            hiring outcome. Verify anything you&apos;re going to rely on.
          </p>
        </LegalSection>

        <LegalSection heading="6. Acceptable use">
          <p>Don&apos;t:</p>
          <ul>
            <li>Break the law, or use the Service to harm, harass, threaten, or impersonate anyone.</li>
            <li>Post content that&apos;s abusive, hateful, sexually explicit, or that infringes someone else&apos;s rights — this includes discussion comments and direct messages.</li>
            <li>Attempt to break, overload, or gain unauthorised access to the Service, other accounts, or the infrastructure behind it.</li>
            <li>Scrape or bulk-extract the curriculum, or resell the Service&apos;s output as your own product.</li>
            <li>Use the AI features to generate malware, spam, or content designed to deceive people.</li>
            <li>Abuse free AI capacity — for example, automating the tutor or generation endpoints to burn through provider quota.</li>
          </ul>
          <p>Good-faith security research is welcome and explicitly not a violation — see the <Link href="/security">security page</Link>.</p>
        </LegalSection>

        <LegalSection heading="7. Content you create">
          <p>
            <strong>You keep ownership</strong> of your notes, comments, messages, code, and contributed lessons.
          </p>
          <p>
            By posting content to a shared surface (a discussion thread, a lesson contribution), you grant us a non-exclusive,
            worldwide, royalty-free licence to store, display, and distribute it as part of the Service — including within the
            portable content pool, which is designed to be exported and shared across instances. If you contribute a lesson that
            we publish, we&apos;ll credit you.
          </p>
          <p>
            Only submit content you have the right to submit. Don&apos;t contribute material copied from a book, a course, or
            your employer&apos;s internal docs.
          </p>
          <p>We may remove content that breaks these terms, and we moderate reported comments.</p>
        </LegalSection>

        <LegalSection heading="8. Our content">
          <p>
            The {SITE_NAME} software, branding, and design are proprietary and © 2026 Jayant Singh. These terms don&apos;t give
            you a licence to copy or redistribute the platform itself.
          </p>
        </LegalSection>

        <LegalSection heading="9. No warranty — and what that actually means here">
          <p>
            The Service is provided <strong>&quot;as is&quot;</strong>, without warranties of any kind, express or implied.
          </p>
          <p>
            Being concrete rather than hiding behind capital letters: this is early-stage software running on modest
            infrastructure. It may be unavailable, lose data, generate wrong content, or change without notice. Third-party AI
            providers we depend on may be down or out of quota, in which case features simply won&apos;t work. We don&apos;t
            offer an SLA or an uptime guarantee. <strong>Please keep your own copy of anything you&apos;d be upset to lose.</strong>
          </p>
        </LegalSection>

        <LegalSection heading="10. Limitation of liability">
          <p>
            To the maximum extent permitted by law, we aren&apos;t liable for indirect, incidental, or consequential damages, or
            for lost data, lost profits, or lost opportunities arising from your use of the Service. Since the Service is
            provided free of charge, our total liability to you is limited to the amount you&apos;ve paid us — which is zero.
          </p>
          <p>Nothing here limits liability that can&apos;t be limited by law.</p>
        </LegalSection>

        <LegalSection heading="11. Ending it">
          <p>
            You can stop using the Service whenever you like, and you can ask us to delete your account via the{" "}
            <Link href="/contact">contact form</Link>. We may suspend or terminate an account that breaks these terms, or
            discontinue the Service entirely — if we shut it down, we&apos;ll give notice and a way to get your data out.
          </p>
        </LegalSection>

        <LegalSection heading="12. Changes to these terms">
          <p>
            We may update these terms. The &quot;last updated&quot; date will change, and for material changes we&apos;ll notify
            account holders by email. Continuing to use the Service after a change means you accept it.
          </p>
        </LegalSection>

        <LegalSection heading="13. Governing law">
          <p>
            These terms are governed by the laws of India, and the courts of India will have jurisdiction over any dispute —
            though we&apos;d much rather you just <Link href="/contact">email us</Link> and let us fix the problem.
          </p>
        </LegalSection>

        <LegalSection heading="14. Contact">
          <p>
            Questions about these terms: <Link href="/contact">the contact form</Link> or{" "}
            <a href={`mailto:${CONTACT_EMAIL}`}>{CONTACT_EMAIL}</a>.
          </p>
        </LegalSection>

        <div className="glass-card rounded-2xl p-5 border-amber-500/25 bg-amber-500/[0.04]">
          <p className="text-xs text-on-surface-variant leading-relaxed">
            <strong className="text-on-surface">A note on these terms:</strong> this is a good-faith, plain-language document
            written to describe how the Service genuinely operates — not a template with the blanks filled in. It has not been
            reviewed by a lawyer. If you&apos;re evaluating {SITE_NAME} for a company, or if paid plans or a significant EU user
            base ever arrive, this should be reviewed properly before being relied on.
          </p>
        </div>
      </div>
    </MarketingShell>
  )
}
