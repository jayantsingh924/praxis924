/*
 * Praxis924 — personal notes drawer for the lesson viewer (private to the author).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
"use client"

import { useEffect, useState } from "react"
import { NotebookPen, X, Trash2, Pencil, Check } from "lucide-react"
import { engagementService, LessonNote } from "../services/engagement-service"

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

  return (
    <>
      {/* Floating toggle — mirrors the tutor's floating button, offset to its left */}
      <button
        onClick={() => setOpen((v) => !v)}
        className="fixed bottom-6 right-[11.5rem] z-[60] inline-flex items-center gap-2 pl-4 pr-5 py-3.5 rounded-full bg-[#18221d] text-on-surface border border-[#3a4a40]/30 shadow-xl hover:scale-105 active:scale-95 transition-transform font-bold"
      >
        <NotebookPen className="w-5 h-5 text-primary" />
        <span className="text-sm font-bold">Notes</span>
      </button>

      {open && <div className="fixed inset-0 z-[60] bg-black/40 sm:hidden" onClick={() => setOpen(false)} />}

      <div
        className={`fixed top-0 right-0 z-[61] h-screen w-full sm:w-96 bg-[#0f1714] border-l border-[#3a4a40]/20 shadow-2xl flex flex-col transition-transform duration-300 ${
          open ? "translate-x-0" : "translate-x-full"
        }`}
      >
        <div className="p-4 bg-[#0a100d] border-b border-[#3a4a40]/15 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <NotebookPen className="w-5 h-5 text-primary shrink-0" />
            <h4 className="text-sm font-bold text-on-surface">My Notes</h4>
          </div>
          <button onClick={() => setOpen(false)} className="p-1.5 rounded-lg bg-[#18221d] text-on-surface-variant hover:text-on-surface">
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-4 space-y-3">
          {notes.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center text-center px-6 text-on-surface-variant">
              <NotebookPen className="w-8 h-8 mb-2 opacity-40" />
              <p className="text-xs font-semibold text-on-surface">No notes yet</p>
              <p className="text-[10px] mt-1">Jot down anything you want to remember from this lesson — private to you.</p>
            </div>
          ) : (
            notes.map((n) => (
              <div key={n.id} className="bg-[#18221d] border border-[#3a4a40]/15 rounded-xl p-3">
                {editingId === n.id ? (
                  <div className="space-y-2">
                    <textarea
                      value={editDraft}
                      onChange={(e) => setEditDraft(e.target.value)}
                      rows={3}
                      className="w-full bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-2.5 py-2 text-xs text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40"
                    />
                    <button
                      onClick={() => saveEdit(n.id)}
                      className="inline-flex items-center gap-1 text-xs text-primary hover:underline"
                    >
                      <Check className="w-3.5 h-3.5" /> Save
                    </button>
                  </div>
                ) : (
                  <>
                    <p className="text-xs text-on-surface whitespace-pre-wrap leading-relaxed">{n.content}</p>
                    <div className="flex items-center justify-between mt-2">
                      <span className="text-[10px] text-on-surface-variant">
                        {new Date(n.created_at).toLocaleDateString()}
                      </span>
                      <div className="flex items-center gap-2">
                        <button onClick={() => startEdit(n)} className="text-on-surface-variant hover:text-on-surface">
                          <Pencil className="w-3.5 h-3.5" />
                        </button>
                        <button onClick={() => remove(n.id)} className="text-on-surface-variant hover:text-red-300">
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

        <div className="p-3 bg-[#0a100d] border-t border-[#3a4a40]/15 space-y-2">
          <textarea
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            placeholder="Write a note…"
            rows={2}
            className="w-full bg-[#0f1714] border border-[#3a4a40]/30 rounded-xl px-3 py-2 text-xs text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40"
          />
          <button
            onClick={create}
            disabled={saving || !draft.trim()}
            className="w-full py-2 bg-primary hover:opacity-90 disabled:opacity-50 text-[#04261b] rounded-xl text-xs font-bold transition-all"
          >
            Add note
          </button>
        </div>
      </div>
    </>
  )
}
