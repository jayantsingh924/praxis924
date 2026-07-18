# Design — Fold People into Messaging

## Context

The follow graph + user discovery currently live in a standalone People section (`app/(dashboard)/people/page.tsx` roster+search+follow, `people/[userId]/page.tsx` profile + followers/following via `follow-list-modal`). Messaging already reuses the same `social-service` (search now returns `follows_me`, plus follow/unfollow, listFollowers/Following, getProfile, getCounts) and gates DMs on mutual follow. So People and Messaging are the same social graph shown twice, with the user-row + follow button hand-rolled in ≥3 places. This change makes Messaging the single hub and retires the People UI. Chosen shape: profile as a **right-side SidePanel**, **lite** social depth.

## Goals / Non-Goals

**Goals:**
- One place (Messaging) to discover, search, follow/unfollow, view a lite profile + followers/following, and message.
- Reuse existing `social-service` + `follow-list-modal`; extract a shared `PersonRow`.
- Don't break deep links to the old People routes.

**Non-Goals:**
- No backend behavior change to the follow graph or new endpoints.
- No rich profile (progress/achievements/courses) in the messaging profile — that stays on the learner's own dashboard/profile if needed.
- Not touching the ChatDock/socket architecture (only opening it from the profile's Message button).

## Decisions

### 1. Profile = right-side SidePanel (reuse the primitive)
Clicking a person anywhere in messaging (search result, discover row, conversation header, followers/following list) opens `components/ui/side-panel.tsx` with a new `ProfileSidePanel` content. This keeps the user in messaging (no route change) and inherits the primitive's Escape/backdrop/scroll-lock + `createPortal` (required per CLAUDE.md — a hand-rolled fixed panel misplaces under a transformed/`backdrop-blur` ancestor). Panel body follows the `flex-col` + `min-h-0` scroll rule; full-width on mobile, clears the bottom nav.

### 2. Lite profile content
`ProfileSidePanel(userId)` shows: avatar + name + `target_role`; a **Follow/Unfollow** button (`socialService.follow/unfollow`, optimistic); **followers / following counts** (`getCounts`) that open the respective list; and a **Message** button. Message is enabled only when mutual (`is_following && follows_me` from `getProfile`/search) — otherwise disabled with a hint ("Follow each other to message"). On click → `useChatDockStore.open` after `messagingService.startDirect`.

### 3. Followers / Following from within the panel
Reuse `follow-list-modal` for the lists (it already lists users + follow/unfollow). Opened from the profile panel's counts. This is a nested overlay (modal over the SidePanel) — acceptable since both use portals; ensure z-index ordering and that closing the modal returns to the panel. Each row uses the shared `PersonRow`; clicking a row swaps the profile panel to that user (or stacks — keep it simple: replace the panel's userId).

### 4. Shared `PersonRow`
Extract `components/person-row.tsx`: avatar (reuse `ChatAvatar`) + name + optional subtitle + a right-side `action` slot. Variants via props (follow-state button, or a Message button, or custom). Reused by: messaging search results, discover roster, followers/following lists, and the profile panel's lists. Removes the current triplicated markup.

### 5. Discover (browse roster)
A "Discover people" affordance in `/messages` (e.g. a tab/section or expanding the New-message picker) lists `socialService.search()` with no query (paginated roster), each row a `PersonRow` that opens the profile panel. Typing filters (existing search behavior).

### 6. Retire the People routes safely
Remove the "People" nav item (`ACCOUNT_MENU_ITEMS` + mobile). Redirect `/people` and `/people/:id` → `/messages` (prefer a Next `redirects()` rule so it's server-side and bookmark-proof; if a param redirect is awkward, a thin client redirect page). Delete the old People page bodies once redirects are in (or leave them unreferenced — but redirect is cleaner). `follow-list-modal` stays (now reused by the panel).

## Risks / Trade-offs

- **Nested overlays** (followers/following modal over the profile SidePanel) → keep z-index/portal ordering correct; test open→list→close→panel. Consider replacing-in-place instead of stacking to avoid depth.
- **Mobile** → SidePanel full-width, `min-h-0` scroll, clears the `md:hidden` bottom nav; PersonRow long names truncate.
- **Deep links** → `/people/[id]` must redirect, never 404.
- **Losing rich profile** → intentional; note where progress/achievements now live so nobody thinks it regressed.
- **Scope creep** → resist rebuilding follower/following UX; reuse `follow-list-modal`.

## Migration Plan

- Pure frontend + a redirect rule; no DB/API migration. Ships via the normal GitHub → CD path.
- Rollback = restore the People nav entry + drop the redirect; the People pages can be kept in the tree (unreferenced) during rollout to de-risk, deleted once the hub is confirmed.

## Open Questions

- Discover placement: a dedicated **tab** in `/messages` (Chats | People) vs a section under the search when empty vs inside the New-message picker? (Leaning: a lightweight **Chats | People** toggle at the top of the list pane.)
- Followers/Following: stack panels, or replace the profile panel's target in place? (Leaning: replace in place — simpler, avoids deep stacks.)
- Keep the old People page files (unreferenced) for one release as a safety net, or delete now? (Leaning: keep one release, then delete.)
