/*
 * Praxis924 — POST + Server-Sent-Events reader (axios can't stream; uses fetch).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import { useAuthStore } from "@/shared/session/use-auth-store"
import { API_BASE_URL } from "./api-client"

export class StreamRefused extends Error {
  constructor(public status: number, public userMessage?: string) {
    super(`stream failed: ${status}`)
  }
}

/** POST a JSON body and invoke onToken for each streamed text chunk. Resolves on [DONE].
 *  Pass an AbortSignal to cancel the stream (e.g. from a useEffect cleanup) —
 *  without it the fetch keeps downloading and onToken keeps firing after unmount. */
export async function streamPost(
  path: string,
  body: unknown,
  onToken: (t: string) => void,
  signal?: AbortSignal,
): Promise<void> {
  const token = useAuthStore.getState().token
  const res = await fetch(`${API_BASE_URL}${path}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify(body),
    signal,
  })
  if (!res.ok || !res.body) {
    // A refusal (429 limit, 503) is plain JSON with a message meant for the learner.
    const body = await res.json().catch(() => null)
    throw new StreamRefused(res.status, body?.detail?.message ?? body?.error?.message)
  }

  const reader = res.body.getReader()
  const decoder = new TextDecoder()
  let buf = ""

  const processBlock = (block: string): boolean => {
    // returns true when the [DONE] sentinel was seen
    const line = block.trim()
    if (!line.startsWith("data:")) return false
    const data = line.slice(5).trim()
    if (data === "[DONE]") return true
    try {
      const obj = JSON.parse(data)
      if (obj.t) onToken(obj.t as string)
    } catch {
      /* ignore keep-alive / malformed line */
    }
    return false
  }

  try {
    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      buf += decoder.decode(value, { stream: true })
      const blocks = buf.split("\n\n")
      buf = blocks.pop() || ""
      for (const block of blocks) {
        if (processBlock(block)) return
      }
    }
    // Stream closed without [DONE] (proxy cut-off / backend error): flush the
    // decoder and process any residual block so the last tokens aren't dropped.
    buf += decoder.decode()
    if (buf.trim()) processBlock(buf)
  } finally {
    // Release the connection whether we returned on [DONE], errored, or aborted.
    try { reader.cancel() } catch { /* already closed */ }
  }
}
