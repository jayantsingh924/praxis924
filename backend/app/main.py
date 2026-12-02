# Praxis924 — AI-powered skill practice workspace for software engineers.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
# Proprietary and confidential. See the LICENSE file for terms.

import logging
import os

# Configure application logs FIRST — before any app import can emit a record.
# Adds request-id correlation to every line and, when SEQ_URL is set, ships CLEF
# to Seq. With SEQ_URL unset this is console-only, exactly as it was before.
from app.core.config import settings
from app.core.logging_config import configure_logging, shutdown_logging

configure_logging(
    level=settings.LOG_LEVEL,
    log_format=settings.LOG_FORMAT,
    seq_url=settings.SEQ_URL,
    seq_api_key=settings.SEQ_API_KEY,
    seq_level=settings.SEQ_LOG_LEVEL,
    environment=settings.ENV,
)
logger = logging.getLogger("Praxis924")

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from app.core.exceptions import register_exception_handlers
from app.core.middleware import RequestContextMiddleware
from app.api.v1 import api_router

from contextlib import asynccontextmanager
from sqlalchemy import text
from app.core.database import Base, engine, SessionLocal
from app.models.user import User
from app.models.chat import ChatSession, ChatMessage
from app.models.content import (
    Technology, Domain, Framework, ContentItem, LessonSection, Exercise, ExerciseRevision,
    LessonRevision,
    DataSource, ContentChunk,
    GenerationRun, LessonReviewRun, TaxonomyEntry,
    CurriculumPlanRun, SyncRun,
    ResearchRun,
    LessonSectionTranslation, ExerciseTranslation,  # noqa: F401 - create_all needs these
)
from app.models.progress import LessonProgress, ExerciseAttempt, ReviewSchedule  # noqa: F401 - create_all needs these
from app.models.contributions import LessonContribution  # noqa: F401 - create_all needs this
from app.models.challenge import LessonChallenge, ChallengeAttempt  # noqa: F401 - create_all needs these
from app.models.activity import UserSession, LessonTimeSpent  # noqa: F401 - create_all needs these
from app.models.follow import UserFollow  # noqa: F401 - create_all needs this
from app.models.messaging import Conversation, ConversationParticipant, Message  # noqa: F401 - create_all needs these
from app.models.achievement import UserAchievement  # noqa: F401 - create_all needs this
from app.models.platform_setting import PlatformSetting  # noqa: F401 - create_all needs this
from app.models.notification import Notification  # noqa: F401 - create_all needs this
from app.models.push_subscription import PushSubscription  # noqa: F401 - create_all needs this
from app.models.chat_audit_log import ChatAuditLog  # noqa: F401 - create_all needs this
from app.models.engagement import (  # noqa: F401 - create_all needs these
    LessonNote, LessonLike, LessonBookmark, DiscussionComment, DiscussionReport, ContentIssueReport,
)
from app.models.contact import ContactMessage  # noqa: F401 - create_all needs this
from app.models.subscription import Subscription  # noqa: F401 - create_all needs this
from app.models.subscription_payment import SubscriptionPayment  # noqa: F401 - create_all needs this
from app.models.skill import SkillNode, SkillEdge, ContentItemSkill  # noqa: F401 - Mentor OS Phase 0 (ADR 0018); create_all needs these
from app.models.learner_state import LearnerSkillState  # noqa: F401 - Mentor OS Phase 1 (ADR 0019); create_all needs this
from app.models.learner_daily_plan import LearnerDailyPlan  # noqa: F401 - Mentor OS Phase 2 (Spec 5); create_all needs this
from app.models.mentor_observation import MentorObservation  # noqa: F401 - Observation Engine (ADR 0024); create_all needs this
from app.models.learner_event import LearnerEvent  # noqa: F401 - Mentor OS Phase B Observe log (ADR 0020); create_all needs this
from app.models.analytics_event import AnalyticsEvent  # noqa: F401 - canonical analytics log (canonical-analytics-events); separate from LearnerEvent above, create_all needs this
from app.models.learner_readiness import LearnerReadiness  # noqa: F401 - D-4 readiness cache (Lucy Everywhere S3); create_all needs this
from app.models.goal import GoalTarget  # noqa: F401 - Goal-to-Path P0; create_all needs this
from app.models.content_demand import ContentDemandEvent  # noqa: F401 - content supply/demand bridge
from app.core.seed import seed_admin

