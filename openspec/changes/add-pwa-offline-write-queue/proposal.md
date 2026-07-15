## Why

The service worker from `add-pwa-support` deliberately excludes `/api/v1/*` from all caching —
correct for read paths, but it means a learner who answers exercises while briefly offline
(e.g. a flaky mobile connection) gets a hard failure on `POST
/api/v1/exercises/{id}/attempt` instead of the attempt being preserved and retried. Exercise
attempts (`mcq`/`fill_blank`/`calculation`) are a good candidate for offline queueing because
`is_correct` is already computed client-side before the request is sent — the server call is
just persistence + achievement re-sync, not live grading, so replaying it later doesn't change
the answer's correctness.

## What Changes

- Add an IndexedDB-backed queue for exercise-attempt submissions: when `POST
  /api/v1/exercises/{id}/attempt` fails due to no connectivity, the request payload is stored
  locally instead of surfacing an error to the learner.
- Register a Background Sync (`sync` event, tag `exercise-attempt-sync`) in `public/sw.js` where
  supported (Chromium browsers) to replay queued attempts as soon as connectivity returns, even
  if the app isn't open.
- Add a foreground fallback (flush the queue on the browser's `online` event and on app focus)
  for browsers without Background Sync support (Safari, Firefox), since queued attempts must
  still eventually sync there.
- Surface a small "X attempts pending sync" indicator in the exercise UI so the learner knows an
  answer was saved locally, not silently dropped.
- Explicitly out of scope: the AI-graded coding challenge (`/content/{id}/challenge`) is not
  queued — it requires a live LLM grading call and cannot be meaningfully answered offline.

## Capabilities

### New Capabilities
- `pwa-offline-queue`: local persistence of exercise-attempt submissions made while offline,
  replay on reconnect via Background Sync (or a foreground fallback), and a pending-sync UI
  indicator.

## Impact

- Frontend only — the existing `POST /api/v1/exercises/{id}/attempt` endpoint and its response
  shape (`{ok, attempt_id, is_correct}`) are unchanged; this change only affects when the
  request is sent.
- New: an IndexedDB wrapper (e.g. `frontend/src/services/offline-queue.ts`), a `sync` event
  handler in `public/sw.js`, and a small UI indicator component.
- Modifies: the exercise-attempt submission call site (`components/exercise-item.tsx` or
  wherever `record_attempt` is currently called from) to catch network failures and enqueue
  instead of surfacing an error.
- No backend/database changes.
- No breaking changes — this only changes offline failure behavior; the online path is
  unaffected.
