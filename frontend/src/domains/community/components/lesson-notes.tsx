/*
 * Praxis924 — personal notes drawer for the lesson viewer (private to the author).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect, useState } from "react"
import { NotebookPen, Trash2, Pencil, Check, Sparkles } from "lucide-react"
import { engagementService, LessonNote } from "../api/engagement-service"
import { SidePanel } from "@/shared/ui/side-panel"

function timeAgo(iso: string): string {
  const seconds = Math.max(0, (Date.now() - new Date(iso).getTime()) / 1000)
  if (seconds < 60) return "just now"
  if (seconds < 3600) return `${Math.floor(seconds / 60)}m ago`
  if (seconds < 86400) return `${Math.floor(seconds / 3600)}h ago`
  if (seconds < 604800) return `${Math.floor(seconds / 86400)}d ago`
  return new Date(iso).toLocaleDateString(undefined, { month: "short", day: "numeric" })
}

export function LessonNotes({ lessonId }: { lessonId: string }) {
  const [open, setOpen] = useState(false)
  const [notes, setNotes] = useState<LessonNote[]>([])
  const [draft, setDraft] = useState("")
  const [saving, setSaving] = useState(false)
  const [editingId, setEditingId] = useState<string | null>(null)
  const [editDraft, setEditDraft] = useState("")

  const reload = () => {
    engagementService.listLessonNotes(lessonId).then(setNotes).catch(() => {})
  }

  useEffect(() => {
    if (open) reload()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open, lessonId])

  const create = async () => {
    const content = draft.trim()
    if (!content || saving) return
    setSaving(true)
    try {
      await engagementService.createNote(lessonId, content)
      setDraft("")
      reload()
    } finally {
      setSaving(false)
    }
  }

  const startEdit = (n: LessonNote) => {
    setEditingId(n.id)
    setEditDraft(n.content)
  }

  const saveEdit = async (noteId: string) => {
    const content = editDraft.trim()
    if (!content) return
    await engagementService.updateNote(noteId, content)
    setEditingId(null)
    reload()
  }

  const remove = async (noteId: string) => {
    await engagementService.deleteNote(noteId)
    reload()
  }

  // Fetch once on mount too, so the top-bar trigger can show a note count
  // badge even before the drawer has ever been opened.
  useEffect(() => {
    reload()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [lessonId])

  return (
    <>
      {/* Inline trigger — lives in the lesson viewer's sticky top action bar
          (next to Like/Bookmark/Ask Lucy/Share/Focus), not a floating button.
          A floating pill here used to sit on top of the reading content
          whenever the page was scrolled near the bottom. */}
      <button
        onClick={() => setOpen((v) => !v)}
        title="My notes"
        className="relative inline-flex items-center justify-center w-11 h-11 md:w-8 md:h-8 rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-[#233029] transition-colors"
      >
        <NotebookPen className="w-4 h-4" />
        {notes.length > 0 && (
          <span className="absolute -top-1 -right-1 min-w-[14px] h-[14px] px-0.5 rounded-full bg-primary text-[#04261b] text-[9px] font-bold flex items-center justify-center leading-none">
            {notes.length > 9 ? "9+" : notes.length}
          </span>
        )}
      </button>

      <SidePanel
        open={open}
        onClose={() => setOpen(false)}
        title="My Notes"
        subtitle={notes.length === 0 ? "private to you" : `${notes.length} note${notes.length === 1 ? "" : "s"} · private to you`}
        footer={
          <div className="p-3 space-y-2">
            <textarea
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) create()
              }}
              placeholder="Write a note… (⌘/Ctrl + Enter to save)"
              rows={5}
              className="w-full max-h-64 bg-[#18221d] border border-[#3a4a40]/30 rounded-xl px-3 py-2.5 text-xs text-on-surface leading-relaxed placeholder:text-on-surface-variant/50 focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary/40 transition-all resize-y"
            />
            <button
              onClick={create}
              disabled={saving || !draft.trim()}
              className="w-full inline-flex items-center justify-center gap-1.5 py-2.5 bg-primary hover:shadow-[0_0_20px_rgba(16,224,160,0.35)] disabled:opacity-40 disabled:shadow-none text-[#04261b] rounded-xl text-xs font-bold transition-all active:scale-[0.99]"
            >
              {saving ? (
                <>
                  <Sparkles className="w-3.5 h-3.5 animate-pulse" /> Saving…
                </>
              ) : (
                "Add note"
              )}
            </button>
          </div>
        }
      >
        <div className="p-4 space-y-3">
          {notes.length === 0 ? (
            <div className="flex flex-col items-center text-center px-6 pt-14">
              <div className="w-16 h-16 rounded-2xl bg-primary/15 border border-primary/30 shadow-[0_0_24px_rgba(16,224,160,0.15)] grid place-items-center mb-5">
                <NotebookPen className="w-7 h-7 text-primary" />
              </div>
              <p className="text-base font-bold text-on-surface">No notes yet</p>
              <p className="text-xs text-on-surface-variant mt-2 max-w-[15rem] leading-relaxed">
                Jot down anything worth remembering from this lesson — only you can see it.
              </p>
              <div className="mt-10 flex flex-col items-center gap-1.5 text-on-surface-variant/40">
                <span className="text-[10px] font-mono uppercase tracking-widest">Start writing below</span>
                <svg width="14" height="20" viewBox="0 0 14 20" fill="none" className="animate-pulse">
                  <path d="M7 1v16m0 0l-5-5m5 5l5-5" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
              </div>
            </div>
          ) : (
            notes.map((n, i) => (
              <div
                key={n.id}
                style={{ animationDelay: `${Math.min(i, 6) * 40}ms` }}
                className="group animate-rise bg-[#18221d] border border-[#3a4a40]/20 border-l-2 border-l-primary/50 rounded-xl p-3.5 hover:border-primary/30 hover:bg-[#1c2822] transition-colors"
              >
                {editingId === n.id ? (
                  <div className="space-y-2">
                    <textarea
                      value={editDraft}
                      onChange={(e) => setEditDraft(e.target.value)}
                      rows={4}
                      autoFocus
                      className="w-full max-h-56 bg-[#0f1714] border border-primary/30 rounded-lg px-2.5 py-2 text-xs text-on-surface leading-relaxed focus:outline-none focus:ring-2 focus:ring-primary/40 resize-y"
                    />
                    <div className="flex items-center gap-3">
                      <button
                        onClick={() => saveEdit(n.id)}
                        className="inline-flex items-center gap-1 text-xs font-semibold text-primary hover:underline"
                      >
                        <Check className="w-3.5 h-3.5" /> Save
                      </button>
                      <button
                        onClick={() => setEditingId(null)}
                        className="text-xs text-on-surface-variant hover:text-on-surface"
                      >
                        Cancel
                      </button>
                    </div>
                  </div>
                ) : (
                  <>
                    <p className="text-[13px] text-on-surface whitespace-pre-wrap leading-relaxed">{n.content}</p>
                    <div className="flex items-center justify-between mt-2.5 pt-2 border-t border-[#3a4a40]/10">
                      <span className="text-[10px] font-mono text-on-surface-variant/50 uppercase tracking-wide">
                        {timeAgo(n.created_at)}
                      </span>
                      <div className="flex items-center gap-1 opacity-60 group-hover:opacity-100 transition-opacity">
                        <button
                          onClick={() => startEdit(n)}
                          title="Edit note"
                          className="p-1 rounded-md text-on-surface-variant hover:text-primary hover:bg-primary/10 transition-colors"
                        >
                          <Pencil className="w-3.5 h-3.5" />
                        </button>
                        <button
                          onClick={() => remove(n.id)}
                          title="Delete note"
                          className="p-1 rounded-md text-on-surface-variant hover:text-red-300 hover:bg-red-500/10 transition-colors"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    </div>
                  </>
                )}
              </div>
            ))
          )}
        </div>
      </SidePanel>
    </>
  )
}