# Construct the DBOS singleton and register the durable generation workflow + its
# queue. Importing these has no DB side effects; DBOS only connects at launch().
from dbos import DBOS
import app.services.generation_workflow  # noqa: F401 - registers @workflow/@step + queue
import app.services.streak_reminder_workflow  # noqa: F401 - registers the daily @scheduled push job

@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.SEQ_URL:
        logger.info(
            "Structured logging -> Seq at %s (level=%s)", settings.SEQ_URL, settings.SEQ_LOG_LEVEL
        )
    # Enable the pgvector extension (needed for embedding columns), then create tables.
    try:
        with engine.connect() as conn:
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
            conn.commit()
    except Exception as exc:
        logger.warning("Could not enable pgvector extension: %s", exc)
    Base.metadata.create_all(bind=engine)
    # Seed an admin user when ADMIN_EMAIL / ADMIN_PASSWORD are configured
    db = SessionLocal()
    try:
        seed_admin(db)
    except Exception as exc:  # pragma: no cover - never block startup on seeding
        db.rollback()  # leave the shared session usable for the next startup step
        logger.warning("Admin seeding skipped: %s", exc)
    # Seed the curated Technology/Framework taxonomy (idempotent, two-pass).
    try:
        from app.services.taxonomy_service import seed_taxonomy
        seed_taxonomy(db)
    except Exception as exc:  # pragma: no cover - never block startup on seeding
        db.rollback()
        logger.warning("Taxonomy seeding skipped: %s", exc)
    # Optional: auto-seed lessons from a content-pool directory (idempotent).
    # F3 decision (docs/plans/f3-legacy-pool-routes-investigation.md §6): this calls the same
    # legacy Markdown+quiz-YAML `pool_service.import_pool` as the now-deprecated /admin/pool/*
    # routes — deliberately PRESERVED, not migrated or disabled, so a deployment that already
    # sets SEED_POOL_DIR to a Markdown-shaped directory keeps working unchanged. SEED_POOL_DIR
    # is NOT for pointing at this repo's own content_pool/ (that's canonical JSON schema v2 and
    # is loaded via /admin/sync/pull, not startup seeding).
    if settings.SEED_POOL_DIR and os.path.isdir(settings.SEED_POOL_DIR):
        try:
            from app.services.pool_service import import_pool
            stats = import_pool(db, settings.SEED_POOL_DIR)
            logger.info("Seeded content pool from %s: %s", settings.SEED_POOL_DIR, stats)
        except Exception as exc:  # pragma: no cover
            db.rollback()
            logger.warning("Content-pool seeding skipped: %s", exc)
    # Dataset indexing is NOT a DBOS workflow and its uploaded bytes aren't persisted,
    # so an interrupted index can't resume — mark any left "indexing" as failed with a
    # re-upload hint rather than leaving a stuck spinner. (Lesson generation no longer
    # needs orphan recovery here: DBOS.launch() below durably resumes interrupted
    # generation workflows from their last completed step.)
    try:
        from app.models.content import DataSourceStatus
        sources = (
            db.query(DataSource)
            .filter(DataSource.status == DataSourceStatus.indexing)
            .update(
                {
                    DataSource.status: DataSourceStatus.failed,
                    DataSource.error: "Indexing was interrupted (server restart). Please re-upload.",
                },
                synchronize_session=False,
            )
        )
        db.commit()
        if sources:
            logger.info("Recovered orphaned datasets: %s -> failed", sources)
    except Exception as exc:  # pragma: no cover - never block startup on recovery
        db.rollback()
        logger.warning("Orphaned-dataset recovery skipped: %s", exc)
    # Trash retention: permanently purge technologies/frameworks/lessons that were
    # soft-deleted more than TRASH_RETENTION_DAYS ago. No periodic scheduler exists
    # in this codebase, so this runs once per boot (Docker Compose restarts on every
    # deploy, which is frequent enough) — mirrors the orphaned-dataset recovery above.
    try:
        from app.repositories.content_repository import content_repository
        purged = content_repository.purge_expired_trash(db, retention_days=settings.TRASH_RETENTION_DAYS)
        if any(purged.values()):
            logger.info("Purged expired trash (retention=%sd): %s", settings.TRASH_RETENTION_DAYS, purged)
    except Exception as exc:  # pragma: no cover - never block startup on purge
        db.rollback()
        logger.warning("Trash retention purge skipped: %s", exc)
    # Notification retention: drop read notifications older than the window (never
    # unread). Same once-per-boot approach as the trash purge above.
    try:
        from app.repositories.notification_repository import notification_repository
        n_purged = notification_repository.purge_expired(db, retention_days=settings.NOTIFICATION_RETENTION_DAYS)
        if n_purged:
            logger.info("Purged %s expired read notifications (retention=%sd).", n_purged, settings.NOTIFICATION_RETENTION_DAYS)
    except Exception as exc:  # pragma: no cover - never block startup on purge
        db.rollback()
        logger.warning("Notification retention purge skipped: %s", exc)
    finally:
        db.close()

    # Launch DBOS: connect to the system DB, run migrations, start the queue workers,
    # and durably resume any generation workflow interrupted by a crash/restart.
    try:
        DBOS.launch()
        logger.info("DBOS launched: durable lesson-generation workflows are active")
    except Exception as exc:  # pragma: no cover - surface but don't hard-crash boot
        logger.error("DBOS launch failed (generation will be unavailable): %s", exc)

    # Start the messaging WebSocket backplane subscriber (best-effort — live delivery
    # only; if it can't start, REST messaging still works).
    try:
        from app.services.ws_manager import ws_manager
        await ws_manager.start()
    except Exception as exc:  # pragma: no cover
        logger.warning("Messaging WS subscriber not started: %s", exc)

    yield

    # Graceful shutdown: stop the WS subscriber, then DBOS.
    try:
        from app.services.ws_manager import ws_manager
        await ws_manager.stop()
    except Exception as exc:  # pragma: no cover
        logger.warning("Messaging WS subscriber shutdown skipped: %s", exc)
    try:
        DBOS.destroy()
    except Exception as exc:  # pragma: no cover
        logger.warning("DBOS shutdown skipped: %s", exc)
    # Last: drain the Seq queue so a clean shutdown doesn't discard the final
    # events — which are exactly the ones explaining why we shut down.
    shutdown_logging()

