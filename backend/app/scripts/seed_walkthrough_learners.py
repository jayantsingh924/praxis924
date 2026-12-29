# Praxis924 — seed deterministic learner scenarios for the LX end-to-end walkthrough.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# DEV/QA ONLY — creates five `walk-*@praxis924.test` learners in precise progression states so a
# Playwright walkthrough can exercise every learner surface (new, in-progress, cross-domain,
# caught-up). Idempotent: deletes any prior walk-* learners (progress cascades) and rebuilds.
# NEVER run against production — it writes learner rows. Guarded on a non-prod marker below.

import sys
from datetime import datetime, timezone

from app.core.database import SessionLocal
from app.core.security import get_password_hash
from app.domains.identity.models.user import User, UserRole, ExperienceLevel
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Framework, Domain, Technology
from app.domains.learning.models.progress import LessonProgress
from app.domains.community.models.activity import LessonTimeSpent

PASSWORD = "Walk#Through924"          # dev-only fixture credential
EMAIL_DOMAIN = "praxis924.test"
NOW = datetime.now(timezone.utc)


def _published(db, framework_slug):
    """Published lessons of a learning path (schema Framework), by slug, order_index-sorted."""
    fw = db.query(Framework).filter(Framework.slug == framework_slug,
                                    Framework.deleted_at.is_(None)).first()
    if fw is None:
        return None, []
    lessons = (db.query(ContentItem)
               .filter(ContentItem.framework_id == fw.id,
                       ContentItem.status == ContentStatus.published,
                       ContentItem.deleted_at.is_(None))
               .order_by(ContentItem.order_index, ContentItem.slug).all())
    return fw, lessons


def _published_for_technology(db, tech_slug):
    """Every published lesson reachable on a technology's track, whatever path it sits in.

    The caught-up learner must have finished the WHOLE track. Naming two paths here went stale
    the day the content pool added more JavaScript paths: walk-done then had lessons left and
    never reached all_caught_up."""
    return (db.query(ContentItem)
            .join(Framework, ContentItem.framework_id == Framework.id)
            .join(Domain, Framework.domain_id == Domain.id)
            .join(Technology, Domain.technology_id == Technology.id)
            .filter(Technology.slug == tech_slug,
                    Framework.deleted_at.is_(None),
                    ContentItem.status == ContentStatus.published,
                    ContentItem.deleted_at.is_(None))
            .all())


def _mk_user(db, handle, track, onboarded=True):
    email = f"walk-{handle}@{EMAIL_DOMAIN}"
    u = User(
        email=email, password_hash=get_password_hash(PASSWORD),
        full_name=f"Walkthrough {handle.title()}", role=UserRole.user,
        experience_level=ExperienceLevel.fresher,
        target_role="Backend Developer",
        learning_track=track, onboarding_completed=onboarded, email_verified=True,
    )
    db.add(u); db.flush()
    return u, email


def _complete(db, user, lesson):
    db.add(LessonProgress(user_id=user.id, lesson_id=lesson.id, completed=True, completed_at=NOW))


def _open(db, user, lesson, seconds=90):
    # Ladder "opened" = LessonProgress row (record_open). Heartbeat alone is Resume
    # activity, not a reading act — without the progress row Authority stays on
    # read_lesson / LESSON_NOT_OPENED and mid-path walkers never earn finish_reading.
    db.add(LessonProgress(user_id=user.id, lesson_id=lesson.id, completed=False))
    db.add(LessonTimeSpent(user_id=user.id, lesson_id=lesson.id,
                           total_seconds=seconds, last_heartbeat_at=NOW))


def main():
    db = SessionLocal()
    try:
        # Non-prod guard: refuse if there is meaningful real learner data. A dev DB has the
        # seeded admin + a handful of test rows; prod has real learners. Belt-and-braces only —
        # the operator must still never point this at prod.
        real_learners = (db.query(User)
                         .filter(User.role == UserRole.user,
                                 ~User.email.like("walk-%"),
                                 ~User.email.like("%@example.com"),
                                 # e2e specs register on reserved example.com subdomains
                                 # (goalwalk.example.com) and on praxis924-e2e.com.
                                 ~User.email.like("%.example.com"),
                                 ~User.email.like("%@praxis924-e2e.com"),
                                 ~User.email.like("%@%.test"))
                         .count())
        if real_learners > 25:
            print(f"REFUSING: {real_learners} real learner accounts present — looks like production.")
            sys.exit(2)

        # Idempotent reset.
        old = db.query(User).filter(User.email.like(f"walk-%@{EMAIL_DOMAIN}")).all()
        for u in old:
            db.delete(u)   # progress/time-spent cascade on user_id
        db.flush()

        _, py_basics = _published(db, "python-basics")
        _, fa_intro = _published(db, "getting-started-with-fastapi")
        _, js_basics = _published(db, "javascript-basics")
        _, react_path = _published(db, "components-and-rendering")

        out = []

        # 1) NEW learner: no track, onboarding not completed, zero progress → onboarding + track_start.
        u, email = _mk_user(db, "new", track=None, onboarded=False)
        out.append(("new (onboarding, track_start)", email))

        # 2) IN-PROGRESS Python: track=python, opened (not completed) the first Python lesson.
        u, email = _mk_user(db, "python", track="python")
        if py_basics:
            _open(db, u, py_basics[0])
        out.append(("in-progress python (continue_lesson)", email))

        # 3) IN-PROGRESS FastAPI: completed python-basics, done 2 fastapi lessons, opened the 3rd.
        u, email = _mk_user(db, "fastapi", track="python")
        for l in py_basics:
            _complete(db, u, l)
        if len(fa_intro) >= 3:
            _complete(db, u, fa_intro[0]); _complete(db, u, fa_intro[1])
            _open(db, u, fa_intro[2])
        out.append(("in-progress fastapi (mid-path, scoped progress)", email))

        # 4) REACT/JS learner: track=javascript, completed js-basics, opened the React (nested-domain) path.
        u, email = _mk_user(db, "react", track="javascript")
        for l in js_basics:
            _complete(db, u, l)
        if react_path:
            _open(db, u, react_path[0])
        out.append(("react/js (nested domain frontend-development/react)", email))

        # 5) CAUGHT-UP learner: track=javascript, completed EVERY published js lesson → all_caught_up.
        u, email = _mk_user(db, "done", track="javascript")
        for l in _published_for_technology(db, "javascript"):
            _complete(db, u, l)
        out.append(("caught-up (all_caught_up terminal state)", email))

        db.commit()
        print("Seeded walkthrough learners (password identical for all):")
        for label, email in out:
            print(f"  - {email:40s} {label}")
        print(f"\nPassword: {PASSWORD}")
        print(f"Content available — python-basics:{len(py_basics)} fastapi-intro:{len(fa_intro)} "
              f"js-basics:{len(js_basics)} react:{len(react_path)}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
