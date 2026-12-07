/*
 * Praxis924 — /privacy
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Written against what the code actually does, not a template. If you change what
 * is collected, where it is sent, or how long it is kept, this page changes too —
 * a privacy policy that describes a system you no longer run is worse than none.
 * Specifically load-bearing today: submitted code goes to a third-party execution
 * service, chat/interview text goes to third-party LLM providers, and account
 * deletion is a manual request because no self-serve delete exists yet.
 */
import type { Metadata } from "next"
import Link from "next/link"
import { MarketingShell, LegalSection } from "@/shared/layout/marketing-shell"
import { CONTACT_EMAIL, SITE_NAME, absoluteUrl } from "@/shared/lib/site"

const DESCRIPTION = `How ${SITE_NAME} collects, uses, stores, and shares your data — including what gets sent to AI providers.`

export const metadata: Metadata = {
  title: "Privacy Policy",
  description: DESCRIPTION,
  alternates: { canonical: "/privacy" },
  openGraph: { title: `Privacy Policy · ${SITE_NAME}`, description: DESCRIPTION, url: absoluteUrl("/privacy") },
}

export default function PrivacyPage() {
  return (
    <MarketingShell
      title="Privacy Policy"
      subtitle="What we collect, why, where it goes, and how to get rid of it. Written in plain language — no dark patterns, no data sales."
      lastUpdated="16 July 2026"
    >
      <div className="max-w-3xl">
        <LegalSection heading="The short version">
          <ul>
            <li>We collect what the product needs to work: your account, your progress, and the things you write.</li>
            <li>We <strong>do not</strong> sell your data, run ads, or use advertising trackers. Our analytics is cookieless and anonymous — that&apos;s why there&apos;s no cookie banner.</li>
            <li>Anything you type into the AI tutor, mock interviews, or code grading is <strong>sent to third-party AI providers</strong> to produce a response.</li>
            <li>Code you submit for execution runs on a <strong>third-party code-execution service</strong>, not on our servers.</li>
            <li>You can ask us to delete your account and data at any time, and we will.</li>
          </ul>
        </LegalSection>

        <LegalSection heading="Who we are">
          <p>
            {SITE_NAME} is an independent, early-stage project operated by Jayant Singh. For anything in this policy —
            including access and deletion requests — reach us via the{" "}
            <Link href="/contact">contact form</Link> or at <a href={`mailto:${CONTACT_EMAIL}`}>{CONTACT_EMAIL}</a>.
          </p>
        </LegalSection>

        <LegalSection heading="What we collect">
          <p><strong>Account information.</strong> Your name, email address, and password. Passwords are stored only as a bcrypt hash — we never store or see the plaintext. Optionally: a phone number and a profile photo, if you add them.</p>
          <p><strong>Onboarding answers.</strong> Your experience level, target role, target companies, learning goal, chosen track, focus areas, and timeline. These shape your roadmap.</p>
          <p><strong>Learning activity.</strong> Lesson completions, exercise and coding-challenge attempts and scores, mock interview scores, time spent on lessons, and streaks.</p>
          <p><strong>Things you write.</strong> Personal lesson notes, discussion comments, likes and saves, lesson contributions, content issue reports, and direct messages to other users.</p>
          <p><strong>Technical records.</strong> Login session records including your IP address and timestamps, kept so you can see and manage your own sessions and so we can investigate abuse.</p>
          <p><strong>Contact form submissions.</strong> Your name, email, topic, message, plus your IP address and browser user-agent — the last two purely to rate-limit spam.</p>
          <p><strong>Push notification subscriptions</strong>, only if you explicitly enable browser notifications.</p>
        </LegalSection>

        <LegalSection heading="Analytics">
          <p>
            We use <strong>Plausible Analytics</strong> to see which pages get visited and roughly where
            traffic comes from. We picked it specifically because of what it <em>doesn&apos;t</em> do:
          </p>
          <ul>
            <li>It sets <strong>no cookies</strong> and uses no browser storage. That&apos;s why this site has no cookie banner — there&apos;s nothing to consent to.</li>
            <li>It collects <strong>no personal data</strong> and doesn&apos;t build a profile of you.</li>
            <li>It <strong>can&apos;t follow you</strong> across other websites — there is no persistent identifier.</li>
            <li>Your full IP address is never stored; it&apos;s used transiently and discarded.</li>
          </ul>
          <p>
            What it records is aggregate and anonymous: page URL, referrer, and coarse
            country/browser/device type. We can see &quot;40 people read the Python lesson today&quot;. We
            cannot see that <em>you</em> did.
          </p>
        </LegalSection>

        <LegalSection heading="What we deliberately don't collect">
          <ul>
            <li><strong>No advertising trackers.</strong> No ad network, no pixel, no retargeting, no data brokers — and no Google Analytics (see above for what we use instead, and why).</li>
            <li><strong>No payment information.</strong> There is no billing system, so there is nothing to collect.</li>
            <li><strong>No tracking cookies.</strong> Your login token is kept in your browser&apos;s <code>localStorage</code>, not in a tracking cookie, and it is only sent to our own API.</li>
          </ul>
        </LegalSection>

        <LegalSection heading="AI providers — read this one">
          <p>
            This is the part most people don&apos;t expect, so it gets its own section. When you chat with the AI tutor (Lucy),
            run a mock interview, or submit code or an answer for AI grading, <strong>the text you wrote is transmitted to a
            third-party AI provider</strong> to generate the response. Depending on availability and quota, that provider may be{" "}
            <strong>Groq, Google (Gemini), Hugging Face, or NVIDIA</strong>. Your message is handled under that provider&apos;s own
            terms and privacy policy, not just ours.
          </p>
          <p>
            Separately, when you <strong>run</strong> code in the practice workspace, the code is sent to a third-party code-execution
            sandbox (Wandbox by default) to be compiled and run.
          </p>
          <p>
            The practical takeaway: <strong>don&apos;t paste secrets, credentials, personal data, or your employer&apos;s
            proprietary code</strong> into the tutor, the interview, or the code editor. Treat it the way you&apos;d treat any
            public AI chat tool.
          </p>
          <p>
            We send these providers the content of your prompt and the relevant lesson material. We do not send them your name,
            email, or account identifiers.
          </p>
        </LegalSection>

        <LegalSection heading="Other third parties">
          <ul>
            <li><strong>Amazon Web Services</strong> — hosts the servers and database this application runs on.</li>
            <li><strong>Our email provider</strong> — delivers transactional email (verification links, password resets, replies to your contact message). Only your email address and the message content are shared.</li>
            <li><strong>Plausible Analytics</strong> — receives anonymous, aggregate page-view data. No cookies, no personal data, no cross-site tracking (see the analytics section above).</li>
          </ul>
          <p>We do not share your data with anyone else, and we do not sell it. Ever — this isn&apos;t a business model we&apos;re holding open.</p>
        </LegalSection>

        <LegalSection heading="Why we're allowed to process it">
          <p>
            If you&apos;re in a jurisdiction that asks for a legal basis (such as the EU/UK under GDPR, or India under the DPDP Act):
            we process your account and learning data to <strong>perform the contract</strong> you enter by creating an account;
            we process technical and anti-spam records under our <strong>legitimate interest</strong> in keeping the service
            working and unabused; and we process anything optional (a profile photo, push notifications) on your{" "}
            <strong>consent</strong>, which you can withdraw.
          </p>
        </LegalSection>

        <LegalSection heading="How long we keep it">
          <ul>
            <li><strong>Account and learning data</strong> — for as long as your account exists.</li>
            <li><strong>Read notifications</strong> — automatically purged after about 60 days. Unread ones are kept.</li>
            <li><strong>Deleted lessons and courses</strong> — recoverable from trash for about 30 days, then permanently purged.</li>
            <li><strong>Contact form messages</strong> — kept while we need them to answer you and to spot spam patterns.</li>
          </ul>
        </LegalSection>

        <LegalSection heading="Your rights and how to use them">
          <p>
            <strong>See and correct your data:</strong> most of it is on your profile and progress pages, editable directly.
          </p>
          <p>
            <strong>Delete your account:</strong> ask us via the <Link href="/contact">contact form</Link> and we&apos;ll delete
            it. Being straight with you: there is <strong>no self-serve delete button yet</strong> — deletion is a manual
            operation we perform on request. It&apos;s on the list. Deleting your account removes your profile, progress,
            notes, and messages; discussion comments you posted may be removed or disassociated from you.
          </p>
          <p>
            <strong>Get a copy of your data:</strong> ask and we&apos;ll export it for you. There&apos;s no self-serve export
            button either.
          </p>
          <p>
            Depending on where you live you may also have the right to object to or restrict processing, or to complain to a
            data protection authority. Just ask us first — we&apos;d rather fix it.
          </p>
        </LegalSection>

        <LegalSection heading="Security, honestly">
          <p>
            Passwords are hashed, traffic is encrypted with TLS, sessions expire, and admin routes are access-controlled. But
            {SITE_NAME} is an early-stage project run by one person, not a company with a security team — see the{" "}
            <Link href="/security">security page</Link> for the unvarnished detail. Please don&apos;t store anything here you
            couldn&apos;t bear to lose or to see exposed.
          </p>
        </LegalSection>

        <LegalSection heading="Children">
          <p>
            This service isn&apos;t intended for anyone under 16. We don&apos;t knowingly collect data from children. If you
            believe a child has created an account, tell us and we&apos;ll remove it.
          </p>
        </LegalSection>

        <LegalSection heading="Changes to this policy">
          <p>
            If we change what we collect or who we send it to, we&apos;ll update this page and move the &quot;last updated&quot;
            date. For anything significant, we&apos;ll tell account holders by email rather than quietly editing the page.
          </p>
        </LegalSection>
      </div>
    </MarketingShell>
  )
}