# Interactive docs and the OpenAPI schema are off in production (config forces
# ENABLE_API_DOCS=False there). The schema enumerates every admin route and its
# request shape — free reconnaissance, and nothing in prod needs it served.
# openapi_url must be None too: leaving it set keeps the full schema downloadable
# even with the Swagger UI hidden, which defeats the point.
_docs_on = settings.ENABLE_API_DOCS

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="AI-powered software engineering skill practice and learning workspace",
    version=settings.APP_VERSION,
    openapi_url=f"{settings.API_V1_STR}/openapi.json" if _docs_on else None,
    docs_url="/docs" if _docs_on else None,
    redoc_url="/redoc" if _docs_on else None,
    lifespan=lifespan
)
if not _docs_on:
    logger.info("API docs disabled (ENV=%s): /docs, /redoc and openapi.json are not served.", settings.ENV)

# Set CORS origins
if settings.BACKEND_CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.BACKEND_CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

# Added AFTER CORS, which makes it the OUTERMOST middleware (Starlette builds the
# stack in reverse) — so every request, including CORS preflights and anything
# that fails inside CORS, gets a request id and an access log line.
app.add_middleware(RequestContextMiddleware)

# Register handlers
register_exception_handlers(app)

# Serve uploaded profile photos (persisted on the "uploads" Docker volume).
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")

# Include v1 Router Dispatcher
app.include_router(api_router, prefix=settings.API_V1_STR)

@app.get("/health", tags=["Health"])
async def health_check():
    """Liveness + build identity.

    `status` answers "is a process up?" (container healthcheck).
    `git_commit` answers "is the *correct* build up?" — the acceptance version gate.
    A 200 with the wrong commit is a failed experiment, not a green healthcheck.
    """
    return {
        "status": "healthy",
        "version": settings.APP_VERSION,
        "git_commit": settings.GIT_COMMIT,
    }


@app.get("/health/ready", tags=["Health"])
async def readiness_check():
    """Readiness check — verifies the database is reachable before serving traffic."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"status": "ready", "database": "ok"}
    except Exception as exc:  # pragma: no cover - depends on a live DB
        logger.warning("Readiness check failed: %s", exc)
        return JSONResponse(
            status_code=503,
            content={"status": "not_ready", "database": "unreachable"},
        )
