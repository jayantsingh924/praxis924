/*
 * Praxis924 — AI-powered skill practice workspace for software engineers.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import "./globals.css"
import type { Metadata, Viewport } from "next"
import { PwaRegister } from "@/shared/pwa/pwa-register"
import { PwaUpdateBanner } from "@/shared/pwa/pwa-update-banner"
import { OfflineQueueSync } from "@/domains/learning/components/offline-queue-sync"
import { Analytics } from "@/shared/layout/analytics"
import { LucyShell } from "@/domains/mentor/components/lucy-shell"
import { SITE_URL, SITE_NAME, SITE_TAGLINE, SITE_DESCRIPTION, CONTACT_EMAIL } from "@/shared/lib/site"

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
  // No canonical here: every page without its own would inherit it, and a canonical of "/"
  // tells Google that page is a copy of the home page.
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
  appleWebApp: {
    capable: true,
    statusBarStyle: "black-translucent",
    title: SITE_NAME,
    // iOS ignores the manifest for launch screens — without these static images
    // an installed PWA opens on a blank white flash. One per current
    // iPhone/iPad viewport × pixel-ratio; media queries must match exactly.
    startupImage: [
      { media: "screen and (device-width: 430px) and (device-height: 932px) and (-webkit-device-pixel-ratio: 3) and (orientation: portrait)", url: "/splash-1290x2796.png" },
      { media: "screen and (device-width: 393px) and (device-height: 852px) and (-webkit-device-pixel-ratio: 3) and (orientation: portrait)", url: "/splash-1179x2556.png" },
      { media: "screen and (device-width: 428px) and (device-height: 926px) and (-webkit-device-pixel-ratio: 3) and (orientation: portrait)", url: "/splash-1284x2778.png" },
      { media: "screen and (device-width: 390px) and (device-height: 844px) and (-webkit-device-pixel-ratio: 3) and (orientation: portrait)", url: "/splash-1170x2532.png" },
      { media: "screen and (device-width: 375px) and (device-height: 812px) and (-webkit-device-pixel-ratio: 3) and (orientation: portrait)", url: "/splash-1125x2436.png" },
      { media: "screen and (device-width: 414px) and (device-height: 896px) and (-webkit-device-pixel-ratio: 3) and (orientation: portrait)", url: "/splash-1242x2688.png" },
      { media: "screen and (device-width: 414px) and (device-height: 896px) and (-webkit-device-pixel-ratio: 2) and (orientation: portrait)", url: "/splash-828x1792.png" },
      { media: "screen and (device-width: 375px) and (device-height: 667px) and (-webkit-device-pixel-ratio: 2) and (orientation: portrait)", url: "/splash-750x1334.png" },
      { media: "screen and (device-width: 1024px) and (device-height: 1366px) and (-webkit-device-pixel-ratio: 2) and (orientation: portrait)", url: "/splash-2048x2732.png" },
      { media: "screen and (device-width: 834px) and (device-height: 1194px) and (-webkit-device-pixel-ratio: 2) and (orientation: portrait)", url: "/splash-1668x2388.png" },
      { media: "screen and (device-width: 820px) and (device-height: 1180px) and (-webkit-device-pixel-ratio: 2) and (orientation: portrait)", url: "/splash-1640x2360.png" },
      { media: "screen and (device-width: 810px) and (device-height: 1080px) and (-webkit-device-pixel-ratio: 2) and (orientation: portrait)", url: "/splash-1620x2160.png" },
    ],
  },
  icons: {
    apple: "/apple-touch-icon.png",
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
