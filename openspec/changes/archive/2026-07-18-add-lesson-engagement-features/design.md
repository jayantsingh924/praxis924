## Context

The lesson viewer (`frontend/src/app/(dashboard)/learn/lessons/[lessonId]/page.tsx`) already composes several per-lesson panels (chapter rail, `LessonTutor` drawer, `InstagramShare` modal, Sources) around a scrollable reading column, and the backend already has a precedent for "one row per (learner, lesson)" state in `progress` (`LessonProgress`, unique on `(user_id, content_id)`) and per-submission logs (`ExerciseAttempt`). This change adds four learner-facing capabilities that follow the same shapes, plus one new admin surface (moderation/report queue) that follows the existing `admin-content` conventions (`require_admin`, thin router → service → repository).

All four capabilities are purely additive: new tables (via `create_all`, no ALTERs to existing tables), new routers, no changes to generation, RAG, or auth.

## Goals / Non-Goals

**Goals:**
- Let a learner capture private notes anchored to a lesson (optionally a section) and review them later across lessons.
- Let a learner like and bookmark lessons, with a "Saved lessons" list reusing the existing library/timeline card patterns.
- Let a learner start and reply to discussion threads on a lesson, and report an abusive/spam comment; give admins a queue to hide/delete reported or any comment.
- Let a learner flag a specific section as wrong/outdated/unclear with a short note; give admins a per-lesson queue of open reports they can dismiss or resolve, as a manual signal toward using the existing fill-gaps regeneration flow.

**Non-Goals:**
- No automatic action (e.g. auto-triggering fill-gaps) from a content issue report — resolution stays a manual admin decision, consistent with fill-gaps already being an explicit admin-triggered action.
- No real-time (websocket) updates for discussions — polling/refetch-on-navigation is sufficient, matching the rest of the app (no existing websocket infra).
- No rich-text/markdown editor for notes or comments in v1 — plain text (textarea), consistent with the tutor's plain-text input.
- No notification delivery (e.g. "someone replied to your comment") — out of scope; could be a follow-up change once the existing `NotificationBell` component's data source is understood.
- No cross-tenant/public sharing of notes — notes are private to their author only.

## Decisions

- **Four separate capabilities, four separate model groups** (`LessonNote`; `LessonLike`+`LessonBookmark`; `DiscussionThread`+`DiscussionComment`+`DiscussionReport`; `ContentIssueReport`) rather than one generic "engagement" table. Rationale: each has a distinct access-control shape (notes are private-to-author; likes/bookmarks are public counts; discussions are public + moderated; issue reports are learner→admin one-way) — collapsing them into one polymorphic table would trade clarity for a marginal reduction in table count, which this codebase's conventions (small, purpose-named tables per the `progress` precedent) argue against.
- **Discussions are phased**: tasks.md sequences notes → likes/bookmarks → content-issue-reports (all low-risk, no moderation surface) before discussions (which needs a report+moderate workflow). If time/scope pressure hits, discussions can be dropped from this change and proposed separately without touching what's already shipped.
- **Likes/bookmarks reuse the `LessonProgress` precedent shape** (`unique(user_id, content_id)` toggle rows) rather than adding boolean columns to `LessonProgress` itself — keeps `progress` spec's existing requirements untouched (this change modifies `learning`, not `progress`) and keeps "did I like/save this" queryable independent of completion state.
- **Notes are anchored by an optional `section_id`** (nullable FK to `lesson_sections.id`) rather than a free-text offset/anchor — the lesson viewer already renders sections as discrete DOM blocks (`lesson.sections.map(...)`), so "this note is about section X" is a natural, low-complexity anchor; a note with `section_id = null` is a whole-lesson note.
- **Discussion comments are single-level replies** (a comment has an optional `parent_id` pointing to a top-level comment only, no arbitrary nesting) — matches the flat "thread + replies" pattern seen in the reference UI and avoids recursive-tree rendering complexity on the frontend.
- **Content issue reports target a lesson section**, not the whole lesson, mirroring "Suggest Changes" being reachable per-section in the reference UI; the report captures `section_id` (nullable — falls back to whole-lesson if the learner doesn't pick one), a free-text `note`, and a fixed `reason` enum (`incorrect`, `outdated`, `unclear`, `other`).
- **New backend router module** `app/api/v1/engagement.py` hosts notes/likes/bookmarks/discussions learner-facing routes (mounted under `/api/v1/engagement`, keeping `content.py` focused on read-only lesson delivery); content-issue-reports learner-facing POST lives alongside it, while admin-facing moderation/review routes are added to the existing `app/api/v1/admin.py` to match its established `require_admin`-guarded pattern.
- **Frontend service split**: `engagement-service.ts` (notes, likes, bookmarks) and `discussion-service.ts` (threads/comments/reports) as new files under `services/`, following the one-service-per-domain convention already used (`progress-service.ts`, `chat-service.ts`, etc.).

## Risks / Trade-offs

- [Discussions bring spam/abuse surface with no existing moderation tooling] → Ship report+hide (soft delete, `is_hidden` flag) rather than hard delete for the first pass, so admin action is reversible; rate-limit comment creation at the API layer (simple per-user per-minute check) rather than deferring to a full anti-spam system.
- [Four new capabilities in one change increases review surface] → Sequenced in tasks.md so each capability is independently mergeable/testable; discussions (the riskiest) is last and explicitly callable-out as separable.
- [Notes/bookmarks add N+1-prone queries to the lesson viewer's initial load] → Fetch them lazily (on panel open / on "Saved" page visit) rather than eagerly on every lesson page load, keeping `GET /content/items/{id}` untouched.
- [Section-anchored notes/reports break if a section is deleted/regenerated by fill-gaps] → FK `section_id` as `ON DELETE SET NULL` so the note/report survives as a whole-lesson item instead of being lost or blocking the delete.

## Migration Plan

- All new tables are created via `Base.metadata.create_all` (imported in `main.py`) — no Alembic migration needed per the repo's hybrid schema-change rule, since nothing alters an existing table.
- No data backfill required — all-new, empty tables.
- Rollback: dropping the new routers/tables is safe and non-destructive to existing features since nothing else references them.

## Open Questions

- Should likes be a public count visible to all learners, or admin-only analytics? (Defaulting to: visible count + "you liked this" state, no per-user attribution shown publicly — matches the reference UI's plain thumbs-up.)
- Should discussion comments support `@mention`s as shown in the reference UI? Deferred — out of scope for v1 given no notification delivery exists yet to make mentions meaningful.
