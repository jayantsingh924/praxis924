/*
 * Praxis924 — /contact (server shell; the form itself is the client half).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import type { Metadata } from "next"
import Link from "next/link"
import { Mail, MessageSquare, BookOpen, Clock } from "lucide-react"
import { MarketingShell } from "@/shared/layout/marketing-shell"
import { ContactForm } from "./_components/contact-form"
import { CONTACT_EMAIL, SITE_NAME, absoluteUrl } from "@/shared/lib/site"

const DESCRIPTION =
  "Report a bug, flag a wrong lesson, ask about using Praxis924 with a team, or tell us what's missing. Every message is read by a person."

export const metadata: Metadata = {
  title: "Contact",
  description: DESCRIPTION,
  alternates: { canonical: "/contact" },
  openGraph: {
    title: `Contact · ${SITE_NAME}`,
    description: DESCRIPTION,
    url: absoluteUrl("/contact"),
  },
}

const jsonLd = {
  "@context": "https://schema.org",
  "@type": "ContactPage",
  "@id": absoluteUrl("/contact#contactpage"),
  name: `Contact ${SITE_NAME}`,
  description: DESCRIPTION,
  url: absoluteUrl("/contact"),
  isPartOf: { "@id": absoluteUrl("/#website") },
}

const SIDEBAR = [
  {
    icon: <Clock className="w-5 h-5 text-primary" />,
    title: "A person reads every message",
    body: "There's no support team and no ticket queue — it's a small project. That means replies aren't instant, but they're real. Expect a couple of days.",
  },
  {
    icon: <BookOpen className="w-5 h-5 text-secondary" />,
    title: "Found a wrong lesson?",
    body: "If you're logged in, flagging it from inside the lesson (Suggest an Edit) is faster — it tells us the exact section. This form works too.",
  },
  {
    icon: <MessageSquare className="w-5 h-5 text-tertiary" />,
    title: "Rough edges are expected",
    body: "Praxis924 is early and built in the open. Bug reports aren't a nuisance — they're most of how it gets better.",
  },
]

export default function ContactPage() {
  return (
    <>
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }} />
      <MarketingShell
        title="Get in touch"
        subtitle="Something broken, a lesson that's wrong, a question about using this with a team — or just tell us what you wish existed. It all lands in the same inbox."
      >
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8 items-start">
          <div className="lg:col-span-2">
            <ContactForm />
          </div>

          <aside className="flex flex-col gap-4">
            {SIDEBAR.map((s) => (
              <div key={s.title} className="glass-card rounded-2xl p-5 flex flex-col gap-3">
                <div className="w-10 h-10 rounded-lg bg-surface-container-high/50 flex items-center justify-center border border-outline-variant/15 shrink-0">
                  {s.icon}
                </div>
                <h2 className="font-['Geist'] text-sm font-bold text-on-surface">{s.title}</h2>
                <p className="text-xs text-on-surface-variant leading-relaxed">{s.body}</p>
              </div>
            ))}

            <div className="glass-card rounded-2xl p-5 flex flex-col gap-3">
              <div className="w-10 h-10 rounded-lg bg-surface-container-high/50 flex items-center justify-center border border-outline-variant/15 shrink-0">
                <Mail className="w-5 h-5 text-primary" />
              </div>
              <h2 className="font-['Geist'] text-sm font-bold text-on-surface">Prefer plain email?</h2>
              <p className="text-xs text-on-surface-variant leading-relaxed">
                The form is easier to act on, but if you&apos;d rather use your own mail client:
              </p>
              <a
                href={`mailto:${CONTACT_EMAIL}`}
                className="text-xs font-['JetBrains_Mono'] text-primary hover:underline underline-offset-2 break-all"
              >
                {CONTACT_EMAIL}
              </a>
            </div>

            <p className="text-xs text-on-surface-variant/50 leading-relaxed px-1">
              Want to help instead of report?{" "}
              <Link href="/register" className="text-primary/70 hover:text-primary underline underline-offset-2">
                Contribute a lesson
              </Link>
              .
            </p>
          </aside>
        </div>
      </MarketingShell>
    </>
  )
}
