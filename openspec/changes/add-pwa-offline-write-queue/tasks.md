## 1. Offline queue storage

- [x] 1.1 Add `frontend/src/services/offline-queue.ts`: an IndexedDB wrapper
      (`enqueueAttempt`, `listQueuedAttempts`, `removeQueuedAttempt`, `queueCount`,
      `flushQueuedAttempts`) for pending exercise-attempt payloads (`{exerciseId, lessonId,
      isCorrect, answer, token, queuedAt}` — `token` is an access-token snapshot for the
      Background Sync replay path, since the service worker has no access to `localStorage`).
- [x] 1.2 In `exercise-item.tsx`'s `recordOnce`, catch the failure and check `!err?.response`
      (axios sets `response` only when the server actually replied) — only a true network
      failure enqueues; a real 4xx/5xx is left as a silent persistence failure (the answer is
      still shown on screen).

## 2. Replay mechanisms

- [x] 2.1 `enqueueAttempt` registers a Background Sync (`registration.sync.register("exercise-
      attempt-sync")`) after writing to IndexedDB, guarded by an `"sync" in registration`
      feature check.
- [x] 2.2 Added a `sync` event handler in `public/sw.js` for the `exercise-attempt-sync` tag:
      opens the same IndexedDB directly (vanilla JS, duplicated from the TS module since this
      file isn't bundled), POSTs each pending attempt with its snapshotted token, deletes on a
      2xx response, leaves non-2xx (e.g. expired token) queued for the foreground flush, and
      rethrows on a network failure so the browser retries with backoff.
- [x] 2.3 Added `OfflineQueueSync` (`frontend/src/components/offline-queue-sync.tsx`), mounted
      in the root layout: flushes on mount, on the `online` event, and on `visibilitychange`
      turning visible — covers both the Safari/Firefox fallback and a reliable complement to
      Background Sync everywhere else (goes through the real `apiClient`, so a stale
      snapshotted token gets refreshed automatically).

## 3. UI

- [x] 3.1 `OfflineQueueSync` also renders a small "N pending sync" pill (fixed top-right,
      portal to `document.body`) whenever the queue is non-empty, updated via a
      `offline-queue-changed` custom event dispatched by `offline-queue.ts` on enqueue/remove.

## 4. Verify

- [ ] 4.1 Simulate offline (DevTools → Network → Offline), submit an exercise attempt, confirm
      it's queued (IndexedDB inspectable in DevTools → Application → IndexedDB) and the
      pending indicator appears, with no error shown to the learner. NOT yet verified
      in-browser this pass — no browser-automation tool available; typecheck + build passed and
      the code was reviewed statically, but the actual offline/replay flow needs a
      human/browser session.
- [ ] 4.2 Go back online, confirm the queued attempt is submitted and removed from the queue,
      and that `achievement_service.sync_achievements_and_notify` still fires correctly for the
      replayed attempt. NOT yet verified in-browser.
- [ ] 4.3 Confirm a genuine server error (e.g. invalid exercise ID) while online surfaces
      immediately and does not get queued. NOT yet verified in-browser.
- [ ] 4.4 Test the foreground-fallback path in a browser without Background Sync (Firefox or
      Safari) to confirm the queue still flushes on reopen/focus. NOT yet verified in-browser.
