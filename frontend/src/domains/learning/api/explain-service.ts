/*
 * Praxis924 — "Explain differently": ask for one lesson block said another way.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import { apiClient } from "@/shared/api/api-client"
import { LUCY_DAILY_LIMIT_CODE } from "@/domains/mentor/api/agui-stream"

export type ExplainStyle = "simpler" | "analogy" | "example"

export interface ExplainTarget {
  block_id: string
  style: ExplainStyle
  language: "en" | "hi"
}

/** The block a learner opened Lucy from, out of the chat link. */
export function parseExplainTarget(params: { get: (key: string) => string | null }): ExplainTarget | null {
  const block_id = params.get("block") ?? ""
  const style = params.get("style")
  if (!/^[0-9a-f]{20}$/.test(block_id)) return null
  if (style !== "simpler" && style !== "analogy" && style !== "example") return null
  return { block_id, style, language: params.get("lang") === "hi" ? "hi" : "en" }
}

export interface Explanation {
  text: string
  /** Admins only. */
  model?: string
  prompt_version?: string
  created_at?: string
}

const GIVE_UP_MS = 45_000
const ASK_AGAIN_MS = 2_000

const url = (lessonId: string) => `/content/items/${lessonId}/explain`

export const explainService = {
  /** Asks until the answer is ready: while someone else's request is writing it, the server
   *  says "pending". Giving up here does not stop the server, which still saves the answer. */
  explain: async (lessonId: string, target: ExplainTarget, signal: AbortSignal): Promise<Explanation> => {
    const until = Date.now() + GIVE_UP_MS
    while (true) {
      const { data } = await apiClient.post(url(lessonId), target, {
        signal, timeout: Math.max(1_000, until - Date.now()),
      })
      if (data.status === "ready") return data
      if (Date.now() + ASK_AGAIN_MS >= until) throw new ExplainTimeout()
      await new Promise((r) => setTimeout(r, ASK_AGAIN_MS))
      signal.throwIfAborted()
    }
  },
  /** Admins only. */
  remove: (lessonId: string, target: ExplainTarget): Promise<void> =>
    apiClient.delete(url(lessonId), { params: target }).then(() => undefined),
}

class ExplainTimeout extends Error {}

/** The allowance starts again at midnight UTC; said in the learner's own time. */
function nextReset(): string {
  const now = new Date()
  const reset = new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate() + 1))
  return reset.toLocaleTimeString([], { hour: "numeric", minute: "2-digit" })
}

// eslint-disable-next-line @typescript-eslint/no-explicit-any
export function explainError(err: any): { message: string; retry: boolean } {
  if (err instanceof ExplainTimeout || err?.code === "ECONNABORTED") {
    return { message: "This is taking longer than usual.", retry: true }
  }
  const status = err?.response?.status
  if (status === 429) {
    return err.response.data?.detail?.code === LUCY_DAILY_LIMIT_CODE
      ? { message: `You've used today's Lucy limit. It opens again at ${nextReset()}.`, retry: false }
      : { message: "That was a lot at once. Wait a minute and try again.", retry: true }
  }
  if (status === 409) return { message: "This lesson was updated. Refresh the page to continue.", retry: false }
  return { message: "Couldn't explain this right now.", retry: true }
}
