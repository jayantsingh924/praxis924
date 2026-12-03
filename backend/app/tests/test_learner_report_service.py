"""Unit tests for learner_report_service.compute_engagement — the ported,
now-server-side version of the frontend's former computeRating(). See
openspec/changes/learner-report-card-v2/ for why this moved: the PDF used to
be the ONLY place this ran, and it blended login recency into a "days since
activity" figure that fed both the score and a verdict sentence, producing a
learner report that could say "No activity in 20 days" right next to
"Logged in 7/25/2026" for the same account. These tests pin the exact repro
scenario alongside the ordinary grade-boundary cases."""
from datetime import datetime, timedelta, timezone

from app.domains.learning.services.learner_report_service import EngagementResult, _learning_status, _recommendation, compute_engagement

NOW = datetime(2026, 8, 14, 12, 0, 0, tzinfo=timezone.utc)


def test_new_learner_has_no_score():
    result = compute_engagement(
        lessons_completed=0, exercises_attempted=0, session_count=0,
        completion_pct=0, accuracy_pct=0, streak_days=0,
        joined_at=NOW - timedelta(days=30),
        last_learning_activity=None, last_account_activity=None, now=NOW,
    )
    assert result.grade == "NEW"
    assert result.score is None


def test_getting_started_grade_for_brand_new_account():
    result = compute_engagement(
        lessons_completed=1, exercises_attempted=0, session_count=1,
        completion_pct=10, accuracy_pct=0, streak_days=1,
        joined_at=NOW - timedelta(days=1),
        last_learning_activity=NOW - timedelta(hours=2),
        last_account_activity=NOW - timedelta(hours=2), now=NOW,
    )
    assert result.grade == "S"
    assert result.score is None
    assert "Day 2" in result.verdict


def test_grade_a_for_high_score():
    result = compute_engagement(
        lessons_completed=50, exercises_attempted=20, session_count=10,
        completion_pct=100, accuracy_pct=100, streak_days=20,
        joined_at=NOW - timedelta(days=60),
        last_learning_activity=NOW - timedelta(hours=1),
        last_account_activity=NOW - timedelta(hours=1), now=NOW,
    )
    assert result.grade == "A"
    assert result.score is not None and result.score >= 85


def test_grade_b_at_exact_boundary_score():
    # completion 90*.4=36 + accuracy 70*.3=21 + recency(5d->65)*.2=13 + streak 0 = 70
    result = compute_engagement(
        lessons_completed=9, exercises_attempted=10, session_count=5,
        completion_pct=90, accuracy_pct=70, streak_days=0,
        joined_at=NOW - timedelta(days=60),
        last_learning_activity=NOW - timedelta(days=5),
        last_account_activity=NOW - timedelta(days=5), now=NOW,
    )
    assert result.grade == "B"
    assert result.score == 70


def test_grade_c_at_exact_boundary_score():
    # completion 60*.4=24 + accuracy 60*.3=18 + recency(10d->40)*.2=8 + streak 0 = 50
    result = compute_engagement(
        lessons_completed=6, exercises_attempted=10, session_count=5,
        completion_pct=60, accuracy_pct=60, streak_days=0,
        joined_at=NOW - timedelta(days=60),
        last_learning_activity=NOW - timedelta(days=10),
        last_account_activity=NOW - timedelta(days=10), now=NOW,
    )
    assert result.grade == "C"
    assert result.score == 50


def test_grade_d_login_only_learner_bug_repro():
    """The exact reported scenario: one login 20 days ago, zero lesson/exercise
    history ever. Must produce a grade/score matching the observed PDF (At
    Risk, 25/100) AND a verdict that names "learning activity" specifically —
    never a bare "No activity" that a nearby "Logged in" line would contradict."""
    result = compute_engagement(
        lessons_completed=0, exercises_attempted=0, session_count=1,
        completion_pct=0, accuracy_pct=0, streak_days=0,
        joined_at=NOW - timedelta(days=60),
        last_learning_activity=None,
        last_account_activity=NOW - timedelta(days=20), now=NOW,
    )
    assert result.grade == "D"
    assert result.score == 25
    assert "learning activity" in result.verdict
    assert not result.verdict.lower().startswith("no activity")


def test_verdict_cites_days_since_learning_not_days_since_login():
    """A learner who stopped LEARNING 30 days ago but logged in again just
    yesterday must not have that recent login silently launder the verdict
    into looking current — the verdict math still uses the fresher of the two
    signals for scoring (unchanged from the original formula), but the
    learning-specific wording must reference the learner's own stale learning
    date whenever it fires."""
    result = compute_engagement(
        lessons_completed=1, exercises_attempted=0, session_count=5,
        completion_pct=5, accuracy_pct=0, streak_days=0,
        joined_at=NOW - timedelta(days=90),
        last_learning_activity=NOW - timedelta(days=30),
        last_account_activity=NOW - timedelta(days=30), now=NOW,
    )
    assert "No learning activity in 30 days" in result.verdict


