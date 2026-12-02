// Praxis924 — /roadmap keeps working; the Journey lives at /journey. © 2026 Jayant Singh. Licensed under the MIT License; see LICENSE.
import { redirect } from "next/navigation"

/**
 * ADR 0031 Am.3 R1. The nav said "Your Journey" while the URL said `/roadmap`, and
 * everyone opening it — learners and this project's own sessions alike — expected both
 * a story and a roadmap. That mismatch is a standing cause of the page's drift, so the
 * page moved to `/journey` and this redirect keeps every existing link, bookmark and
 * deep link alive. Permanent: the old path is not coming back.
 */
export default function RoadmapRedirect() {
  redirect("/journey")
}
