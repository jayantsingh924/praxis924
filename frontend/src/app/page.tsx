/*
 * Praxis924 — the public landing page (server shell).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * A server component on purpose: `metadata` and the JSON-LD below can only be
 * emitted from the server, and structured data must be in the initial HTML —
 * crawlers that don't execute JS never see anything injected client-side. All
 * interactivity lives in <LandingPage />, which is the client half.
 */
import type { Metadata } from "next"
import LandingPage from "./_components/landing-page"
import { FAQS } from "./_components/landing-faqs"
import { SITE_URL, SITE_NAME, SITE_TAGLINE, SITE_DESCRIPTION, CONTACT_EMAIL, absoluteUrl } from "@/shared/lib/site"
import { BUILDERS } from "@/domains/marketing/lib/team"
import { BLOG_POSTS, toCard } from "@/domains/marketing/blog"

export const metadata: Metadata = {
  // The root layout's title template appends the brand to child titles; the
  // landing page is the one page that wants the full brand-first string, so it
  // sets `absolute` to opt out rather than render "… · Praxis924 · Praxis924".
  title: {
    absolute: `${SITE_NAME} — ${SITE_TAGLINE}`,
  },
  description: SITE_DESCRIPTION,
  alternates: { canonical: "/" },
}

/** Schema.org structured data. Three graphs, each doing a distinct job:
 *  Organization is the brand entity Google links a knowledge panel to,
 *  WebSite carries the site-level identity, and FAQPage is what makes the
 *  FAQ eligible to render as an expandable rich result in search. */
const jsonLd = {
  "@context": "https://schema.org",
  "@graph": [
    {
      "@type": "Organization",
      "@id": absoluteUrl("/#organization"),
      name: SITE_NAME,
      url: SITE_URL,
      description: SITE_DESCRIPTION,
      email: CONTACT_EMAIL,
      // `founder` stays ONE person — it is a factual claim about who started the
      // project, not a credit line. `member` is the credit line, and it reads the
      // same array the visible Builders section renders (domains/marketing/lib/team.ts): naming a
      // person here who does not appear on the page is exactly the structured-data
      // mismatch that earns a manual action.
      founder: { "@type": "Person", name: "Jayant Singh" },
      member: BUILDERS.map((b) => ({ "@type": "Person", name: b.name })),
      contactPoint: {
        "@type": "ContactPoint",
        contactType: "customer support",
        email: CONTACT_EMAIL,
        url: absoluteUrl("/contact"),
        availableLanguage: ["English"],
      },
    },
    {
      "@type": "WebSite",
      "@id": absoluteUrl("/#website"),
      name: SITE_NAME,
      url: SITE_URL,
      description: SITE_DESCRIPTION,
      publisher: { "@id": absoluteUrl("/#organization") },
      inLanguage: "en-US",
    },
    {
      "@type": "WebApplication",
      "@id": absoluteUrl("/#webapp"),
      name: SITE_NAME,
      url: SITE_URL,
      applicationCategory: "EducationalApplication",
      operatingSystem: "Any (web browser)",
      description: SITE_DESCRIPTION,
      publisher: { "@id": absoluteUrl("/#organization") },
      // Mirrors the pricing section exactly. Structured data that overstates the
      // page ("free" on a page that charges) is a manual-action risk, so this
      // stays honest and gets updated in lockstep if billing ever lands.
      offers: {
        "@type": "Offer",
        price: "0",
        priceCurrency: "USD",
        availability: "https://schema.org/InStock",
      },
    },
    {
      "@type": "FAQPage",
      "@id": absoluteUrl("/#faq"),
      mainEntity: FAQS.map((faq) => ({
        "@type": "Question",
        name: faq.q,
        acceptedAnswer: { "@type": "Answer", text: faq.a },
      })),
    },
  ],
}

export default function Home() {
  return (
    <>
      <script
        type="application/ld+json"
        // JSON.stringify of our own static object — no user input reaches this.
        dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }}
      />
      <LandingPage latestPosts={BLOG_POSTS.slice(0, 3).map(toCard)} />
    </>
  )
}
