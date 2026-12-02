# Praxis924 — lesson discussion thread data access (comments, replies, reports).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from uuid import UUID
from typing import Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.domains.community.models.engagement import DiscussionComment, DiscussionReport


class DiscussionRepository:
    def get_comment(self, db: Session, comment_id: UUID) -> Optional[DiscussionComment]:
        return db.query(DiscussionComment).filter(DiscussionComment.id == comment_id).first()

    def create_comment(self, db: Session, *, user_id: UUID, content_id: UUID,
                        content: str, parent_id: Optional[UUID]) -> DiscussionComment:
        row = DiscussionComment(user_id=user_id, content_id=content_id, content=content, parent_id=parent_id)
        db.add(row)
        db.commit()
        db.refresh(row)
        return row

    def list_thread(self, db: Session, content_id: UUID) -> list[DiscussionComment]:
        """Top-level comments (oldest first) with their non-hidden replies nested."""
        top_level = (
            db.query(DiscussionComment)
            .filter(
                DiscussionComment.content_id == content_id,
                DiscussionComment.parent_id.is_(None),
                DiscussionComment.is_hidden.is_(False),
            )
            .order_by(DiscussionComment.created_at.asc())
            .all()
        )
        if not top_level:
            return []
        parent_ids = [c.id for c in top_level]
        replies = (
            db.query(DiscussionComment)
            .filter(DiscussionComment.parent_id.in_(parent_ids), DiscussionComment.is_hidden.is_(False))
            .order_by(DiscussionComment.created_at.asc())
            .all()
        )
        replies_by_parent: dict = {}
        for r in replies:
            replies_by_parent.setdefault(r.parent_id, []).append(r)
        for c in top_level:
            c.replies = replies_by_parent.get(c.id, [])
        return top_level

    def report_comment(self, db: Session, *, user_id: UUID, comment_id: UUID, reason: str) -> bool:
        """Returns True if this created a new report, False if this user already
        reported this comment (a no-op, not an error)."""
        existing = (
            db.query(DiscussionReport)
            .filter(DiscussionReport.user_id == user_id, DiscussionReport.comment_id == comment_id)
            .first()
        )
        if existing:
            return False
        db.add(DiscussionReport(user_id=user_id, comment_id=comment_id, reason=reason))
        db.commit()
        return True

    def list_reported_comments(self, db: Session) -> list[tuple]:
        """(comment, report_count, [reasons]) for every comment with >=1 report."""
        rows = (
            db.query(DiscussionComment, func.count(DiscussionReport.id))
            .join(DiscussionReport, DiscussionReport.comment_id == DiscussionComment.id)
            .group_by(DiscussionComment.id)
            .order_by(func.count(DiscussionReport.id).desc())
            .all()
        )
        results = []
        for comment, count in rows:
            reasons = [
                r.reason for r in
                db.query(DiscussionReport).filter(DiscussionReport.comment_id == comment.id).all()
            ]
            results.append((comment, count, reasons))
        return results

    def list_recent_comments(self, db: Session, limit: int = 100) -> list[tuple]:
        """(comment, report_count) for the newest comments — REPORTED OR NOT.

        `list_reported_comments` INNER JOINs reports, which makes it a moderation QUEUE:
        a comment nobody reported is invisible to admins by construction. The owner hit
        exactly that in real use — posted a comment, it persisted, learners could see it,
        and it never reached an admin (measured: 1 comment, 0 reports, queue returned 0).
        This is the inbox that was missing; the queue keeps its own, narrower job.

        OUTER JOIN so the report count rides along without filtering anything out.
        """
        rows = (
            db.query(DiscussionComment, func.count(DiscussionReport.id))
            .outerjoin(DiscussionReport, DiscussionReport.comment_id == DiscussionComment.id)
            .group_by(DiscussionComment.id)
            .order_by(DiscussionComment.created_at.desc())
            .limit(limit)
            .all()
        )
        return [(c, int(n or 0)) for c, n in rows]

    def set_hidden(self, db: Session, comment: DiscussionComment, hidden: bool) -> DiscussionComment:
        comment.is_hidden = hidden
        db.commit()
        db.refresh(comment)
        return comment

    def delete_comment(self, db: Session, comment: DiscussionComment) -> None:
        db.delete(comment)
        db.commit()


discussion_repository = DiscussionRepository()
