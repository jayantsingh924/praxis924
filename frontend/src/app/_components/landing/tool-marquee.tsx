// Copyright © 2026 Jayant Singh <jayantsingh924@gmail.com>. Proprietary — see LICENSE.
"use client"

/**
 * A slow horizontal band of the tooling this curriculum actually teaches against.
 *
 * ⚠️ These are NOT customer logos and must never be styled to look like them.
 *
 * A row of third-party brand names under a hero is the standard "trusted by" trope,
 * and reading it that way here would be a false claim — none of these companies use
 * or endorse Praxis924. So it ships as low-contrast plain text with an explicit
 * "what you'll practise against" label, no logos, no "trusted by" copy. The same
 * honesty rule the landing page already applies to metrics (`no vanity metrics`)
 * applies to implied endorsement.
 *
 * Reuses the existing `ticker` keyframe from globals.css rather than adding another.
 * The list is duplicated once because `ticker` translates by -50%: the second copy
 * is what makes the wrap seamless.
 */

const TOOLS = [
  "Python",
  "FastAPI",
  "TypeScript",
  "React",
  "Next.js",
  "PostgreSQL",
  "Docker",
  "Redis",
  "System Design",
  "Algorithms",
  "SQL",
  "Git",
] as const

export function ToolMarquee() {
  return (
    <section className="py-10 sm:py-14 border-y border-primary/5 overflow-hidden">
      <p className="text-center text-[10px] sm:text-[11px] font-['JetBrains_Mono'] uppercase tracking-[0.25em] text-on-surface-variant/40 mb-6 px-4">
        What you&apos;ll practise against
      </p>
      <div className="marquee-mask">
        {/* aria-hidden + a real list for assistive tech would be duplicate content;
            the label above already states the point, and an infinitely scrolling
            band of nouns is noise to a screen reader. */}
        <div className="flex w-max ticker-content gap-10 sm:gap-16" aria-hidden>
          {[...TOOLS, ...TOOLS].map((tool, i) => (
            <span
              key={`${tool}-${i}`}
              className="font-['JetBrains_Mono'] text-lg sm:text-2xl text-on-surface-variant/20 whitespace-nowrap select-none"
            >
              {tool}
            </span>
          ))}
        </div>
      </div>
    </section>
  )
}

export default ToolMarquee
