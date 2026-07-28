# Sprint 5 — performance report (Lucy Everywhere S5)

**Date:** 2026-07-28 · **Evidence:** production `next build` output (green, type-check on).

## Bundle (First Load JS per learner route)

| Route | Route JS | First Load |
|---|---|---|
| /dashboard | 13.6 kB | **151 kB** |
| /learn | 2.55 kB | 142 kB |
| /practice | 1.86 kB | 141 kB |
| /progress | 6.59 kB | 145 kB |
| /learn/lessons/[id] | 14 kB | **438 kB** |
| /practice/[lessonId] | 13.2 kB | **432 kB** |
| Shared baseline | — | 104 kB |

Assessment: core surfaces sit ~140–150 kB — healthy for this stack. The two ~430 kB
routes are the lesson viewer and the workspace, dominated by the markdown/highlight and
editor toolchains — expected for their function, loaded only on those routes. **No
regression from Lucy Everywhere:** S1–S4 added ≈ 15 kB total across surfaces (copy +
composition components, zero new heavy deps).

## Request behavior (dashboard, the heaviest Lucy surface)

First paint issues 3 core requests (unchanged) + 3 Lucy reads (`presence`, `home`,
`timeline`) — all parallel, none blocking paint (silent-absent rendering). Noted for
post-beta: `presence` is fetched by both the hero and the nav badge (two identical GETs);
a shared cache/provider would halve it. Not launch-blocking (the endpoint is a cheap
day-cached read).

## Re-render patterns

Lucy components subscribe narrowly (`useAuthStore((s) => s.token)`), fetch once per
mount, and hold local state — no polling, no context-wide invalidation. The known
existing pollers (messaging unread, heartbeat) predate S5 and are unchanged.

## Verdict

No critical or major performance issues. One logged optimization (presence fetch dedup,
post-beta).
