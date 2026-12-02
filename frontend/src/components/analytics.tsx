/*
 * Praxis924 — privacy-preserving analytics (Plausible).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Plausible specifically, and not GA4, because it sets no cookies and collects no
 * personal data or cross-site identifiers. That's what keeps this site free of a
 * consent banner and keeps the privacy policy's promises true — swapping in an
 * ad-tech analytics script would silently invalidate both.
 *
 * Renders nothing unless NEXT_PUBLIC_PLAUSIBLE_DOMAIN is set, so dev and preview
 * builds don't pollute production stats and no third-party request is made at all.
 */
import Script from "next/script"

const DOMAIN = process.env.NEXT_PUBLIC_PLAUSIBLE_DOMAIN
// Override when self-hosting Plausible; defaults to the hosted service.
const HOST = (process.env.NEXT_PUBLIC_PLAUSIBLE_HOST || "https://plausible.io").replace(/\/+$/, "")

export function Analytics() {
  if (!DOMAIN) return null

  return (
    <Script
      defer
      data-domain={DOMAIN}
      src={`${HOST}/js/script.js`}
      // afterInteractive, not beforeInteractive: analytics must never sit on the
      // critical path of a page the user is waiting for.
      strategy="afterInteractive"
    />
  )
}