def test_recent_login_masks_stale_learning_from_the_inactivity_verdict():
    """When the learner's account activity IS recent (login 2 days ago) even
    though learning is stale (40 days), the >14-day 'no activity' verdict
    branch must not fire at all — the recency score already reflects the
    recent login, and no verdict should claim an inactivity gap that a very
    recent login would contradict."""
    result = compute_engagement(
        lessons_completed=1, exercises_attempted=0, session_count=5,
        completion_pct=5, accuracy_pct=0, streak_days=0,
        joined_at=NOW - timedelta(days=90),
        last_learning_activity=NOW - timedelta(days=40),
        last_account_activity=NOW - timedelta(days=2), now=NOW,
    )
    assert "No learning activity" not in result.verdict
    assert "No activity" not in result.verdict


# ── learning_status + recommendation ────────────────────────────────────────
# The exact fix for the report reading a login-only learner as "At Risk":
# _learning_status is a factual yes/no ("has this learner ever completed a
# lesson or attempted an exercise?"), and _recommendation checks it BEFORE
# the engagement grade — see both functions' docstrings.

def test_learning_status_not_started():
    assert _learning_status(lessons_completed=0, exercises_attempted=0) == "not_started"


def test_learning_status_in_progress_from_lesson():
    assert _learning_status(lessons_completed=1, exercises_attempted=0) == "in_progress"


def test_learning_status_in_progress_from_exercise():
    assert _learning_status(lessons_completed=0, exercises_attempted=1) == "in_progress"


def test_recommendation_not_started_overrides_a_low_grade():
    """The exact scenario from the bug report: a learner who never started
    can still mathematically score low enough for grade D (neutral accuracy
    default + zero completion). The recommendation must say 'hasn't started',
    never 're_engage' — that would falsely imply they were engaging before."""
    engagement = EngagementResult(grade="D", score=25, headline="At Risk", verdict="whatever")
    rec = _recommendation("not_started", engagement)
    assert rec.action == "encourage_start"
    assert rec.reason and "start" in rec.reason.lower()


def test_recommendation_re_engage_for_a_lapsed_learner():
    """A learner who DID make real progress (learning_status=in_progress) and
    has since gone quiet (grade D) still gets the re-engagement framing —
    only a genuinely never-started learner is reclassified."""
    engagement = EngagementResult(grade="D", score=30, headline="At Risk", verdict="whatever")
    rec = _recommendation("in_progress", engagement, 40)
    assert rec.action == "re_engage"


def test_recommendation_recent_learning_vetoes_re_engage_at_the_boundary():
    """Grade "D" alone is not evidence of going quiet: completion carries 40% of
    the score against the WHOLE published curriculum, so an early learner is
    dominated by that term however well they do. Real prod account (2026-08-28):
    9/152 lessons = 6% completion contributed 2.4 of 40 points and pinned the
    score at 44 = "D", while the recency term scored a full 20/20 because they
    had studied the night before.

    Both sides of the boundary are asserted — a threshold tested only on the
    side that fires is how it silently stops applying."""
    engagement = EngagementResult(grade="D", score=44, headline="At Risk", verdict="whatever")

    for days in (0, 1, 2, 3):
        rec = _recommendation("in_progress", engagement, days)
        assert rec.action == "none", f"studied {days} day(s) ago is not 'gone quiet'"
        assert rec.reason is None

    rec = _recommendation("in_progress", engagement, 4)
    assert rec.action == "re_engage", "past the window the nudge must come back"


def test_recommendation_never_started_still_wins_over_the_recent_learning_veto():
    """Order matters: `not_started` is the factual case and is decided first, so
    it keeps its own copy rather than being flattened into a silent "none" by the
    veto. (Unreachable in practice — no learning activity means no recency — but
    pinned so a future reordering can't quietly drop the nudge.)"""
    engagement = EngagementResult(grade="D", score=25, headline="At Risk", verdict="whatever")
    rec = _recommendation("not_started", engagement, 0)
    assert rec.action == "encourage_start"


def test_recommendation_none_when_not_at_risk():
    engagement = EngagementResult(grade="B", score=75, headline="Good", verdict="whatever")
    rec = _recommendation("in_progress", engagement)
    assert rec.action == "none"
    assert rec.reason is None
