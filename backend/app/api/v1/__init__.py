from fastapi import APIRouter
from app.domains.identity.api import admin_users_router, auth_router, users_router
from app.domains.mentor.api import chat_router, mentor_router
from app.domains.learning.api import (
    diagnostic_router,
    goal_path_router,
    interview_router,
    learner_router,
    practice_router,
    progress_router,
    roadmap_router,
)
from app.domains.curriculum.api import admin_router, content_router
from app.domains.administration.api import admin_analytics_router, admin_subscriptions_router, contact_router, payments_router
from app.domains.community.api import (
    activity_router,
    contributions_router,
    engagement_router,
    messaging_router,
    notifications_router,
    push_router,
    social_router,
)

api_router = APIRouter()
api_router.include_router(auth_router, prefix="/auth", tags=["Authentication"])
api_router.include_router(users_router, prefix="/users", tags=["Users"])
api_router.include_router(chat_router, prefix="/chat", tags=["Chat"])
api_router.include_router(roadmap_router, prefix="/roadmap", tags=["Roadmap"])
api_router.include_router(admin_router, prefix="/admin", tags=["Admin"])
api_router.include_router(admin_users_router, prefix="/admin/users", tags=["Admin · Users"])
api_router.include_router(admin_analytics_router, prefix="/admin/analytics", tags=["Admin · Analytics"])
api_router.include_router(admin_subscriptions_router, prefix="/admin/subscriptions", tags=["Admin · Subscriptions"])
api_router.include_router(content_router, prefix="/content", tags=["Content"])
api_router.include_router(interview_router, prefix="/interview", tags=["Interview"])
api_router.include_router(progress_router, prefix="/progress", tags=["Progress"])
api_router.include_router(learner_router, prefix="/learner", tags=["Learner State"])
api_router.include_router(contributions_router, prefix="/contributions", tags=["Contributions"])
api_router.include_router(activity_router, prefix="/activity", tags=["Activity"])
api_router.include_router(social_router, prefix="/social", tags=["Social"])
api_router.include_router(notifications_router, prefix="/notifications", tags=["Notifications"])
api_router.include_router(engagement_router, prefix="/engagement", tags=["Engagement"])
api_router.include_router(messaging_router, prefix="/messaging", tags=["Messaging"])
api_router.include_router(push_router, prefix="/push", tags=["Push"])
api_router.include_router(contact_router, prefix="/contact", tags=["Contact"])
api_router.include_router(payments_router, prefix="/payments", tags=["Payments"])
api_router.include_router(mentor_router, prefix="/mentor", tags=["Mentor · Lucy"])
api_router.include_router(practice_router, prefix="/practice", tags=["Practice"])
api_router.include_router(goal_path_router, prefix="/goal-path", tags=["Goal-to-Path"])
api_router.include_router(diagnostic_router, prefix="/diagnostic", tags=["Diagnostic"])
