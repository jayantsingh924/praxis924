/*
 * Praxis924 — lesson discussion thread: comments, replies, and report action.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect, useState } from "react"
import { MessageCircle, Flag, CornerDownRight } from "lucide-react"
import { discussionService, DiscussionComment } from "../services/discussion-service"

export function LessonDiscussion({ lessonId, canPost }: { lessonId: string; canPost: boolean }) {
  const [comments, setComments] = useState<DiscussionComment[]>([])
  const [draft, setDraft] = useState("")
  const [replyTo, setReplyTo] = useState<string | null>(null)
  const [replyDraft, setReplyDraft] = useState("")
  const [posting, setPosting] = useState(false)

  const reload = () => {
    discussionService.listComments(lessonId).then(setComments).catch(() => {})
  }

  useEffect(reload, [lessonId])

  const post = async (content: string, parentId?: string) => {
    const trimmed = content.trim()
    if (!trimmed || posting) return
    setPosting(true)
    try {
      await discussionService.postComment(lessonId, trimmed, parentId)
      if (parentId) {
        setReplyDraft("")
        setReplyTo(null)
      } else {
        setDraft("")
      }
      reload()
    } catch {
      /* rate-limited or transient — the compose box keeps the draft so the learner can retry */
    } finally {
      setPosting(false)
    }
  }

  const report = async (commentId: string) => {
    try {
      await discussionService.reportComment(commentId, "reported by learner")
    } catch {
      /* best-effort */
    }
  }

  return (
    <section className="bg-[#18221d] border border-[#3a4a40]/20 rounded-2xl p-6">
      <h2 className="text-lg font-bold text-primary mb-4 flex items-center gap-2">
        <MessageCircle className="w-4 h-4" /> Discussion
      </h2>

      {canPost && (
        // Stacks on phones: a side-by-side input+button row overflowed at 375px
        // and pushed Post on top of the textbox. w-full input, right-aligned
        // 44px-tall button below it; side-by-side returns at sm:.
        <div className="flex flex-col sm:flex-row gap-2 mb-6">
          <input
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && post(draft)}
            placeholder="Ask a question or share a thought…"
            className="w-full sm:flex-1 min-w-0 bg-[#0f1714] border border-[#3a4a40]/30 rounded-xl px-3.5 py-2.5 text-sm text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40"
          />
          <button
            onClick={() => post(draft)}
            disabled={posting || !draft.trim()}
            className="self-end sm:self-auto min-h-11 px-5 rounded-xl text-xs font-bold bg-primary text-[#04261b] disabled:opacity-50 transition-all"
          >
            Post
          </button>
        </div>
      )}

      {comments.length === 0 ? (
        <p className="text-sm text-on-surface-variant">No comments yet — be the first to start a discussion.</p>
      ) : (
        <div className="space-y-4">
          {comments.map((c) => (
            <div key={c.id} className="space-y-2">
              <CommentRow comment={c} onReport={report} onReply={() => setReplyTo(c.id)} canPost={canPost} />
              {replyTo === c.id && (
                <div className="ml-4 sm:ml-8 flex flex-col sm:flex-row gap-2">
                  <input
                    value={replyDraft}
                    onChange={(e) => setReplyDraft(e.target.value)}
                    onKeyDown={(e) => e.key === "Enter" && post(replyDraft, c.id)}
                    placeholder="Write a reply…"
                    className="w-full sm:flex-1 min-w-0 bg-[#0f1714] border border-[#3a4a40]/30 rounded-xl px-3 py-2 text-xs text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40"
                    autoFocus
                  />
                  <button
                    onClick={() => post(replyDraft, c.id)}
                    disabled={posting || !replyDraft.trim()}
                    className="self-end sm:self-auto min-h-10 px-4 rounded-lg text-xs font-bold bg-primary text-[#04261b] disabled:opacity-50"
                  >
                    Reply
                  </button>
                </div>
              )}
              {c.replies.map((r) => (
                <div key={r.id} className="ml-8">
                  <CommentRow comment={r} onReport={report} canPost={canPost} isReply />
                </div>
              ))}
            </div>
          ))}
        </div>
      )}
    </section>
  )
}

function CommentRow({
  comment, onReport, onReply, canPost, isReply,
}: {
  comment: DiscussionComment
  onReport: (id: string) => void
  onReply?: () => void
  canPost: boolean
  isReply?: boolean
}) {
  return (
    <div className={`flex items-start gap-2 ${isReply ? "opacity-90" : ""}`}>
      {isReply && <CornerDownRight className="w-3.5 h-3.5 text-on-surface-variant mt-1 shrink-0" />}
      <div className="w-7 h-7 rounded-full bg-primary/10 text-primary text-[11px] font-bold grid place-items-center shrink-0">
        {(comment.author.full_name || "?").charAt(0).toUpperCase()}
      </div>
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2">
          <span className="text-xs font-semibold text-on-surface">{comment.author.full_name || "Learner"}</span>
          <span className="text-[10px] text-on-surface-variant">{new Date(comment.created_at).toLocaleDateString()}</span>
        </div>
        <p className="text-sm text-on-surface mt-0.5 whitespace-pre-wrap break-words">{comment.content}</p>
        <div className="flex items-center gap-3 mt-1">
          {onReply && canPost && (
            <button onClick={onReply} className="text-[11px] text-on-surface-variant hover:text-primary">Reply</button>
          )}
          <button
            onClick={() => onReport(comment.id)}
            title="Report this comment"
            className="inline-flex items-center gap-1 text-[11px] text-on-surface-variant hover:text-red-300"
          >
            <Flag className="w-3 h-3" /> Report
          </button>
        </div>
      </div>
    </div>
  )
}
