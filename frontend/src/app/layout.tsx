/*
 * Praxis924 — AI-powered skill practice workspace for software engineers.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 * Proprietary and confidential. See the LICENSE file for terms.
 */
import "./globals.css"
import type { Metadata } from "next"

export const metadata: Metadata = {
  title: "Praxis924",
  description: "AI-Powered Technical Skill Practice platform",
  authors: [{ name: "Jayant Singh", url: "mailto:jayantsingh924@gmail.com" }],
  creator: "Jayant Singh",
  applicationName: "Praxis924",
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
      </body>
    </html>
  )
}
