/*
 * Praxis924 — AI-powered skill practice workspace for software engineers.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 * Proprietary and confidential. See the LICENSE file for terms.
 */
import "./globals.css"
import type { Metadata, Viewport } from "next"
import { PwaRegister } from "../components/pwa-register"
import { PwaUpdateBanner } from "../components/pwa-update-banner"
import { OfflineQueueSync } from "../components/offline-queue-sync"
import { Analytics } from "../components/analytics"
import { LucyShell } from "../components/lucy-shell"
import { SITE_URL, SITE_NAME, SITE_TAGLINE, SITE_DESCRIPTION, CONTACT_EMAIL } from "../lib/site"

export const metadata: Metadata = {
  // Required for OG/Twitter images and canonical URLs: without it Next emits
  // relative image paths, which every social crawler drops — no preview card.
  metadataBase: new URL(SITE_URL),
  title: {
    default: `${SITE_NAME} — ${SITE_TAGLINE}`,
    // Child pages set only their own name; the brand is appended here so no page
    // has to remember to, and no page renders a bare, keyword-free "Praxis924".
    template: `%s · ${SITE_NAME}`,
  },
  description: SITE_DESCRIPTION,
  authors: [{ name: "Jayant Singh", url: `mailto:${CONTACT_EMAIL}` }],
  creator: "Jayant Singh",
  publisher: SITE_NAME,
  applicationName: SITE_NAME,
  manifest: "/manifest.json",
  keywords: [
    "AI learning platform",
    "mock interview practice",
    "technical interview prep",
    "AI tutor",
    "coding challenges",
    "system design practice",
    "software engineering skills",
  ],
  alternates: {
    canonical: "/",
  },
  openGraph: {
    type: "website",
    siteName: SITE_NAME,
    title: `${SITE_NAME} — ${SITE_TAGLINE}`,
    description: SITE_DESCRIPTION,
    url: SITE_URL,
    locale: "en_US",
  },
  twitter: {
    card: "summary_large_image",
    title: `${SITE_NAME} — ${SITE_TAGLINE}`,
    description: SITE_DESCRIPTION,
  },
  robots: {
    index: true,
    follow: true,
    googleBot: {
      index: true,
      follow: true,
      "max-image-preview": "large",
      "max-snippet": -1,
      "max-video-preview": -1,
    },
  },
  // Search Console / Bing ownership proof. Each is read from the environment
  // rather than hardcoded: the values are per-property, and a stale one silently
  // fails verification. Undefined = the tag is simply omitted.
  verification: {
    google: process.env.NEXT_PUBLIC_GOOGLE_SITE_VERIFICATION,
    other: process.env.NEXT_PUBLIC_BING_SITE_VERIFICATION
      ? { "msvalidate.01": process.env.NEXT_PUBLIC_BING_SITE_VERIFICATION }
      : {},
  },
}

export const viewport: Viewport = {
  themeColor: "#0f1714",
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en" className="dark">
      <body className="antialiased selection:bg-primary/30 min-h-screen">
        {children}
        {/* Lucy's single app-wide mount. Here, and only here, so she survives every
            route-group boundary — including /practice/*, which is outside (dashboard).
            TR-1: she does not enter and does not exit; the learner moves. */}
        <LucyShell />
        <PwaRegister />
        <PwaUpdateBanner />
        <OfflineQueueSync />
        <Analytics />
      </body>
    </html>
  )
}
