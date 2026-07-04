/*
 * Praxis924 — POST + Server-Sent-Events reader (axios can't stream; uses fetch).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
import { useAuthStore } from "../store/use-auth-store"

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1"

/** POST a JSON body and invoke onToken for each streamed text chunk. Resolves on [DONE]. */
export async function streamPost(path: string, body: unknown, onToken: (t: string) => void): Promise<void> {
  const token = useAuthStore.getState().token
  const res = await fetch(`${API_BASE_URL}${path}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify(body),
  })
  if (!res.ok || !res.body) throw new Error(`stream failed: ${res.status}`)

  const reader = res.body.getReader()
  const decoder = new TextDecoder()
  let buf = ""
  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    buf += decoder.decode(value, { stream: true })
    const blocks = buf.split("\n\n")
    buf = blocks.pop() || ""
    for (const block of blocks) {
      const line = block.trim()
      if (!line.startsWith("data:")) continue
      const data = line.slice(5).trim()
      if (data === "[DONE]") return
      try {
        const obj = JSON.parse(data)
        if (obj.t) onToken(obj.t as string)
      } catch {
        /* ignore keep-alive / malformed line */
      }
    }
  }
}
