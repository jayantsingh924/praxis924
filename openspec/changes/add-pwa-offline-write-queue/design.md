## Context

Builds on `add-pwa-support`, which intentionally excludes `/api/v1/*` from the service worker's
caching to avoid ever serving stale reads. This change adds the complementary write-side
capability — queueing a specific, safe-to-replay write (exercise attempts) — without weakening
that read-side guarantee.

## Goals / Non-Goals

**Goals:**
- Let a learner keep answering exercises while briefly offline without losing their answers or
  seeing a confusing error.
- Keep the queued action narrowly scoped to submissions that are safe to replay unchanged later
  (client already computed `is_correct`).

**Non-Goals:**
- Queueing the AI-graded coding challenge, lesson-completion toggles, chat messages, or any
  other write — only exercise attempts are in scope. Broader offline-write support would need a
  case-by-case safety analysis (e.g. lesson-completion toggling is idempotent and low-risk to
  add later, but is deliberately excluded from this first pass to keep scope tight).
- Conflict resolution — exercise attempts are append-only (one row per submission, no
  overwrite), so there's no merge/conflict case to design for.
- A full offline-first architecture (service-worker-mediated API routing, optimistic UI across
  the whole app) — this is a narrow, additive queue for one action.

## Decisions

- **Background Sync where supported, foreground-flush fallback everywhere else.** Background
  Sync (Chromium) lets a queued attempt replay even if the tab is closed, which is the ideal
  behavior; Safari/Firefox don't implement it, so those browsers fall back to flushing the
  queue on the `online` window event and on `visibilitychange`/focus — worse (requires the app
  to be reopened) but still eventually consistent, and requires no server changes either way.
- **IndexedDB, not `localStorage`, for the queue.** Attempt payloads are structured objects and
  the queue needs reliable, async, larger-capacity storage; `localStorage`'s synchronous,
  string-only, ~5MB-shared-per-origin model is a poor fit compared to IndexedDB, which is also
  what Background Sync implementations expect apps to pair it with.
- **Enqueue only on an actual network failure (fetch throws / `TypeError`), not on any non-2xx
  response.** A `4xx`/`5xx` from the server (e.g. exercise not found) is a real error the
  learner should see immediately, not something to silently retry forever — only "the request
  never reached the server" should be treated as an offline-queue candidate.
- **Pending-count indicator, not a full "synced/pending" per-item UI.** Keeps the UI change
  small; a learner just needs to know "some answers haven't synced yet," not a detailed status
  per exercise.

## Risks / Trade-offs

- [Background Sync isn't supported in Safari/Firefox] Queued attempts on those browsers only
  replay when the app is reopened and online, not truly in the background → Mitigation:
  foreground-flush fallback covers this, just with a worse worst-case delay; acceptable given
  exercise attempts aren't time-critical.
- [A learner could accumulate a large queue if offline for a long time] → Mitigation: exercise
  attempt payloads are tiny (exercise ID, answer, boolean); no practical size concern at
  expected usage scales.
- [Replaying an attempt updates achievement state at replay time, not submission time] A
  learner might not see an achievement unlock until the queued attempt actually syncs →
  Mitigation: acceptable and consistent with "offline" already meaning delayed feedback; no
  different in kind from any other queued action.

## Migration Plan

None — purely additive frontend behavior. No backend or database changes, no API contract
changes. Rollout is the existing frontend deploy path.

## Open Questions

- Should the pending-sync indicator also allow a manual "retry now" action, or is automatic
  (Background Sync / online-event / focus) replay sufficient? Leaning toward automatic-only for
  v1 — a manual retry button adds UI surface for a case (still offline) where it can't succeed
  anyway.
