> **STATUS (2026-07-14):** Implemented & build-verified. `PersonRow` extracted;
> `ProfileSidePanel` (lite: identity + follow/unfollow + followers/following in-panel views +
> Message-on-mutual → ChatDock) mounted app-wide in dashboard + admin layouts; `/messages` has a
> **Chats | People** toggle (People = discover roster + search via `PersonRow`, row → profile panel,
> action Follow/Message); **People nav removed**; `/people` + `/people/:path*` **redirect → /messages**
> (verified 307). Backend: `follows_me` added to the profile endpoint (verified). Frontend type-checks
> clean. **Remaining:** manual two-browser visual pass + delete the now-unreferenced old
> `app/(dashboard)/people/*` files after one release; then sync spec + archive.

## 1. Shared PersonRow component

- [ ] 1.1 Add `components/person-row.tsx`: avatar (reuse `ChatAvatar`) + name + optional subtitle (`target_role`) + a right-side `action` slot (children/prop). Truncation + responsive.
- [ ] 1.2 Swap the messaging search-results rows and the New-message picker rows to `PersonRow` (replace the current hand-rolled markup).

## 2. ProfileSidePanel (lite social profile)

- [ ] 2.1 Add `components/profile-side-panel.tsx` using `components/ui/side-panel.tsx`. Prop: `userId` (+ open/close via a small store or local state on `/messages`). Body: header `shrink-0`, scroll body `flex-1 min-h-0`, mobile full-width, clears bottom nav.
- [ ] 2.2 Load `socialService.getProfile(userId)` + `getCounts(userId)`. Show avatar, name, `target_role`; Follow/Unfollow (optimistic via `socialService.follow/unfollow`); follower/following counts as buttons.
- [ ] 2.3 Message button: enabled only when mutual (`is_following && follows_me`); disabled with a hint otherwise. On click → `messagingService.startDirect` then `useChatDockStore.open`.

## 3. Followers / Following from the panel

- [ ] 3.1 Open the follower/following list from the panel's counts — reuse `follow-list-modal` (rows via `PersonRow`, follow/unfollow inline).
- [ ] 3.2 Clicking a person in that list swaps the ProfileSidePanel's `userId` in place (avoid deep overlay stacks — per design Open Question).

## 4. Discover in /messages

- [ ] 4.1 Add a discover affordance (lean: a **Chats | People** toggle atop the list pane). "People" lists `socialService.search()` (no query = roster, paginated) as `PersonRow`s; typing filters. Each row opens the ProfileSidePanel; the row's action follows the follow/message rules.
- [ ] 4.2 Keep the existing inbox (Chats) + search-surfaces-people behavior; make the two views coherent.

## 5. Retire the People section

- [ ] 5.1 Remove the "People" entry from `ACCOUNT_MENU_ITEMS` (and the mobile menu) in `app/(dashboard)/layout.tsx`.
- [ ] 5.2 Redirect `/people` and `/people/:userId` → `/messages` (prefer a Next `redirects()` rule; param redirect for the id form). Verify a deep link doesn't 404.
- [ ] 5.3 Leave the old `app/(dashboard)/people/*` files unreferenced for one release (safety net), then delete. Keep `follow-list-modal` (now reused).

## 6. Verify & docs

- [ ] 6.1 Frontend build/type-check clean. Manually drive: discover → open profile panel → follow → (mutual) Message opens ChatDock; open followers/following → follow from there; old `/people/:id` link redirects.
- [ ] 6.2 Responsive pass at 375px: SidePanel full-width, scrolls, clears bottom nav; nested list modal usable.
- [ ] 6.3 Update `docs/architecture/*` (People folded into Messaging) + `CLAUDE.md` repo-layout/flows (People section retired; messaging is the social hub). Sync the `direct-messaging` delta + archive after manual verification.
