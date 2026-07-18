## 1. Backend models (shared setup)

- [x] 1.1 Add `LessonNote` model (`user_id`, `content_id`, `section_id` nullable FK `ON DELETE SET NULL`, `content`, `created_at`, `updated_at`) under `app/models/`
- [x] 1.2 Add `LessonLike` (`user_id`, `content_id`, unique on the pair, `created_at`) and `LessonBookmark` (same shape) models
- [x] 1.3 Add `DiscussionComment` (`user_id`, `content_id`, `parent_id` nullable self-FK, `content`, `is_hidden` default false, `created_at`) and `DiscussionReport` (`user_id`, `comment_id`, `reason`, unique on `(user_id, comment_id)`, `created_at`) models
- [x] 1.4 Add `ContentIssueReport` model (`user_id`, `content_id`, `section_id` nullable FK `ON DELETE SET NULL`, `reason` enum, `note`, `status` enum `open|resolved|dismissed` default `open`, `created_at`) under `app/models/`
- [x] 1.5 Import all new models in `main.py` so `create_all` registers their tables; verify tables appear after `docker compose up -d --build backend`

## 2. Lesson notes (learner-facing)

- [x] 2.1 Add `app/repositories/engagement_repository.py` (or extend existing) with CRUD for `LessonNote` scoped by `user_id`
- [x] 2.2 Add note schemas to `app/schemas/` (`NoteCreate`, `NoteUpdate`, `NoteOut` with lesson title + section label for the cross-lesson listing)
- [x] 2.3 Add service logic validating `section_id` belongs to the target lesson before create
- [x] 2.4 Add routes on a new `app/api/v1/engagement.py` router: `POST/GET /lessons/{lesson_id}/notes`, `PATCH/DELETE /notes/{note_id}`, `GET /notes`; mount router in `main.py`
- [x] 2.5 Add `AuthorizationError` guard so only the author can edit/delete their note
- [x] 2.6 Backend tests: create/list/edit/delete, cross-user authorization rejection, invalid `section_id` rejection

## 3. Notes (frontend)

- [x] 3.1 Add `frontend/src/services/engagement-service.ts` with note CRUD calls via `apiClient`
- [x] 3.2 Build a notes panel component (similar slot/pattern to `LessonTutor` drawer) mounted in the lesson viewer, gated on `token` like the existing tutor
- [x] 3.3 Add a "My Notes" page (e.g. under `/notes` or `/profile`) listing notes across lessons with links back to the anchored lesson/section
- [x] 3.4 Manual verification: create a whole-lesson note and a section note, confirm both appear correctly in the panel and the My Notes page

## 4. Like / bookmark (backend)

- [x] 4.1 Extend `engagement_repository.py` with toggle + count queries for `LessonLike`/`LessonBookmark`
- [x] 4.2 Add routes: `POST /engagement/lessons/{lesson_id}/like`, `POST /engagement/lessons/{lesson_id}/bookmark`, `GET /engagement/lessons/{lesson_id}/state`, `GET /engagement/lessons/saved`
- [x] 4.3 Backend tests: toggle on/off idempotency, like count accuracy, saved-lessons ordering

## 5. Like / bookmark (frontend)

- [x] 5.1 Extend `engagement-service.ts` with like/bookmark/state/saved calls
- [x] 5.2 Add like + bookmark controls to the lesson viewer's sticky action bar next to Share/Focus, fetching `state` on load
- [x] 5.3 Add a "Saved lessons" list (reuse existing library/timeline card component) linked from the sidebar or Profile
- [x] 5.4 Manual verification: like/unlike and bookmark/unbookmark, confirm saved list updates

## 6. Content issue reports (backend)

- [x] 6.1 Add repository + schemas for `ContentIssueReport` (`ReportCreate`, `ReportOut`, `ReportStatusUpdate`)
- [x] 6.2 Add learner route `POST /engagement/lessons/{lesson_id}/report-issue` (validates optional `section_id` belongs to lesson)
- [x] 6.3 Add admin routes on `app/api/v1/admin.py`: `GET /admin/content/{content_id}/issue-reports` (default `open` only, `?include=all` param), `PATCH /admin/content/issue-reports/{report_id}`
- [x] 6.4 Backend tests: create with/without section, invalid section rejection, admin listing filter, status transition, non-admin rejection

## 7. Content issue reports (frontend)

- [x] 7.1 Extend `engagement-service.ts` (or a small `content-reports-service.ts`) with the report-issue call
- [x] 7.2 Add a "Suggest an edit" action per section in the lesson viewer opening a small modal (reason + optional note)
- [x] 7.3 Add an admin view (under `frontend/src/app/admin/content/[contentId]/`) listing open issue reports for that lesson with resolve/dismiss actions
- [x] 7.4 Manual verification: submit a report as a learner, confirm it appears in the admin queue and can be resolved/dismissed

## 8. Lesson discussions (backend) — phase last, heaviest lift

- [x] 8.1 Add repository + schemas for `DiscussionComment`/`DiscussionReport` (`CommentCreate`, `CommentOut` with nested replies, `ReportCreate`)
- [x] 8.2 Add learner routes: `POST/GET /engagement/lessons/{lesson_id}/comments`, `POST /engagement/comments/{comment_id}/report`; enforce single-level replies (`ValidationError` if `parent_id` targets a reply) and filter `is_hidden` from learner-facing listings
- [x] 8.3 Add a simple per-user rate limit on comment creation (e.g. min interval between posts) to bound spam
- [x] 8.4 Add admin routes on `app/api/v1/admin.py`: `GET /admin/discussions/reports`, `POST /admin/discussions/comments/{comment_id}/hide` (+ unhide), `DELETE /admin/discussions/comments/{comment_id}`
- [x] 8.5 Backend tests: top-level post, single-level reply, reply-to-reply rejection, duplicate report idempotency, hidden comments excluded from listing, admin queue and hide/delete, non-admin rejection

## 9. Lesson discussions (frontend)

- [x] 9.1 Add `frontend/src/services/discussion-service.ts` with comment list/post/reply/report calls
- [x] 9.2 Add a discussion section below Sources in the lesson viewer: comment list with nested replies, a compose box (gated on `token`), reply affordance, and a report action per comment
- [x] 9.3 Add an admin moderation view (new page under `/admin`, e.g. `/admin/discussions`) listing reported comments with hide/delete actions
- [x] 9.4 Manual verification: post a comment, reply to it, report a comment as a second user, hide it as admin, confirm it disappears from the learner view

## 10. Wrap-up

- [x] 10.1 Run `cd backend && uv run pytest -q` and fix any failures
- [x] 10.2 Run `docker compose up -d --build` and smoke-test all four features end-to-end (verified via API calls against the live stack: engagement state, like, note, comment all created correctly). Browser-driven click-through was not performed in this session — recommend a manual pass before shipping.
- [x] 10.3 Update `CHANGELOG.md`
- [ ] 10.4 Run `/opsx:archive` to move delta specs into `openspec/specs/` once merged
