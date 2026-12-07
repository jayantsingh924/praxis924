/*
 * Praxis924 — /robots.txt
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import type { MetadataRoute } from "next"
import { SITE_URL, absoluteUrl } from "@/shared/lib/site"

export default function robots(): MetadataRoute.Robots {
  // A non-production origin (a preview deploy, a staging box) must never be
  // indexed — duplicate content competing with the real domain outranks it about
  // as often as not, and it's a nuisance to undo once Google has cached it.
  const isProductionOrigin = SITE_URL.startsWith("https://") && !SITE_URL.includes("localhost")

  if (!isProductionOrigin) {
    return { rules: [{ userAgent: "*", disallow: "/" }] }
  }

  return {
    rules: [
      {
        userAgent: "*",
        allow: "/",
        // Everything here is either login-gated (a crawler only ever sees an
        // empty shell), single-use token URLs that must never be indexed, or
        // pure API surface. Note this hides them from search, not from people:
        // it is not an access control, which is why the routes are still
        // authenticated server-side.
        disallow: [
          "/admin",
          "/admin/",
          "/api/",
          "/dashboard",
          "/chat",
          "/messages",
          "/notes",
          "/saved",
          "/profile",
          "/progress",
          "/journey",
          "/roadmap",   // the pre-Am.3 URL; still redirects, still private
          "/search",
          "/contribute",
          "/practice/",
          "/onboarding",
          "/verify-email",
          "/reset-password",
          "/forgot-password",
        ],
      },
    ],
    sitemap: absoluteUrl("/sitemap.xml"),
    host: SITE_URL,
  }
}
