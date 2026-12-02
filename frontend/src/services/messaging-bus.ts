/*
 * Praxis924 — in-process pub/sub for live messaging WebSocket events.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * There is ONE app-wide messaging socket (owned by <MessagingLiveProvider/> in the
 * layout) so toasts + the unread badge work on every page. The inline conversation
 * thread on /messages needs those same events without opening a second socket — so
 * the provider re-broadcasts every inbound frame here, and the open thread subscribes.
 * This is a plain module (not React state) on purpose: emitting must NOT trigger a
 * store-wide re-render; each subscriber decides what to do with the event itself.
 */
import type { WsEvent } from "./messaging-service"

type Listener = (ev: WsEvent) => void

const listeners = new Set<Listener>()

/** Subscribe to live socket events; returns an unsubscribe function. */
export function subscribeSocketEvents(fn: Listener): () => void {
  listeners.add(fn)
  return () => {
    listeners.delete(fn)
  }
}

/** Re-broadcast one inbound socket frame to every subscriber (called by the provider). */
export function emitSocketEvent(ev: WsEvent): void {
  listeners.forEach((fn) => {
    try {
      fn(ev)
    } catch {
      /* a bad subscriber must not break fan-out to the others */
    }
  })
}
