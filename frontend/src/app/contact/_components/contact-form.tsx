/*
 * Praxis924 — the public contact form.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect, useState } from "react"
import { Send, CheckCircle2, AlertCircle, Loader2 } from "lucide-react"
import { contactService, type ContactTopic } from "@/domains/administration/api/contact-service"
import { useAuthStore } from "@/shared/session/use-auth-store"

const TOPICS: { value: ContactTopic; label: string; hint: string }[] = [
  { value: "general", label: "General question", hint: "Anything that doesn't fit the other boxes." },
  { value: "bug", label: "Something's broken", hint: "A page, a feature, or a flow that didn't work." },
  { value: "content", label: "A lesson is wrong", hint: "Inaccurate, outdated, or confusing content." },
  { value: "contribute", label: "I want to contribute", hint: "Writing lessons or helping build the platform." },
  { value: "partnership", label: "Team or partnership", hint: "Using Praxis924 with a team, or working together." },
]

const MESSAGE_MIN = 20
const MESSAGE_MAX = 5000

export function ContactForm() {
  const [name, setName] = useState("")
  const [email, setEmail] = useState("")
  const [topic, setTopic] = useState<ContactTopic>("general")
  const [message, setMessage] = useState("")
  const [website, setWebsite] = useState("") // honeypot
  const [status, setStatus] = useState<"idle" | "sending" | "sent" | "error">("idle")
  const [error, setError] = useState<string | null>(null)

  // Prefill from the session when there is one — a logged-in user shouldn't have
  // to retype what we already know. Gated behind an effect (not read during
  // render) because the auth store hydrates from localStorage: branching on it
  // in the first paint hydration-mismatches (React #418).
  const user = useAuthStore((s) => s.user)
  useEffect(() => {
    if (user) {
      setName((prev) => prev || user.full_name || "")
      setEmail((prev) => prev || user.email || "")
    }
  }, [user])

  const messageTooShort = message.trim().length > 0 && message.trim().length < MESSAGE_MIN
  const canSubmit =
    name.trim().length >= 2 &&
    /.+@.+\..+/.test(email) &&
    message.trim().length >= MESSAGE_MIN &&
    status !== "sending"

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault()
    if (!canSubmit) return
    setStatus("sending")
    setError(null)
    try {
      await contactService.submit({ name: name.trim(), email: email.trim(), topic, message: message.trim(), website })
      setStatus("sent")
    } catch {
      // The API answers every spam/rate-limit path with success by design, so a
      // failure here is a genuine transport/validation problem. Surface the
      // mailto fallback rather than stranding someone with a dead form.
      setStatus("error")
      setError("We couldn't send that. Please try again, or email us directly at jayantsingh924@gmail.com.")
    }
  }

  if (status === "sent") {
    return (
      <div className="glass-card rounded-3xl p-8 sm:p-10 flex flex-col items-center text-center gap-4">
        <div className="w-14 h-14 rounded-2xl bg-primary/10 border border-primary/20 flex items-center justify-center">
          <CheckCircle2 className="w-7 h-7 text-primary" />
        </div>
        <h2 className="font-['Geist'] text-2xl font-bold text-on-surface">Message sent</h2>
        <p className="text-on-surface-variant text-sm max-w-md leading-relaxed">
          Thanks — it landed, and a real person will read it. We&apos;ve emailed a confirmation to{" "}
          <span className="text-on-surface font-medium break-all">{email}</span>. Expect a reply within a couple of days.
        </p>
        <button
          onClick={() => {
            setMessage("")
            setStatus("idle")
          }}
          className="mt-2 text-sm font-bold text-primary hover:underline underline-offset-4"
        >
          Send another message
        </button>
      </div>
    )
  }

  return (
    <form onSubmit={onSubmit} className="glass-card rounded-3xl p-6 sm:p-8 flex flex-col gap-6" noValidate>
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-5">
        <div className="flex flex-col gap-2">
          <label htmlFor="contact-name" className="text-xs font-['JetBrains_Mono'] uppercase tracking-widest text-on-surface-variant/60">
            Your name
          </label>
          <input
            id="contact-name"
            name="name"
            type="text"
            autoComplete="name"
            required
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Ada Lovelace"
            className="bg-surface-container-lowest border border-outline-variant/20 rounded-xl px-4 py-3 text-sm text-on-surface placeholder:text-on-surface-variant/30 focus:border-primary/50 focus:outline-none transition-colors"
          />
        </div>
        <div className="flex flex-col gap-2">
          <label htmlFor="contact-email" className="text-xs font-['JetBrains_Mono'] uppercase tracking-widest text-on-surface-variant/60">
            Your email
          </label>
          <input
            id="contact-email"
            name="email"
            type="email"
            autoComplete="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="you@example.com"
            className="bg-surface-container-lowest border border-outline-variant/20 rounded-xl px-4 py-3 text-sm text-on-surface placeholder:text-on-surface-variant/30 focus:border-primary/50 focus:outline-none transition-colors"
          />
        </div>
      </div>

      <fieldset className="flex flex-col gap-3">
        <legend className="text-xs font-['JetBrains_Mono'] uppercase tracking-widest text-on-surface-variant/60 mb-3">
          What&apos;s this about?
        </legend>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          {TOPICS.map((t) => (
            <label
              key={t.value}
              className={`flex flex-col gap-1 px-4 py-3 rounded-xl border cursor-pointer transition-colors ${
                topic === t.value
                  ? "border-primary/50 bg-primary/8"
                  : "border-outline-variant/20 bg-surface-container-lowest hover:border-outline-variant/40"
              }`}
            >
              <span className="flex items-center gap-2.5">
                <input
                  type="radio"
                  name="topic"
                  value={t.value}
                  checked={topic === t.value}
                  onChange={() => setTopic(t.value)}
                  className="accent-primary"
                />
                <span className="text-sm font-medium text-on-surface">{t.label}</span>
              </span>
              <span className="text-xs text-on-surface-variant/50 pl-6 leading-relaxed">{t.hint}</span>
            </label>
          ))}
        </div>
      </fieldset>

      <div className="flex flex-col gap-2">
        <label htmlFor="contact-message" className="text-xs font-['JetBrains_Mono'] uppercase tracking-widest text-on-surface-variant/60">
          Your message
        </label>
        <textarea
          id="contact-message"
          name="message"
          required
          rows={7}
          maxLength={MESSAGE_MAX}
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          placeholder="Tell us what happened, what you expected, or what you need. Specifics help — a lesson name, a page URL, what you clicked."
          className="bg-surface-container-lowest border border-outline-variant/20 rounded-xl px-4 py-3 text-sm text-on-surface placeholder:text-on-surface-variant/30 focus:border-primary/50 focus:outline-none transition-colors resize-y min-h-[140px]"
        />
        <div className="flex justify-between items-center gap-4 text-[10px] font-['JetBrains_Mono'] uppercase tracking-widest">
          <span className={messageTooShort ? "text-amber-400/80" : "text-on-surface-variant/40"}>
            {messageTooShort ? `At least ${MESSAGE_MIN} characters` : "A few sentences is plenty"}
          </span>
          <span className="text-on-surface-variant/40 shrink-0">
            {message.length}/{MESSAGE_MAX}
          </span>
        </div>
      </div>

      {/* Honeypot. Hidden from people (and from screen readers via aria-hidden +
          tabIndex), but present in the DOM for bots that fill every field. Uses
          inline positioning rather than display:none — some bots skip fields that
          are outright hidden, which would defeat the trap. */}
      <div aria-hidden="true" style={{ position: "absolute", left: "-9999px", top: "-9999px" }}>
        <label htmlFor="contact-website">Website (leave this empty)</label>
        <input
          id="contact-website"
          name="website"
          type="text"
          tabIndex={-1}
          autoComplete="off"
          value={website}
          onChange={(e) => setWebsite(e.target.value)}
        />
      </div>

      {status === "error" && error && (
        <div className="flex items-start gap-3 px-4 py-3 rounded-xl bg-red-500/8 border border-red-500/25" role="alert">
          <AlertCircle className="w-4 h-4 text-red-400 shrink-0 mt-0.5" />
          <p className="text-sm text-red-300/90 leading-relaxed">{error}</p>
        </div>
      )}

      <div className="flex flex-col sm:flex-row sm:items-center gap-4 sm:justify-between">
        <p className="text-xs text-on-surface-variant/40 leading-relaxed order-2 sm:order-1">
          We use your email only to reply. See the{" "}
          <a href="/privacy" className="text-primary/70 hover:text-primary underline underline-offset-2">
            privacy policy
          </a>
          .
        </p>
        <button
          type="submit"
          disabled={!canSubmit}
          className="order-1 sm:order-2 bg-primary text-on-primary px-7 py-3.5 rounded-xl font-bold flex items-center justify-center gap-2.5 hover:shadow-[0_0_25px_rgba(16,224,160,0.3)] transition-all active:scale-95 disabled:opacity-40 disabled:cursor-not-allowed disabled:shadow-none disabled:active:scale-100 shrink-0"
        >
          {status === "sending" ? (
            <>
              <Loader2 className="w-4 h-4 animate-spin" />
              Sending…
            </>
          ) : (
            <>
              Send message
              <Send className="w-4 h-4" />
            </>
          )}
        </button>
      </div>
    </form>
  )
}
