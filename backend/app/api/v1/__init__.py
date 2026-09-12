from fastapi import APIRouter
from app.api.v1.auth import router as auth_router
from app.api.v1.users import router as users_router
from app.api.v1.chat import router as chat_router
from app.api.v1.roadmap import router as roadmap_router
from app.api.v1.admin import router as admin_router
from app.api.v1.admin_users import router as admin_users_router
from app.api.v1.admin_analytics import router as admin_analytics_router
from app.api.v1.admin_subscriptions import router as admin_subscriptions_router
from app.api.v1.content import router as content_router
from app.api.v1.interview import router as interview_router
from app.api.v1.progress import router as progress_router
from app.api.v1.contributions import router as contributions_router
from app.api.v1.activity import router as activity_router
from app.api.v1.social import router as social_router
from app.api.v1.notifications import router as notifications_router
from app.api.v1.engagement import router as engagement_router
from app.api.v1.messaging import router as messaging_router
from app.api.v1.push import router as push_router
from app.api.v1.contact import router as contact_router
from app.api.v1.payments import router as payments_router
from app.api.v1.mentor import router as mentor_router
from app.api.v1.learner import router as learner_router
from app.api.v1.practice import router as practice_router
from app.api.v1.goal_path import router as goal_path_router
from app.api.v1.diagnostic import router as diagnostic_router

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
