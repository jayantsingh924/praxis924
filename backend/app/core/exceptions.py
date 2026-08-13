from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

class AppException(Exception):
    def __init__(self, code: str, message: str, status_code: int = 400):
        self.code = code
        self.message = message
        self.status_code = status_code
        super().__init__(message)

class ResourceNotFoundError(AppException):
    def __init__(self, message: str = "Requested resource not found"):
        super().__init__("RESOURCE_NOT_FOUND", message, status_code=404)

class AuthenticationError(AppException):
    def __init__(self, message: str = "Invalid credentials or token expired"):
        super().__init__("UNAUTHORIZED", message, status_code=401)

class AuthorizationError(AppException):
    def __init__(self, message: str = "You do not have permission to perform this action"):
        super().__init__("FORBIDDEN", message, status_code=403)

class ValidationError(AppException):
    def __init__(self, message: str = "Invalid request payload"):
        super().__init__("VALIDATION_ERROR", message, status_code=422)

class ResearchUnavailableError(AppException):
    """Research was explicitly requested but cannot be used.

    Carries the resolver's reason in the code so the client can BRANCH rather than just print
    a sentence: `kill_switch` is not something an admin can fix (the UI must not offer to
    enable research), whereas `platform_disabled` is a product decision it may offer to
    reverse, and `no_pack` points at building one. A single flat `VALIDATION_ERROR` for all of
    them is exactly what made a switched-off feature read as a broken feature.

    409 rather than 422: the request was well-formed, the platform state conflicts with it.
    """
    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__("RESEARCH_%s" % reason.upper(), message, status_code=409)

class RateLimitedError(AppException):
    """Too many attempts. Carries its own code so the client can say "wait" rather
    than "wrong password" — telling a throttled user their credentials were wrong
    sends them into a retry loop that only extends the cool-off."""
    def __init__(self, message: str = "Too many attempts — please try again later", retry_after: int = 60):
        self.retry_after = retry_after
        super().__init__("RATE_LIMITED", message, status_code=429)

class PaymentRequiredError(AppException):
    """The learner has no active entitlement (trial expired, not subscribed). Carries
    a distinct 402 + code so the frontend renders a PAYWALL, not a generic error or a
    login redirect — a lapsed learner is authenticated, they just haven't paid."""
    def __init__(self, message: str = "An active subscription is required to access this content."):
        super().__init__("subscription_required", message, status_code=402)


class ServiceUnavailableError(AppException):
    """A required upstream (LLM provider, code sandbox) is down or quota-exhausted.
    The operation is safe to retry — nothing was persisted."""
    def __init__(self, message: str = "Service temporarily unavailable — please try again"):
        super().__init__("SERVICE_UNAVAILABLE", message, status_code=503)

def register_exception_handlers(app: FastAPI):
    @app.exception_handler(AppException)
    async def app_exception_handler(request: Request, exc: AppException):
        # Retry-After is the standard way to tell a client how long to back off;
        # without it a retrying frontend hammers straight back into the limit.
        headers = {}
        retry_after = getattr(exc, "retry_after", None)
        if retry_after:
            headers["Retry-After"] = str(int(retry_after))
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": exc.code,
                    "message": exc.message
                }
            },
            headers=headers or None,
        )
