/*
 * Praxis924 — lesson contribution submission page.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect, useState } from "react"
import { PenLine, Send, Loader2, CheckCircle2, AlertCircle, ChevronDown } from "lucide-react"
import { contributionService, ContributionOut } from "@/domains/community/api/contribution-service"
import { contentService } from "@/domains/curriculum/api/content-service"
import type { Technology } from "@/domains/curriculum/types"

const LEVELS = ["basic", "intermediate", "advanced"]

export default function ContributePage() {
  const [title, setTitle] = useState("")
  const [topic, setTopic] = useState("")
  const [level, setLevel] = useState("basic")
  const [frameworkId, setFrameworkId] = useState("")
  const [notes, setNotes] = useState("")
  const [content, setContent] = useState("")
  const [submitting, setSubmitting] = useState(false)
  const [submitted, setSubmitted] = useState<ContributionOut | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [techs, setTechs] = useState<Technology[]>([])
  const [frameworks, setFrameworks] = useState<{ id: string; name: string }[]>([])
  const [selectedTech, setSelectedTech] = useState("")
  const [mySubmissions, setMySubmissions] = useState<ContributionOut[]>([])

  useEffect(() => {
    contentService.listTechnologies().then(setTechs).catch(() => {})
    contributionService.myContributions().then(setMySubmissions).catch(() => {})
  }, [])

  useEffect(() => {
    if (!selectedTech) { setFrameworks([]); setFrameworkId(""); return }
    // Flattened from the Learner Projection tree — the flat frameworks endpoint is retired.
    contentService.listLearnerPaths(selectedTech).then(setFrameworks).catch(() => {})
  }, [selectedTech])

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!title.trim() || !content.trim()) {
      setError("Title and lesson content are required.")
      return
    }
    if (content.trim().length < 50) {
      setError("Lesson content must be at least 50 characters.")
      return
    }
    setSubmitting(true)
    setError(null)
    try {
      const result = await contributionService.submit({
        title: title.trim(),
        topic: topic.trim() || undefined,
        level,
        framework_id: frameworkId || undefined,
        content_markdown: content.trim(),
        notes: notes.trim() || undefined,
      })
      setSubmitted(result)
      setMySubmissions((prev) => [result, ...prev])
    } catch {
      setError("Failed to submit. Please try again.")
    } finally {
      setSubmitting(false)
    }
  }

  if (submitted) {
    return (
      <div className="max-w-xl mx-auto space-y-6 text-center py-12">
        <CheckCircle2 className="w-14 h-14 text-primary mx-auto" />
        <h1 className="text-2xl font-bold text-on-surface">Submitted!</h1>
        <p className="text-on-surface-variant">
          Your lesson <span className="text-on-surface font-bold">&quot;{submitted.title}&quot;</span> has been sent for
          admin review. You&apos;ll see the status under &quot;My Contributions&quot; below.
        </p>
        <button
          onClick={() => { setSubmitted(null); setTitle(""); setTopic(""); setContent(""); setNotes("") }}
          className="mx-auto flex items-center gap-2 bg-primary text-[#04261b] font-bold px-5 py-2.5 rounded-xl hover:opacity-90 transition-all"
        >
          Submit another
        </button>
      </div>
    )
  }

  return (
    <div className="space-y-8 max-w-2xl mx-auto">
      <div>
        <h1 className="text-2xl font-bold text-on-surface flex items-center gap-2">
          <PenLine className="w-6 h-6 text-primary" /> Contribute a Lesson
        </h1>
        <p className="text-on-surface-variant text-sm mt-1">
          Share your knowledge. Write a lesson in Markdown and submit it for review — once approved it
          becomes part of the curriculum.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="space-y-5">
        {/* Title */}
        <div>
          <label className="block text-xs font-bold text-on-surface-variant uppercase tracking-wider mb-1.5">
            Lesson Title *
          </label>
          <input
            required
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="e.g. Python Decorators Explained"
            className="w-full bg-[#18221d] border border-[#3a4a40]/30 rounded-xl px-4 py-2.5 text-on-surface placeholder:text-on-surface-variant focus:outline-none focus:border-primary/60 transition-colors"
          />
        </div>

        {/* Topic + Level */}
        <div className="grid sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-bold text-on-surface-variant uppercase tracking-wider mb-1.5">
              Topic / Concept
            </label>
            <input
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
              placeholder="e.g. Metaprogramming"
              className="w-full bg-[#18221d] border border-[#3a4a40]/30 rounded-xl px-4 py-2.5 text-on-surface placeholder:text-on-surface-variant focus:outline-none focus:border-primary/60 transition-colors"
            />
          </div>
          <div>
            <label className="block text-xs font-bold text-on-surface-variant uppercase tracking-wider mb-1.5">
              Level
            </label>
            <div className="relative">
              <select
                value={level}
                onChange={(e) => setLevel(e.target.value)}
                className="w-full appearance-none bg-[#18221d] border border-[#3a4a40]/30 rounded-xl px-4 py-2.5 text-on-surface focus:outline-none focus:border-primary/60 transition-colors"
              >
                {LEVELS.map((l) => <option key={l} value={l} className="capitalize">{l.charAt(0).toUpperCase() + l.slice(1)}</option>)}
              </select>
              <ChevronDown className="absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 text-on-surface-variant pointer-events-none" />
            </div>
          </div>
        </div>

        {/* Technology + Framework */}
        <div className="grid sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-bold text-on-surface-variant uppercase tracking-wider mb-1.5">
              Technology (optional)
            </label>
            <div className="relative">
              <select
                value={selectedTech}
                onChange={(e) => setSelectedTech(e.target.value)}
                className="w-full appearance-none bg-[#18221d] border border-[#3a4a40]/30 rounded-xl px-4 py-2.5 text-on-surface focus:outline-none focus:border-primary/60 transition-colors"
              >
                <option value="">— Select technology</option>
                {techs.map((t) => <option key={t.id} value={t.slug}>{t.name}</option>)}
              </select>
              <ChevronDown className="absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 text-on-surface-variant pointer-events-none" />
            </div>
          </div>
          <div>
            <label className="block text-xs font-bold text-on-surface-variant uppercase tracking-wider mb-1.5">
              Framework (optional)
            </label>
            <div className="relative">
              <select
                value={frameworkId}
                onChange={(e) => setFrameworkId(e.target.value)}
                disabled={!selectedTech}
                className="w-full appearance-none bg-[#18221d] border border-[#3a4a40]/30 rounded-xl px-4 py-2.5 text-on-surface focus:outline-none focus:border-primary/60 transition-colors disabled:opacity-50"
              >
                <option value="">— Select framework</option>
                {frameworks.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}
              </select>
              <ChevronDown className="absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 text-on-surface-variant pointer-events-none" />
            </div>
          </div>
        </div>

        {/* Content */}
        <div>
          <label className="block text-xs font-bold text-on-surface-variant uppercase tracking-wider mb-1.5">
            Lesson Content (Markdown) *
          </label>
          <textarea
            required
            value={content}
            onChange={(e) => setContent(e.target.value)}
            rows={14}
            placeholder={"# Introduction\n\nWrite your lesson here in Markdown...\n\n## Key Concepts\n\n...\n\n## Examples\n\n```python\n# code here\n```"}
            className="w-full bg-[#18221d] border border-[#3a4a40]/30 rounded-xl px-4 py-3 text-on-surface font-mono text-sm placeholder:text-on-surface-variant focus:outline-none focus:border-primary/60 transition-colors resize-y"
          />
          <p className="text-xs text-on-surface-variant mt-1">{content.length} chars · min 50</p>
        </div>

        {/* Notes */}
        <div>
          <label className="block text-xs font-bold text-on-surface-variant uppercase tracking-wider mb-1.5">
            Notes for Reviewer (optional)
          </label>
          <textarea
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            rows={2}
            placeholder="Any context, sources, or things to check…"
            className="w-full bg-[#18221d] border border-[#3a4a40]/30 rounded-xl px-4 py-2.5 text-on-surface placeholder:text-on-surface-variant focus:outline-none focus:border-primary/60 transition-colors resize-none"
          />
        </div>

        {error && (
          <div className="flex items-center gap-2 rounded-lg bg-red-500/10 border border-red-500/20 p-3 text-sm text-red-400">
            <AlertCircle className="w-4 h-4 shrink-0" /> {error}
          </div>
        )}

        <button
          type="submit"
          disabled={submitting}
          className="w-full flex items-center justify-center gap-2 bg-primary text-[#04261b] font-bold px-5 py-3 rounded-xl shadow-[0_4px_16px_rgba(16,224,160,0.2)] hover:opacity-90 active:scale-95 transition-all disabled:opacity-60"
        >
          {submitting ? <Loader2 className="w-5 h-5 animate-spin" /> : <Send className="w-5 h-5" />}
          {submitting ? "Submitting…" : "Submit for Review"}
        </button>
      </form>

      {/* My past submissions */}
      {mySubmissions.length > 0 && (
        <div>
          <h2 className="text-lg font-bold text-on-surface mb-3">My Submissions</h2>
          <div className="space-y-2">
            {mySubmissions.map((s) => (
              <div key={s.id} className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl px-4 py-3 flex items-center justify-between gap-3">
                <div className="min-w-0">
                  <p className="font-bold text-on-surface truncate">{s.title}</p>
                  {s.review_feedback && (
                    <p className="text-xs text-on-surface-variant mt-0.5 truncate">{s.review_feedback}</p>
                  )}
                </div>
                <span className={`text-xs font-bold px-2.5 py-1 rounded-full shrink-0 ${
                  s.status === "approved" ? "bg-emerald-500/10 text-emerald-300" :
                  s.status === "rejected" ? "bg-red-500/10 text-red-400" :
                  "bg-amber-500/10 text-amber-300"
                }`}>
                  {s.status}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
