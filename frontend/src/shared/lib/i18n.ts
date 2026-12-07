/*
 * Praxis924 — static UI string localization infrastructure (Phase 4).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * 🔒 LOCKED (owner ruling, 2026-08-21): Hindi mode is a HINGLISH LEARNING
 * EXPERIENCE, not a Hindi-localized APPLICATION. Product/UI chrome — Submit,
 * Next, Continue, Review, Practice, Try Again, Start Learning, View Progress,
 * etc. — stays English in BOTH languages. This file exists for the small set
 * of genuinely prose/motivational strings where a Hinglish register adds real
 * value, not to translate every label. Do NOT add a `hi` entry to a key just
 * because the infrastructure now makes it possible — most keys should have no
 * `hi` entry at all, and that absence is a decision, not a gap (see the
 * PASSTHROUGH keys below, kept explicit precisely so "not translated" reads
 * as deliberate).
 *
 * "Do NOT duplicate UI components just because they have two languages"
 * (CLAUDE.md) — this is a plain string lookup, not a second component tree.
 */
import { useAuthStore } from "@/shared/session/use-auth-store"

export type LanguageCode = "en" | "hi"

interface StringEntry {
  en: string
  /** Omit entirely when the string should stay English in Hindi mode too —
   *  see the module doc above. Never add a `hi` value that just repeats `en`;
   *  an absent key already falls back to English (see `t()`). */
  hi?: string
}

/**
 * Product/UI labels that stay English in BOTH languages, listed explicitly so
 * a reviewer can see "yes, this was considered and deliberately left English"
 * rather than wondering whether it was forgotten. These are NOT looked up
 * through `t()` at all — components just render the literal English text,
 * same as before this feature existed. This list is documentation, not code.
 */
export const PRODUCT_CHROME_STAYS_ENGLISH = [
  "Submit", "Next", "Continue", "Review", "Practice", "Try Again",
  "Start Learning", "View Progress", "Correct", "Dashboard",
] as const;

const STRINGS: Record<string, StringEntry> = {
  // Progress page motivational line (app/(dashboard)/progress/page.tsx) — the
  // first real Phase 4 slice: simple, self-contained, genuinely prose, not a
  // button/label, not governed by the dashboard's Journey Authority ADRs.
  "progress.motivation.noActivity": {
    en: "Your journey starts with a single lesson. Let's go!",
    hi: "Tumhari journey ek single lesson se shuru hoti hai. Chalo shuru karte hain!",
  },
  "progress.motivation.streak": {
    en: "🔥 {days}-day streak — keep the fire alive!",
    hi: "🔥 {days}-din ka streak — isko banaye rakho!",
  },
  "progress.motivation.overHalfway": {
    en: "Over halfway there. Outstanding work!",
    hi: "Aadhe se zyada ho gaya. Bahut badhiya kaam!",
  },
  "progress.motivation.default": {
    en: "Every lesson is a step forward. Keep going!",
    hi: "Har lesson ek step forward hai. Aise hi lage raho!",
  },
};

/** Resolve one string for the given language, with `{placeholder}` substitution.
 * Falls back to English when no Hindi copy exists yet (never breaks the UI),
 * and to the key itself when the key is unknown (a visible dev-time signal
 * instead of a silent blank — same "fail open, stay visible" instinct as the
 * rest of this feature). */
export function t(key: string, language: LanguageCode, vars?: Record<string, string | number>): string {
  const entry = STRINGS[key];
  if (!entry) return key;
  let text = (language === "hi" && entry.hi) ? entry.hi : entry.en;
  if (vars) {
    for (const [name, value] of Object.entries(vars)) {
      text = text.replace(`{${name}}`, String(value));
    }
  }
  return text;
}

/** Reads the learner's stored preference straight from the auth store — no
 *  separate "current UI language" state to drift out of sync with it. */
export function useLanguage(): LanguageCode {
  return useAuthStore((s) => (s.user?.preferred_language === "hi" ? "hi" : "en"));
}

export function useT() {
  const language = useLanguage();
  return (key: string, vars?: Record<string, string | number>) => t(key, language, vars);
}
