# Fold the People section into Messaging (one social hub)

## Why

People and Messaging pursue the same goal — find someone, follow/connect, and talk to them. Keeping them as two separate top-level surfaces is redundant and splits the same social graph across two places (with duplicated user-row + follow UI in the People page, the follow-list modal, and now the messaging search). Folding People into Messaging makes Messaging the single social hub: discover and search people, follow/unfollow, view a person's (lite) profile with their followers/following, follow from there, and message them — all without leaving Messaging.

## What Changes

- **Remove the People page from the UI**: drop the "People" nav entry (dashboard account menu + mobile), and redirect `/people` and `/people/[userId]` → `/messages` so existing links/bookmarks don't break.
- **Messaging becomes the social hub** (`/messages`):
  - **Search people** — already wired into the search box (matching people + conversations).
  - **Discover people** — browse the roster (no-query `socialService.search`) so you can find people without typing.
  - **Profile as a right-side SidePanel** (reuse `components/ui/side-panel.tsx`) — opens on clicking a person anywhere in messaging; stays in the messaging context.
  - **Lite social profile**: avatar, name, role; Follow/Unfollow; followers/following counts → open the list and follow from there; **Message** (enabled only on mutual follow → opens the floating ChatDock).
- **Shared `PersonRow` component** — one avatar+name+action row reused across search results, discover, and followers/following lists (kills the current 3-way duplication).
- **Message gating** stays mutual-follow; the profile's Message button reflects that (disabled with a hint until mutual).

## Capabilities

### New Capabilities

_None._

### Modified Capabilities

- `direct-messaging`: Messaging additionally becomes the place to discover/search people, follow/unfollow, view a lite social profile (with followers/following and follow-from-there), and start a conversation — i.e. the social-graph surface that the separate People page used to provide. (The follow-graph backend behavior is unchanged; this changes where it is surfaced and adds discovery/profile within messaging.)

## Impact

- **Frontend (most of the work):** `/messages` page gains discover + opens a new `ProfileSidePanel`; new shared `PersonRow`; the followers/following list reuses `follow-list-modal` (or a panel-embedded variant); remove the People nav entry in `app/(dashboard)/layout.tsx`; add redirects for `/people*` (Next `redirects()` or client redirect). The old `app/(dashboard)/people/` pages are retired (routes redirect).
- **Backend: little to none.** `social-service` already exposes everything needed — `search` (now with `follows_me`), `follow`/`unfollow`, `listFollowers`/`listFollowing`, `getProfile`, `getCounts`. No new endpoints expected; the lite profile uses a subset.
- **Risk:** UX/navigation churn + nested overlays (a followers/following list opened from within the profile SidePanel — must follow the overlay/`min-h-0`/mobile rules in CLAUDE.md). Deep links to `/people/[id]` must redirect, not 404. Keep it responsive (SidePanel full-width on mobile, clears the bottom nav).
- **Note:** the rich profile bits the old People page showed (progress %, courses, achievements) are intentionally dropped from the messaging profile (lite). If a rich profile is ever wanted again, it can live on the learner's own profile/dashboard, not the social hub.
