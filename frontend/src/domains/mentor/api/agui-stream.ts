/*
 * Praxis924 — AG-UI event-stream client (replaces the ad-hoc SSE reader).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * The old shared/api/stream.ts read ONE untyped field per frame (`{"t": token}`)
 * and threw away `res.status`, so a 429 — this project's most common failure —
 * reached the learner as the same "couldn't respond" text as a crash. It also
 * gave generative UI / tool calls nothing to attach to.
 *
 * This client consumes typed AG-UI events instead. It parses the wire itself
 * rather than pulling in @ag-ui/client: the only thing needed here is SSE frame
 * splitting plus a switch on `type`, and @ag-ui/core is at 0.0.x — the event
 * NAMES are the contract worth adopting, a pre-1.0 dependency is not.
 */
import { useAuthStore } from "@/shared/session/use-auth-store"
import { API_BASE_URL } from "@/shared/api/api-client"

/** Machine-readable codes the backend attaches to failures. */
export const LUCY_DAILY_LIMIT_CODE = "lucy_daily_limit_exceeded"
export const LUCY_PROVIDER_ERROR_CODE = "lucy_provider_unavailable"

export interface CurriculumReference {
  id: string
  title: string
  kind: "lesson" | "framework" | "technology"
  url: string
}

export interface AguiHandlers {
  /** One TEXT_MESSAGE_CONTENT delta. */
  onDelta?: (delta: string) => void
  /** CUSTOM "lucy_meta" — style/grounding resolved before streaming began. */
  onMeta?: (meta: { style?: string; grounding_source?: string | null }) => void
  /** CUSTOM "curriculum_references" — navigable, backend-derived citations. */
  onReferences?: (refs: CurriculumReference[]) => void
  /** RUN_ERROR, or a pre-run refusal (e.g. 429). `code` is what to branch on. */
  onError?: (err: { code: string; message: string; limit?: number }) => void
}

/** Thrown for transport-level failures that aren't a coded refusal. */
export class AguiStreamError extends Error {
  code: string
  constructor(message: string, code: string) {
    super(message)
    this.code = code
  }
}

async function readCodedRefusal(res: Response): Promise<{ code: string; message: string; limit?: number } | null> {
  // A pre-run refusal never opens a stream: it is a normal HTTP error whose JSON
  // body carries the code (429 daily limit). Reading it is why this client keeps
  // `res.status` instead of discarding it.
  try {
    const body = await res.json()
    const d = body?.detail
    if (d && typeof d === "object" && d.code) {
      return { code: d.code, message: d.message ?? "Request refused.", limit: d.limit }
    }
  } catch {
    /* not JSON — fall through */
  }
  return null
}

/**
 * POST a message and consume the AG-UI event stream.
 * Pass an AbortSignal to cancel (e.g. from a useEffect cleanup) — without it the
 * fetch keeps downloading and handlers keep firing after unmount.
 */
export async function streamAgui(
  path: string,
  body: unknown,
  handlers: AguiHandlers,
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
    const refusal = await readCodedRefusal(res)
    if (refusal) {
      handlers.onError?.(refusal)
      return
    }
    throw new AguiStreamError(`stream failed: ${res.status}`, `http_${res.status}`)
  }

  const reader = res.body.getReader()
  const decoder = new TextDecoder()
  let buf = ""

  const handleEvent = (raw: string) => {
    const line = raw.trim()
    if (!line.startsWith("data:")) return
    let ev: Record<string, unknown>
    try {
      ev = JSON.parse(line.slice(5).trim())
    } catch {
      return // keep-alive / malformed frame
    }
    switch (ev.type) {
      case "TEXT_MESSAGE_CONTENT":
        if (typeof ev.delta === "string") handlers.onDelta?.(ev.delta)
        break
      case "CUSTOM":
        if (ev.name === "lucy_meta") handlers.onMeta?.(ev.value as never)
        else if (ev.name === "curriculum_references") {
          handlers.onReferences?.((ev.value as CurriculumReference[]) ?? [])
        }
        break
      case "RUN_ERROR":
        handlers.onError?.({
          code: (ev.code as string) || LUCY_PROVIDER_ERROR_CODE,
          message: (ev.message as string) || "Lucy could not finish this reply.",
        })
        break
      // RUN_STARTED / TEXT_MESSAGE_START / TEXT_MESSAGE_END / RUN_FINISHED carry
      // no payload this UI needs yet — deliberately ignored rather than dropped
      // silently: they are the lifecycle hooks future interactive features use.
      default:
        break
    }
  }

  try {
    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      buf += decoder.decode(value, { stream: true })
      const blocks = buf.split("\n\n")
      buf = blocks.pop() || ""
      for (const block of blocks) handleEvent(block)
    }
    // Stream closed mid-frame (proxy cut-off): flush the decoder so the last
    // event isn't dropped.
    buf += decoder.decode()
    if (buf.trim()) handleEvent(buf)
  } finally {
    try {
      reader.cancel()
    } catch {
      /* already closed */
    }
  }
}
