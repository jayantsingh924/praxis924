## Why

The lesson viewer (`/learn/lessons/[lessonId]`) is currently a read-only, one-way experience: a learner reads sections, optionally practices, and asks the AI tutor. There's no way to capture personal notes while reading, signal that a lesson was useful, ask the community a question, or flag content that's wrong/outdated — all commonplace on comparable learning-content sites (e.g. GeeksforGeeks) and requested directly by the user after reviewing that reference UI. Adding these closes the loop between "reading" and "acting on what you read," and the content-issue-reporting piece also gives admins a signal to drive the existing fill-gaps regeneration flow instead of relying on them noticing staleness themselves.

## What Changes

- Add **personal lesson notes**: a learner can create, edit, and delete free-text notes while viewing a lesson, optionally anchored to a specific section; a "My Notes" panel/page lists notes across lessons.
- Add **like and bookmark**: a learner can like a lesson (one toggle, aggregate count optional) and save/bookmark it for later, surfaced from a "Saved" list.
- Add **lesson discussion threads**: learners can post comments/questions on a lesson, reply to others, and report a comment; admins can moderate (hide/delete) reported or any comment. **This is the heaviest-lift capability** (moderation UI, reporting workflow) — see `tasks.md` for phasing.
- Add **content issue reporting**: a learner can flag a specific lesson section as wrong/outdated/unclear with a short note, creating an admin-reviewable item; admins can view open reports per lesson and dismiss/resolve them (resolving does not itself trigger regeneration — it's a manual signal an admin can act on via the existing fill-gaps flow).
- Frontend: extend the lesson viewer (`frontend/src/app/(dashboard)/learn/lessons/[lessonId]/page.tsx`) with a notes panel (alongside the existing `LessonTutor` drawer), a like/bookmark control in the sticky action bar (next to Share/Focus), a discussion section below Sources, and a "Suggest an edit" affordance per section.
- Backend: new tables/models, repositories, services, and learner-facing + admin-facing routes for each capability, following the existing thin-router → service → repository split.

## Capabilities

### New Capabilities
- `lesson-notes`: learner-authored personal notes on a lesson, optionally anchored to a section; private to the author.
- `lesson-engagement`: per-lesson like (toggle) and bookmark/save-for-later, with a learner-facing "Saved lessons" list.
- `lesson-discussions`: per-lesson comment threads (post, reply, report) with admin moderation.
- `content-issue-reports`: learner-flagged content issues per lesson/section, with an admin review queue.

### Modified Capabilities
- `learning`: the lesson viewer requirement set gains notes, like/bookmark, discussion, and report affordances alongside the existing practice/tutor/share/citations affordances (spec-level UI contract changes, not just implementation).

## Impact

- **Backend:** new SQLAlchemy models (e.g. `LessonNote`, `LessonLike`, `LessonBookmark`, `DiscussionThread`/`DiscussionComment`, `ContentIssueReport`) added via `create_all` (new tables only) and imported in `main.py`; new repositories under `app/repositories/`; new services under `app/services/`; new routers mounted under `app/api/v1/` (learner-facing under `content`/a new `engagement` router, admin-facing under `admin`).
- **Frontend:** new `services/*-service.ts` files (notes, engagement, discussions, content-reports); new components for the notes panel, like/bookmark control, discussion thread list, and report-issue modal; edits to the lesson viewer page and a new admin moderation view under `/admin`.
- **No breaking changes** to existing endpoints or schemas; all additions are net-new surface area.
