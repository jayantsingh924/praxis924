from typing import List
from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# The insecure dev default — rejected when ENV=production.
_INSECURE_SECRET_KEY = "supersecret_default_key_change_in_production_100k_users_key"

# Every SECRET_KEY value that is published in this repository. A key anyone can
# read lets anyone forge an HS256 access token for any user id, so production must
# refuse all of them — not just the code default. The `.env.example` placeholder is
# 33 chars and slipped past the old length-only check; copying that file to `.env`
# and setting ENV=production used to boot with a public signing key.
_PUBLISHED_SECRET_KEYS = frozenset({
    _INSECURE_SECRET_KEY,
    "generate_a_secure_random_key_here",
})

class Settings(BaseSettings):
    PROJECT_NAME: str = "Praxis924"
    API_V1_STR: str = "/api/v1"
    ENV: str = "development"
    # Build identity exposed on GET /health. Baked into the Docker image at build
    # time (Dockerfile ARG → ENV); never "whatever is listening on :8000". Acceptance
    # asserts running git_commit == EXPECTED_GIT_COMMIT before any scenario runs —
    # a port-check is not a version-check (journey-authority experiment validity).
    # Default "unknown" means the process was started without an identity; acceptance
    # must refuse that rather than silently testing a stale artifact.
    APP_VERSION: str = "1.0.0"
    GIT_COMMIT: str = "unknown"
    
    # Security
    SECRET_KEY: str = "supersecret_default_key_change_in_production_100k_users_key"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    # Cut from 7 days: tokens live in localStorage, so a refresh token is the prize
    # any XSS is after, and its lifetime is exactly how long a theft stays useful.
    REFRESH_TOKEN_EXPIRE_DAYS: int = 3

    # Login brute-force throttle (services/login_guard.py). Counts FAILED attempts
    # in Redis over a rolling window; a success clears the account counter. Both
    # limits are needed — see the module docstring. 0 disables that dimension.
    # The per-ACCOUNT limit is the real brute-force control and is tight.
    LOGIN_MAX_FAILURES_PER_ACCOUNT: int = 8
    # The per-IP limit is only a credential-stuffing backstop and is deliberately
    # loose: an office, campus or mobile carrier puts hundreds of legitimate users
    # behind ONE address, so a tight per-IP cap locks out a whole building because
    # a handful of people mistyped their passwords. Tuned to catch a script
    # walking a leaked list, not a bad morning at a shared network.
    LOGIN_MAX_FAILURES_PER_IP: int = 50
    LOGIN_FAILURE_WINDOW_MINUTES: int = 15

    # Registration attempts per IP per window. Same shared-NAT reasoning: this only
    # needs to make enumerating a list of addresses impractical (that takes
    # thousands of probes), not to police a classroom signing up together.
    REGISTER_MAX_PER_IP: int = 20
    # Onboarding offers a technology as a track only when it has at least this many
    # published lessons (fix-first-learner-onboarding D10). Below it, a learner's journey
    # would end almost at once (AWS had 1 lesson in the audit).
    ONBOARDING_MIN_TRACK_LESSONS: int = 5
    REGISTER_WINDOW_MINUTES: int = 60

    # Require a verified email before a new account can sign in. Accounts that
    # existed before the f3a7c1d9e4b2 migration were grandfathered as verified, so
    # turning this on does not lock out existing learners.
    # ⚠️ This hard-depends on outbound email: with SMTP_HOST unset, verification
    # links are only logged, so nobody who registers can ever sign in. Keep it
    # False until SMTP is confirmed working in the target environment.
    REQUIRE_VERIFIED_EMAIL_FOR_LOGIN: bool = False

    # Journey authority (fix-first-learner-onboarding, D4): with an active goal, the
    # learner's next step comes from the goal path, and the roadmap is a projection of it.
    # Off restores the old track walk. This is the rollback switch.
    JOURNEY_GOAL_AUTHORITY: bool = True

    # Expose /docs, /redoc and openapi.json. Forced off in production by the
    # validator below — the schema maps every admin route for an attacker.
    ENABLE_API_DOCS: bool = True

    # ── Observability: structured logging + Seq (core/logging_config.py) ──────
    # Structured logs with request ids are ALWAYS on; SEQ_URL only adds a second
    # sink. Unset (the default) = console-only, i.e. exactly the previous
    # behaviour, so this can never break an environment that hasn't opted in —
    # the same dev-fallback pattern as SMTP/VAPID/the LLM providers.
    LOG_LEVEL: str = "INFO"
    # "console" (human-readable, for `docker compose logs -f backend`) or "json"
    # (CLEF on stdout, for a platform collector that scrapes the container).
    LOG_FORMAT: str = "console"
    # Seq ingestion base URL, e.g. http://seq:5341 in compose, or a remote Seq.
    # ⚠️ Seq writes events to DISK and prod's Postgres shares the single 50 GiB
    # root volume (CLAUDE.md), so a retention policy is REQUIRED before pointing
    # production at a Seq — see docs/ops/seq-structured-logging.md.
    SEQ_URL: str = ""
    SEQ_API_KEY: str = ""
    # Ship at a higher level than the console when logs get noisy or disk is
    # tight — e.g. SEQ_LOG_LEVEL=WARNING keeps INFO in stdout only.
    SEQ_LOG_LEVEL: str = "INFO"

    # ── Observability: Langfuse LLM tracing (integrations/observability/tracing.py) ──
    # Off unless BOTH keys are set — same opt-in pattern as Seq. With keys, every
    # LLM call becomes a Langfuse generation (model, latency, tokens, failover).
    LANGFUSE_PUBLIC_KEY: str = ""
    LANGFUSE_SECRET_KEY: str = ""
    # Self-hosted Langfuse, e.g. http://host.docker.internal:3100 from inside compose.
    LANGFUSE_BASE_URL: str = "https://cloud.langfuse.com"
    # 0.0–1.0; lower it if trace volume (or ClickHouse disk) becomes a concern.
    LANGFUSE_SAMPLE_RATE: float = 1.0
    # Learner content (Lucy chats, code a learner asks about) is REDACTED in traces
    # by default: Langfuse is a store outside export_lucy_data/delete_lucy_data, the
    # same GDPR reason Lucy's graph has no checkpointer. Traces still carry model,
    # latency, tokens and message lengths. Flip on only for local debugging.
    LANGFUSE_CAPTURE_LEARNER_CONTENT: bool = False
    # ── Langfuse prompt management (app/core/prompt_registry.py) ──
    # Off by default: every prompt comes from the prompts.py files. When on (and the keys
    # above are set), prompts with this label in Langfuse override the code text;
    # the code text stays the fallback. Push the code prompts first with
    # `python -m app.scripts.generate_prompts_langfuse`.
    LANGFUSE_PROMPTS_ENABLED: bool = False
    LANGFUSE_PROMPT_LABEL: str = "production"
    # How long a fetched prompt is reused before Langfuse is asked again, and how
    # long the code text is used after a failed fetch (so an outage never adds a
    # timeout to every LLM call).
    LANGFUSE_PROMPT_CACHE_SECONDS: int = 300

    # Databases
    DATABASE_URL: str = "postgresql+psycopg://postgres:postgrespassword123@db:5432/praxis924"
    REDIS_URL: str = "redis://redis:6379/0"

    # DBOS (durable workflow engine for content generation).
    # System DB lives on the same Postgres server, in its own database.
    DBOS_SYSTEM_DATABASE_URL: str = "postgresql://postgres:postgrespassword123@db:5432/praxis924_dbos_sys"
    DBOS_CONDUCTOR_KEY: str = ""        # optional: connect to the DBOS Conductor dashboard
    GENERATION_CONCURRENCY: int = 1     # lessons generated in parallel (1 = respect LLM rate limits)

    # AI turns per learner per day: Lucy chat, Explain code and Explain differently together.
    # Counted in Redis. When Redis is down, Lucy chat goes on (a Redis blip must not take her
    # down to enforce a soft quota) and the two explain features stop. 0 disables the limit.
    LUCY_DAILY_TURN_LIMIT: int = 50
    # "Explain in simpler words" under each lesson heading. It is written only by gpt-4o, so it
    # needs OPENAI_API_KEY, and ALLOW_PAID_PROVIDERS=true in production.
    EXPLAIN_DIFFERENTLY_ENABLED: bool = False

    # Observation Engine thresholds (ADR 0024, OQ-1: experiment-layer — tune freely
    # against real learner data; active values are stamped into each observation's
    # policy_version so history stays interpretable after tuning). Below MIN relevant
    # attempts the engine says NOTHING about a skill (C8); at HIGH the observation's
    # carried confidence becomes "high".
    OBS_MIN_EVIDENCE: int = 5
    OBS_HIGH_EVIDENCE: int = 15

    # Tutoring engine (app/engine). Empty = the bundled open engine, app.engine.basic.
    # A module path ("praxis924_engine") or "entrypoint:<name>" loads an installed one.
    ENGINE_PROVIDER: str = ""

    # Token budget for the verbatim slice of a Lucy transcript replayed each turn.
    # Budgeted in TOKENS, not messages: a message-count cap is blown by a single
    # long code paste. Turns beyond the budget collapse into a stored summary.
    # 0 disables truncation (replays everything — the old, unbounded behaviour).
    LUCY_HISTORY_TOKEN_BUDGET: int = 1500

    # Hard cap on LLM calls per Lucy turn (the tool loop's stop). A tool-happy
    # turn without this can burn a free tier's whole minute quota and take chat
    # down for EVERY learner, not just the one who asked. Small by design: a
    # no-tool answer costs 1, a one-tool answer costs 2.
    LUCY_MAX_LLM_CALLS_PER_TURN: int = 4
    
    # CORS Origins
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]
    
    # AI Services
    # Generation provider priority: OpenAI -> OpenRouter -> Groq -> NVIDIA -> Gemini -> HF
    # (first one with a key wins).
    # OpenAI sits FIRST when configured: it is a paid, rate-reliable provider, so it carries
    # bulk work (e.g. section generation across a whole curriculum) that the free tiers below
    # cannot sustain without cooldown cascades. Absent key => chain is exactly as before.
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"
    # OpenRouter is optional and sits next: it routes to many models behind one key, so it
    # does not share a quota with the single-vendor free tiers below it.
    OR_API_KEY: str = ""
    OR_MODEL: str = "meta-llama/llama-3.3-70b-instruct"
    NVIDIA_API_KEY: str = ""
    NVIDIA_MODEL: str = "meta/llama-3.3-70b-instruct"
    GROQ_API_KEY: str = ""
    # 500K TPD / 30K TPM free-tier budget (vs 100K TPD / 12K TPM for llama-3.3-70b-versatile) —
    # switched 2026-07 after the 70b model's daily quota was getting exhausted by generation load.
    GROQ_MODEL: str = "meta-llama/llama-4-scout-17b-16e-instruct"
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.0-flash"
    HF_TOKEN: str = ""
    HF_MODEL: str = "Qwen/Qwen2.5-72B-Instruct"
    # Independent lesson-quality review: force a specific provider ("openai" | "openrouter"
    # | "groq" | "nvidia" | "gemini" | "hf") for review calls so the reviewer can differ
    # from the generator. Empty (default) = use the normal failover chain.
    REVIEW_LLM_PROVIDER: str = ""
    # Does the exercise ANSWER audit (backlog B7) get to mutate content, or only report?
    # Default False = ADVISORY: verdicts are logged and surfaced for a human, never acted on.
    #
    # This default is a deliberate policy, not caution for its own sake. Deterministic
    # validators are 100% confident by construction ("these two options are identical");
    # an LLM reviewer is not. On the FastAPI Path 1 corpus this audit produced confident,
    # factually wrong verdicts alongside correct ones — auto-regenerating on those would
    # have replaced CORRECT exercises (see backlog B10). Final authority stays with the
    # deterministic rules and human review.
    #
    # Flip to True only once reviewer reliability has been measured independently
    # (precision/recall against a human-labelled set), not because the audit "looks good".
    EXERCISE_AUDIT_AUTOREGENERATE: bool = False

    # ── LLM safety controls ──────────────────────────────────────────────────
    # Paid providers (OpenAI / OpenRouter) are IGNORED in production even when a key is
    # present, UNLESS this is explicitly True. Blast-radius guard: an accidental paid key
    # in a prod .env can never silently start spending. Non-production is unaffected, so
    # local bulk generation via OpenAI keeps working.
    ALLOW_PAID_PROVIDERS: bool = False
    # Kill switch. When True, every LLM feature degrades gracefully — Lucy returns a
    # maintenance message, generation is skipped and left re-runnable — instead of erroring.
    DISABLE_LLM: bool = False
    # Per-learner burst cap for Lucy (requests per minute). Complements LUCY_DAILY_TURN_LIMIT:
    # the daily cap alone does not stop a held Ctrl+Enter from draining a minute's quota. 0 disables.
    LUCY_PER_MINUTE_LIMIT: int = 10
    # Embeddings (for dataset grounding / RAG) — always via Hugging Face.
    EMBED_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    EMBED_DIM: int = 384
    MAX_INDEX_CHUNKS: int = 500   # cap chunks indexed per dataset (MVP)

    # ── Research-Augmented Generation ───────────────────────────────────────
    # ⚠️ THIS IS AN OPERATOR BREAK-GLASS SWITCH, NOT THE FEATURE'S ON-SWITCH.
    #
    # It can only ever force research OFF. `false` ⇒ research is unconditionally inactive and
    # nothing — no admin action, no database setting, no per-framework pack — can re-enable it.
    # `true` ⇒ the decision passes to the DB-backed admin setting
    # (`platform_settings.research_enabled`, toggled at Admin → Settings), which ships **false**.
    # So this defaulting to true does NOT turn research on: it makes the admin toggle capable of
    # taking effect. Same "config may narrow, never widen" rule as RESEARCH_ALLOWED_LICENSES.
    #
    # It used to default to false because it WAS the on-switch and the feature was unproven.
    # Leaving it false now would make the admin toggle inert with no error to read — which is
    # exactly how a switched-off feature came to be read as a broken one.
    #
    # Read ONLY by `services/research_control.py`. An AST guard test
    # (`test_research_control_single_reader.py`) fails the build if anything else reads it,
    # because it previously had five independent readers and the kill switch shipped broken.
    RESEARCH_ENABLED: bool = True
    # Provider selection. Three interfaces, not one: search quality on documentation
    # sites is the thing most likely to need retuning, extraction is comparatively
    # stable, and licence DETECTION varies per source type while licence POLICY (below)
    # does not. Bundling them would mean changing one forces revalidating the others.
    SEARCH_PROVIDER: str = "tavily"    # tavily | exa | brave
    FETCH_PROVIDER: str = "jina"       # jina | readability
    LICENSE_PROVIDER: str = "github"   # github (SPDX via the licenses API)
    TAVILY_API_KEY: str = ""
    JINA_API_KEY: str = ""
    # Used for authoritative SPDX detection via /repos/{owner}/{repo}/license. Inferring
    # a licence from extracted page text is precisely the "cannot positively identify"
    # case the gate treats as forbidden, so without this nearly every repo is rejected.
    GITHUB_TOKEN: str = ""
    # Every provider call is bounded. Without a timeout a hung fetch stalls a DBOS step
    # indefinitely, and the step is checkpointed — so the whole run parks, not just one
    # request.
    RESEARCH_HTTP_TIMEOUT_SECONDS: float = 20.0
    # Ceiling per pack, in the spirit of MAX_INDEX_CHUNKS. Production Postgres shares a
    # single 50 GiB root volume with no scheduled backups, so unbounded ingestion lands
    # on the same disk as the database.
    RESEARCH_MAX_CHUNKS_PER_PACK: int = 400
    # Optional NARROWING of licence policy. Blank (the default) means "use the registry
    # policy" — `services/source_registry.py` is the single home for which SPDX ids are
    # permitted, and this knob can only restrict that set further, never widen it.
    #
    # It defaults to blank rather than to a licence list on purpose. Listing the four
    # code licences here looked harmless and silently rejected every documentation
    # source: the effective set is config ∩ registry, so naming only MIT/Apache/BSD
    # dropped PSF-2.0 (docs.python.org), RFC (rfc-editor.org) and CC-BY-4.0
    # (learn.microsoft.com). The corpus would have come back nearly empty and looked
    # like "research doesn't help" rather than a misconfiguration.
    RESEARCH_ALLOWED_LICENSES: str = ""

    # Trash: soft-deleted Technology/Framework/ContentItem rows are recoverable
    # for this many days (checked at backend startup) before permanent purge.
    TRASH_RETENTION_DAYS: int = 30
    # Read notifications older than this are purged on boot (unread are never purged).
    NOTIFICATION_RETENTION_DAYS: int = 60

    # Code execution sandbox — "wandbox" (free public API, default) or "piston"
    # (self-hosted; the public emkc.org Piston went whitelist-only in Feb 2026).
    # To scale: run your own Piston and set CODE_RUNNER_PROVIDER=piston + its URL.
    CODE_RUNNER_PROVIDER: str = "wandbox"
    CODE_RUNNER_URL: str = "https://wandbox.org"
    CODE_RUNNER_TIMEOUT: int = 15   # seconds per execution request
    # Extra attempts when the sandbox's own container runtime fails (host overloaded).
    # Those failures return fast and are usually momentary, so a short retry absorbs
    # most of them before the learner ever sees an error.
    CODE_RUNNER_BUSY_RETRIES: int = 2

    # Optional: a content-pool directory to auto-import on startup (idempotent).
    # Leave empty to disable. Mount a pool + set this to seed an instance from files.
    # NB legacy format only (Markdown + quiz YAML, services/pool_service.import_pool) — NOT the
    # canonical JSON pool (schema v2) this repo's own content_pool/ uses. Preserved as-is by the
    # F3 pool-route deprecation; see docs/plans/f3-legacy-pool-routes-investigation.md §6.
    SEED_POOL_DIR: str = ""

    # CCSS (ADR 0016, Developer Contract §9): only AUTHORING environments may write the canonical
    # content_pool (DB -> pool via /sync/push). Default FALSE = consumer/production: push is rejected
    # server-side (403); only /sync/pull (Git -> DB) is allowed. Set true ONLY on the authoring machine.
    CONTENT_AUTHORING_ENV: bool = False

    # Admin bootstrap (an admin user is seeded on startup when both are set)
    ADMIN_EMAIL: str = ""
    ADMIN_PASSWORD: str = ""
    ADMIN_FULL_NAME: str = "Platform Admin"

    # Send real email? Blank = only in production, so a local copy of the SMTP settings
    # never mails anyone. Set true to test real sending locally, false to stop it anywhere.
    EMAIL_ENABLED: bool | None = None
    # Outbound email (verification links). Without SMTP_HOST set, emails are
    # not sent — the link is logged instead (same dev-fallback pattern as the
    # LLM providers above).
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = "no-reply@praxis924.local"
    SMTP_USE_TLS: bool = True
    # fix-first-learner-onboarding D12 (audit F12): in production, refuse to start without
    # SMTP_HOST. Without it no verification or reset mail is ever sent, and with
    # REQUIRE_VERIFIED_EMAIL_FOR_LOGIN on, nobody new can sign in. Set false only for a
    # deliberate mail-less production; startup then logs a warning instead.
    REQUIRE_SMTP_IN_PRODUCTION: bool = True
    # Base URL used to build links inside emails (e.g. email verification).
    FRONTEND_URL: str = "http://localhost:3000"

    # Profile photo uploads — local disk, served at /uploads/*.
    UPLOAD_DIR: str = "uploads"
    MAX_AVATAR_BYTES: int = 2 * 1024 * 1024  # 2 MB

    # Web Push (VAPID). Without VAPID_PRIVATE_KEY set, push delivery is a no-op
    # (logged, not sent) — same dev-fallback pattern as SMTP/LLM providers above.
    # Generate a keypair with: `vapid --gen` (py-vapid) or the `web-push` CLI.
    VAPID_PUBLIC_KEY: str = ""
    VAPID_PRIVATE_KEY: str = ""
    VAPID_SUBJECT: str = "mailto:jayantsingh924@gmail.com"

    # ── Payments (Razorpay Standard Checkout — SPIKE, test-mode only) ─────────
    # An isolated proof-of-concept for the Razorpay order + signature-verify
    # plumbing (docs/plans/razorpay-standard-checkout-spike.md). It is deliberately
    # NOT a product feature: it grants no entitlement and gates no content. Two
    # guardrails make it safe to carry in the tree before beta:
    #   1. It is INERT unless BOTH keys are set (dev-fallback pattern, like SMTP/LLM).
    #   2. It is FORCED OFF in production (see `payments_spike_enabled`), so a stray
    #      key in a prod .env can never expose a live pay button before Gate 3
    #      (observability + backups) is closed.
    # Use TEST keys only (rzp_test_...). KEY_SECRET must NEVER reach the frontend —
    # only the create-order and verify-signature calls run server-side with it.
    RAZORPAY_KEY_ID: str = ""
    RAZORPAY_KEY_SECRET: str = ""

    # ── Subscriptions (Razorpay recurring — Phase 3, ships DISABLED) ──────────
    # The recurring product on top of the checkout spike. Two Plans are created in
    # the Razorpay dashboard and referenced here by id; the webhook secret verifies
    # inbound Razorpay events. Trials are app-side (no card): a new learner gets
    # SUBSCRIPTION_TRIAL_DAYS of access without any Razorpay subscription.
    #
    # SUBSCRIPTION_ENFORCED gates the whole thing and defaults OFF: with it off no
    # learner is ever blocked and the platform behaves exactly as today. This is a
    # Phase-3 feature (project-plan §7) that must stay disabled in production until
    # the security/hardening gate (observability + verified backups) is closed and
    # live-mode keys + pricing are a separate, deliberate decision.
    #
    # SUBSCRIPTION_ALLOW_PRODUCTION is the DELIBERATE go-live switch. Availability
    # (`subscription_billing_enabled`) is force-OFF in production by default so a
    # stray live key can never start charging before we mean it. Setting this true in
    # the prod .env is the explicit, reviewed act of turning billing on in production;
    # it does NOT by itself block anyone (that is still SUBSCRIPTION_ENFORCED) — it
    # only lifts the "never in prod" guard on the paid surface. Keep the two separate:
    # one makes the paid surface reachable, the other enforces the paywall.
    RAZORPAY_PLAN_ID_MONTHLY: str = ""
    RAZORPAY_PLAN_ID_YEARLY: str = ""
    RAZORPAY_WEBHOOK_SECRET: str = ""
    SUBSCRIPTION_TRIAL_DAYS: int = 7
    SUBSCRIPTION_ENFORCED: bool = False
    SUBSCRIPTION_ALLOW_PRODUCTION: bool = False
    # Display-only price strings for the billing UI (the real amount lives in the
    # Razorpay Plan). Purely cosmetic — never used to charge; Razorpay Checkout shows
    # the authoritative amount. Blank hides the price line.
    SUBSCRIPTION_PRICE_MONTHLY_DISPLAY: str = ""
    SUBSCRIPTION_PRICE_YEARLY_DISPLAY: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )

    @property
    def is_production(self) -> bool:
        return self.ENV.lower() in {"production", "prod"}

    @field_validator("EMAIL_ENABLED", mode="before")
    @classmethod
    def _blank_email_enabled(cls, value):
        """docker-compose passes an unset variable as an empty string."""
        return None if isinstance(value, str) and not value.strip() else value

    @property
    def can_send_email(self) -> bool:
        """True when mail is really delivered; otherwise `send_email` only logs it."""
        allowed = self.is_production if self.EMAIL_ENABLED is None else self.EMAIL_ENABLED
        return allowed and bool(self.SMTP_HOST.strip())

    @property
    def payments_spike_enabled(self) -> bool:
        """The Razorpay spike serves only when configured AND outside production.
        Keying availability on both means the endpoints are 503-inert in every
        environment that hasn't opted in, and can never be enabled in prod by an
        accidental key — the guardrail from the spike plan lives here, not in a
        flag someone has to remember to flip off."""
        return bool(self.RAZORPAY_KEY_ID and self.RAZORPAY_KEY_SECRET) and not self.is_production

    @property
    def langfuse_enabled(self) -> bool:
        return bool(self.LANGFUSE_PUBLIC_KEY and self.LANGFUSE_SECRET_KEY)

    @property
    def langfuse_capture_learner_content(self) -> bool:
        """Raw learner text in traces is a local-debugging aid only: forced off in
        production, so a stray flag in a prod .env cannot start copying learner
        conversations into a store that GDPR export/delete does not reach."""
        return self.LANGFUSE_CAPTURE_LEARNER_CONTENT and not self.is_production

    @property
    def subscription_billing_enabled(self) -> bool:
        """Recurring subscriptions serve only when fully configured, and in
        production ONLY when SUBSCRIPTION_ALLOW_PRODUCTION is explicitly set. Keys +
        plan-ids + webhook secret must all be present; the prod opt-in is the
        deliberate go-live switch so an accidental prod config can't start charging
        before we mean it. Note this is availability of the PAID surface — the access
        GATE is governed separately by SUBSCRIPTION_ENFORCED so it can be toggled
        without touching Razorpay."""
        return (
            bool(self.RAZORPAY_KEY_ID and self.RAZORPAY_KEY_SECRET)
            and bool(self.RAZORPAY_PLAN_ID_MONTHLY and self.RAZORPAY_PLAN_ID_YEARLY)
            and bool(self.RAZORPAY_WEBHOOK_SECRET)
            and (not self.is_production or self.SUBSCRIPTION_ALLOW_PRODUCTION)
        )

    @model_validator(mode="after")
    def _enforce_production_safety(self) -> "Settings":
        """Refuse to boot with insecure defaults in production."""
        # In EVERY environment: docker-compose passes `SECRET_KEY=${SECRET_KEY}`, so an
        # unset host variable arrives as an empty string and overrides the default —
        # signing every token with "" is never what anyone meant.
        if not self.SECRET_KEY.strip():
            raise ValueError(
                "SECRET_KEY is empty. Set it in .env — generate one with "
                "`python -c \"import secrets; print(secrets.token_urlsafe(48))\"`."
            )
        if self.is_production:
            if self.SECRET_KEY.strip() in _PUBLISHED_SECRET_KEYS or len(self.SECRET_KEY) < 32:
                raise ValueError(
                    "SECRET_KEY must be set to a strong, unique value (>=32 chars, not a "
                    "placeholder published in this repo) when ENV=production. Generate one with "
                    "`python -c \"import secrets; print(secrets.token_urlsafe(48))\"`."
                )
            # Not a ValueError: an unreachable /docs is never worth failing a
            # deploy over. Forced rather than merely defaulted, so setting
            # ENABLE_API_DOCS=true in a prod .env cannot quietly re-expose it.
            self.ENABLE_API_DOCS = False
        return self

settings = Settings()
