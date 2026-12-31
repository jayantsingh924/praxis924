# Praxis924 — canonical shared LLMService; provider API access stays in this module.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

import hashlib
import logging
from contextvars import ContextVar
import time
from datetime import datetime, timezone
import urllib.request
import urllib.error
import json
import re
import redis
from app.core.config import settings
from app.core.markdown_fences import unwrap
from app.integrations.observability import tracing
from app.domains.curriculum.models.content import DOMAIN_KINDS, DifficultyLevel, LearningPathType, LearningLevel
from app.domains.curriculum.services.curriculum_validators import validate_plan
from app.domains.curriculum.prompts import ANGLE_INSTRUCTIONS

logger = logging.getLogger("Praxis924.LLM")


def _prompt(name: str):
    """A generation prompt from the installed engine (see app/engine). Looked up per call,
    so swapping ENGINE_PROVIDER or patching the engine in tests takes effect."""
    from app.engine import get_engine

    return get_engine().prompts.get(name)


_MAX_RETRIES = 2
# Per-attempt socket timeout for sync chat calls. Kept short so a hung/overloaded
# provider fails over quickly instead of eating the whole request's time budget
# (nginx's proxy_read_timeout is the hard ceiling for the full _chat() failover chain).
_REQUEST_TIMEOUT = 90
# Client errors that won't resolve by retrying (auth, billing, missing model).
_NON_RETRYABLE_STATUS = {400, 401, 402, 403, 404}

# Token usage of the provider response that just answered, for the Langfuse
# generation (model + tokens = automatic cost). A ContextVar, not an attribute:
# the singleton serves concurrent requests on many threads.
_last_usage: ContextVar = ContextVar("praxis924_llm_last_usage", default=None)
_last_model: ContextVar = ContextVar("praxis924_llm_last_model", default=None)


def last_model() -> str | None:
    """The model behind this thread's last successful `_chat` call, after any failover."""
    return _last_model.get()


def _usage_details(usage) -> dict:
    """OpenAI-shaped usage ({prompt_tokens, completion_tokens}) -> Langfuse usage_details."""
    if not isinstance(usage, dict):
        return {}
    details = {"input": usage.get("prompt_tokens"), "output": usage.get("completion_tokens")}
    return {k: int(v) for k, v in details.items() if isinstance(v, (int, float))}


def _prompt_trace(messages: list, feature: str):
    """Trace metadata for one LLM call, plus the Langfuse prompt client to link the
    generation to (None when the code text was used or no prompt matched). Matching
    runs only when tracing is on, so it costs nothing otherwise."""
    meta = {"feature": feature}
    if tracing.get_client() is None:
        return meta, None
    from app.core.prompt_registry import find_prompt

    link = find_prompt(messages)
    if link is None:
        return meta, None
    meta["prompt_name"] = link.name
    meta["prompt_version"] = link.version
    return meta, link.langfuse_prompt


def _note_usage(usage) -> None:
    """Record the usage of a non-streamed response for the current _chat attempt."""
    details = _usage_details(usage)
    if details:
        _last_usage.set(details)


def _strip_echoed_context_header(text: str) -> str:
    """Defensive post-processing for translate_section: on rare occasions the
    model echoes the prompt's context lines ("# Lesson: ...", "## Topic: ...",
    "### Section: ...") as literal leading headers instead of treating them as
    metadata (observed on ~2/23 real generations during the Python-curriculum
    bulk rollout — the instruction-only fix in the system prompt reduces but
    doesn't guarantee this never happens again, so this strip runs regardless).
    Only strips a LEADING run of these exact three prefixes (+ blank lines
    between them) — never touches genuine content, including a legitimate
    English `#`/`##` heading that happens to start a section."""
    lines = text.split("\n")
    cut = 0
    for i, line in enumerate(lines):
        if line.startswith("# Lesson:") or line.startswith("## Topic:") or line.startswith("### Section:"):
            cut = i + 1
        elif line.strip() == "" and cut > 0:
            cut = i + 1
        else:
            break
    return "\n".join(lines[cut:]).lstrip("\n") if cut else text


class LLMService:
    """All text-generation operations run against the Hugging Face Inference Providers
    router (https://router.huggingface.co/v1/chat/completions), which is OpenAI-compatible.
    A single HF_TOKEN powers every LLM call; methods degrade to deterministic fallbacks
    when no token is configured."""

    # How long to skip a provider after it reports a failure that won't clear on
    # the next request (quota exhaustion, overloaded free-tier capacity). Keeps
    # _chat() from re-paying a slow timeout (esp. NVIDIA's ~90s x2 retries) on
    # every single call while a provider is known to be down.
    _DEFAULT_COOLDOWN = {"openai": 60, "openrouter": 120, "groq": 300, "nvidia": 120, "gemini": 60}
    # Providers that cost real money — refused in production unless ALLOW_PAID_PROVIDERS.
    _PAID_PROVIDERS = {"openai", "openrouter"}
    _MAX_COOLDOWN = 900

    # Cache identical completions (same messages/temperature/max_tokens) in Redis so
    # a retried/regenerated call with unchanged input never re-spends provider tokens.
    # Purely an optimization: any Redis failure is caught and logged, never raised —
    # a cache outage degrades to "always call the provider", not a broken request.
    _CACHE_TTL_SECONDS = 3600
    _CACHE_PREFIX = "llm_cache:v1:"

    def __init__(self):
        self.hf_token = settings.HF_TOKEN
        self.gemini_key = settings.GEMINI_API_KEY
        self.groq_key = settings.GROQ_API_KEY
        self.nvidia_key = settings.NVIDIA_API_KEY
        self.openai_key = settings.OPENAI_API_KEY
        self.or_key = settings.OR_API_KEY
        self.gemini = None
        self.provider = None
        self._cooldown_until: dict = {}  # provider name -> time.time() to resume trying it
        self._redis = None
        try:
            self._redis = redis.from_url(settings.REDIS_URL, socket_connect_timeout=2, socket_timeout=2)
            self._redis.ping()
        except Exception as e:
            logger.warning("Redis unavailable (%s) — LLM response caching disabled.", e)
            self._redis = None

        # Per-provider models — kept separate so runtime failover never sends one
        # provider's model name to another.
        self.openai_model = settings.OPENAI_MODEL or "gpt-4o-mini"
        self.or_model = settings.OR_MODEL or "meta-llama/llama-3.3-70b-instruct"
        self.nvidia_model = settings.NVIDIA_MODEL or "meta/llama-3.1-8b-instruct"
        self.groq_model = settings.GROQ_MODEL or "llama-3.3-70b-versatile"
        self.gemini_model = settings.GEMINI_MODEL or "gemini-2.0-flash"
        self.hf_model = settings.HF_MODEL or "Qwen/Qwen2.5-72B-Instruct"

        # Blast-radius guard: paid providers are refused in production unless explicitly
        # allowed, EVEN when a key is present. An accidental paid key in a prod .env can
        # never silently start spending. Non-production is unaffected.
        self._paid_ok = not (settings.is_production and not settings.ALLOW_PAID_PROVIDERS)
        if not self._paid_ok and (self.openai_key or self.or_key):
            logger.warning(
                "PAID LLM provider key present but BLOCKED (ENV=production, "
                "ALLOW_PAID_PROVIDERS=false). Set ALLOW_PAID_PROVIDERS=true to enable it."
            )

        # Provider priority: OpenAI -> OpenRouter -> Groq -> NVIDIA -> Gemini -> Hugging Face.
        # (HF stays available for embeddings regardless.)
        # OpenRouter is first when configured: every provider below it is a single vendor's
        # free tier, and they exhaust independently but simultaneously under generation load
        # (2026-07-22: Groq hit its 100K daily token cap, Gemini's key was invalid and HF's
        # monthly credits were spent — the whole chain was down at once). OpenRouter does not
        # share a quota with any of them, so it turns that class of total outage into failover.
        # NVIDIA NIM's free-tier endpoint has been hitting frequent read-timeouts and
        # "Worker local total request limit reached" 503s during lesson generation, so it
        # is kept as a failover provider rather than primary — Groq has been reliable.
        if self.openai_key and self._paid_ok:
            self.provider = "openai"
            self.model_name = self.openai_model
            logger.info("Using OpenAI for LLM generation (model=%s).", self.model_name)
        elif self.or_key and self._paid_ok:
            self.provider = "openrouter"
            self.model_name = self.or_model
            logger.info("Using OpenRouter for LLM generation (model=%s).", self.model_name)
        elif self.groq_key:
            self.provider = "groq"
            self.model_name = settings.GROQ_MODEL or "llama-3.3-70b-versatile"
            logger.info("Using Groq for LLM generation (model=%s).", self.model_name)
        elif self.nvidia_key:
            self.provider = "nvidia"
            self.model_name = self.nvidia_model
            logger.info("Using NVIDIA NIM for LLM generation (model=%s).", self.model_name)
        elif self.gemini_key:
            try:
                from google import genai
                self.gemini = genai.Client(api_key=self.gemini_key)
                self.provider = "gemini"
                self.model_name = settings.GEMINI_MODEL or "gemini-2.0-flash"
                logger.info("Using Google Gemini for LLM generation (model=%s).", self.model_name)
            except Exception as e:
                logger.error("Failed to initialise Gemini client (%s); falling back to Hugging Face.", e)
                self.gemini = None

        if self.provider is None:
            self.model_name = settings.HF_MODEL or "Qwen/Qwen2.5-72B-Instruct"
            if self.hf_token:
                self.provider = "hf"
                logger.info("Using Hugging Face Inference Providers for LLM operations (model=%s).", self.model_name)
            else:
                logger.warning("No LLM provider configured. LLM service will operate in development fallback mode.")

    @property
    def available(self) -> bool:
        if settings.DISABLE_LLM:
            return False  # kill switch — every feature degrades to its graceful fallback
        keys = [self.nvidia_key, self.groq_key, self.gemini_key, self.hf_token]
        if self._paid_ok:  # paid keys only count toward availability when they're allowed
            keys += [self.openai_key, self.or_key]
        return bool(any(keys))

    def _gemini_client(self):
        """Lazily initialise the Gemini client — also needed when Gemini is the
        failover (not the primary) provider."""
        if self.gemini is None and self.gemini_key:
            try:
                from google import genai
                self.gemini = genai.Client(api_key=self.gemini_key)
            except Exception as e:
                logger.error("Failed to initialise Gemini client: %s", e)
                self.gemini_key = ""  # don't re-attempt on every call
        return self.gemini

    def _cache_key(self, messages: list, temperature: float, max_tokens: int) -> str:
        raw = json.dumps({"m": messages, "t": temperature, "mt": max_tokens}, sort_keys=True)
        return self._CACHE_PREFIX + hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def _get_cached(self, key: str) -> str | None:
        if not self._redis:
            return None
        try:
            cached = self._redis.get(key)
            return cached.decode("utf-8") if cached else None
        except Exception as e:
            logger.warning("Redis GET failed (%s) — proceeding without cache.", e)
            return None

    def _set_cached(self, key: str, value: str) -> None:
        if not self._redis or not value:
            return
        try:
            self._redis.set(key, value.encode("utf-8"), ex=self._CACHE_TTL_SECONDS)
        except Exception as e:
            logger.warning("Redis SET failed (%s) — response not cached.", e)

    def _in_cooldown(self, name: str) -> bool:
        return time.time() < self._cooldown_until.get(name, 0)

    def _set_cooldown(self, name: str, seconds: float | None = None):
        """Mark a provider as known-down so _chat() skips it (instead of paying its
        full retry/timeout cost again) until the cooldown expires."""
        seconds = min(seconds or self._DEFAULT_COOLDOWN.get(name, 60), self._MAX_COOLDOWN)
        self._cooldown_until[name] = time.time() + seconds
        logger.info("LLM provider '%s' in cooldown for %.0fs.", name, seconds)

    @staticmethod
    def _parse_wait_seconds(detail: str) -> float | None:
        """Best-effort extraction of a provider-suggested wait time from an error
        body, e.g. Groq's "Please try again in 11m23.424s" or Gemini's
        "'retryDelay': '30s'". Returns None if nothing parseable is found."""
        m = re.search(r"try again in (?:(\d+)m)?([\d.]+)s", detail)
        if m:
            minutes = float(m.group(1)) if m.group(1) else 0.0
            return minutes * 60 + float(m.group(2))
        m = re.search(r"retryDelay['\"]?\s*:\s*['\"](\d+(?:\.\d+)?)s", detail)
        if m:
            return float(m.group(1))
        return None

    def _query_huggingface(self, messages: list, *, temperature: float = 0.7, max_tokens: int = 2048):
        """Call the Hugging Face router (OpenAI-compatible chat completions).
        Retries transient failures (flaky DNS / model warm-up) with backoff.
        Returns the assistant text, or None on persistent failure."""
        if not self.hf_token:
            return None
        url = "https://router.huggingface.co/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.hf_token}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.hf_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        body = json.dumps(payload).encode("utf-8")

        for attempt in range(1, _MAX_RETRIES + 1):
            req = urllib.request.Request(url, data=body, headers=headers, method="POST")
            try:
                with urllib.request.urlopen(req, timeout=_REQUEST_TIMEOUT) as response:
                    res_data = json.loads(response.read().decode("utf-8"))
                    _note_usage(res_data.get("usage"))
                    return res_data["choices"][0]["message"]["content"]
            except urllib.error.HTTPError as e:
                if e.code in _NON_RETRYABLE_STATUS:
                    detail = ""
                    try:
                        detail = e.read().decode("utf-8")[:300]
                    except Exception:
                        pass
                    if e.code == 402:
                        logger.error(
                            "Hugging Face quota exhausted (HTTP 402 Payment Required) for model %s. "
                            "Add credits/upgrade the HF plan or switch HF_MODEL to a free model. %s",
                            self.hf_model, detail,
                        )
                    else:
                        logger.error("Hugging Face request rejected (HTTP %s): %s", e.code, detail)
                    return None  # not transient — don't waste retries
                if attempt == _MAX_RETRIES:
                    logger.error("Hugging Face Inference error after %s attempts: HTTP %s", attempt, e.code)
                    return None
                wait = 2 ** (attempt - 1)
                logger.warning("HF chat attempt %s failed (HTTP %s); retrying in %ss", attempt, e.code, wait)
                time.sleep(wait)
            except Exception as e:
                if attempt == _MAX_RETRIES:
                    logger.error("Hugging Face Inference error after %s attempts: %s", attempt, e)
                    return None
                wait = 2 ** (attempt - 1)
                logger.warning("HF chat attempt %s failed (%s); retrying in %ss", attempt, e, wait)
                time.sleep(wait)
        return None

    def _query_openai(self, messages: list, *, temperature: float = 0.7, max_tokens: int = 2048,
                      model: str | None = None):
        """Call OpenAI (chat completions). Retries transient failures with backoff.
        Returns the assistant text, or None.

        429 here can be either a rate limit OR an exhausted spend cap; both live in
        `_NON_RETRYABLE_STATUS`-adjacent handling — a 429 is retried a few times then
        cooled down, so a depleted $5 cap fails over to the free chain rather than
        stalling every request on a balance that will not change mid-run."""
        if not self.openai_key:
            return None
        url = "https://api.openai.com/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.openai_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": model or self.openai_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        body = json.dumps(payload).encode("utf-8")

        for attempt in range(1, _MAX_RETRIES + 1):
            req = urllib.request.Request(url, data=body, headers=headers, method="POST")
            try:
                with urllib.request.urlopen(req, timeout=_REQUEST_TIMEOUT) as response:
                    res_data = json.loads(response.read().decode("utf-8"))
                    if not res_data.get("choices"):
                        logger.error("OpenAI returned no choices: %s", str(res_data.get("error"))[:300])
                        self._set_cooldown("openai")
                        return None
                    _note_usage(res_data.get("usage"))
                    return res_data["choices"][0]["message"]["content"]
            except urllib.error.HTTPError as e:
                detail = ""
                try:
                    detail = e.read().decode("utf-8")[:300]
                except Exception:
                    pass
                if e.code in _NON_RETRYABLE_STATUS:
                    logger.error("OpenAI request rejected (HTTP %s): %s", e.code, detail)
                    self._set_cooldown("openai")
                    return None  # auth/billing/model — won't fix on retry
                if attempt == _MAX_RETRIES:
                    logger.error("OpenAI error after %s attempts: HTTP %s %s", attempt, e.code, detail)
                    self._set_cooldown("openai")
                    return None
                wait = 2 ** (attempt - 1)
                logger.warning("OpenAI attempt %s failed (HTTP %s); retrying in %ss", attempt, e.code, wait)
                time.sleep(wait)
            except Exception as e:
                if attempt == _MAX_RETRIES:
                    logger.error("OpenAI error after %s attempts: %s", attempt, e)
                    self._set_cooldown("openai")
                    return None
                wait = 2 ** (attempt - 1)
                logger.warning("OpenAI attempt %s failed (%s); retrying in %ss", attempt, e, wait)
                time.sleep(wait)
        return None

    def _query_openrouter(self, messages: list, *, temperature: float = 0.7, max_tokens: int = 2048):
        """Call OpenRouter (OpenAI-compatible chat completions). Retries transient
        failures with backoff. Returns the assistant text, or None.

        OpenRouter returns 402 when the account is out of credit. That is in
        `_NON_RETRYABLE_STATUS`, so it returns immediately and `_chat` moves down the
        chain rather than spending three slow retries on a balance that cannot change
        mid-request."""
        if not self.or_key:
            return None
        url = "https://openrouter.ai/api/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.or_key}",
            "Content-Type": "application/json",
            # Optional per OpenRouter's docs, but they attribute usage in the dashboard —
            # without them this traffic is indistinguishable from any other script's.
            "HTTP-Referer": "https://praxis924.com",
            "X-Title": "Praxis924",
        }
        payload = {
            "model": self.or_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        body = json.dumps(payload).encode("utf-8")

        for attempt in range(1, _MAX_RETRIES + 1):
            req = urllib.request.Request(url, data=body, headers=headers, method="POST")
            try:
                with urllib.request.urlopen(req, timeout=_REQUEST_TIMEOUT) as response:
                    res_data = json.loads(response.read().decode("utf-8"))
                    # OpenRouter reports upstream provider failures as a 200 carrying an
                    # `error` object and no `choices`. Indexing straight into choices[0]
                    # would raise here and be swallowed as a generic retry, hiding the
                    # actual reason (model down, no credit, bad model slug).
                    if not res_data.get("choices"):
                        logger.error("OpenRouter returned no choices: %s", str(res_data.get("error"))[:300])
                        self._set_cooldown("openrouter")
                        return None
                    _note_usage(res_data.get("usage"))
                    return res_data["choices"][0]["message"]["content"]
            except urllib.error.HTTPError as e:
                detail = ""
                try:
                    detail = e.read().decode("utf-8")[:300]
                except Exception:
                    pass
                if e.code in _NON_RETRYABLE_STATUS:
                    logger.error("OpenRouter request rejected (HTTP %s): %s", e.code, detail)
                    self._set_cooldown("openrouter")
                    return None  # auth/billing/model — won't fix on retry
                if attempt == _MAX_RETRIES:
                    logger.error("OpenRouter error after %s attempts: HTTP %s %s", attempt, e.code, detail)
                    self._set_cooldown("openrouter")
                    return None
                wait = 2 ** (attempt - 1)
                logger.warning("OpenRouter attempt %s failed (HTTP %s); retrying in %ss", attempt, e.code, wait)
                time.sleep(wait)
            except Exception as e:
                if attempt == _MAX_RETRIES:
                    logger.error("OpenRouter error after %s attempts: %s", attempt, e)
                    self._set_cooldown("openrouter")
                    return None
                wait = 2 ** (attempt - 1)
                logger.warning("OpenRouter attempt %s failed (%s); retrying in %ss", attempt, e, wait)
                time.sleep(wait)
        return None

    def _query_nvidia(self, messages: list, *, temperature: float = 0.7, max_tokens: int = 2048):
        """Call NVIDIA NIM (OpenAI-compatible chat completions). Retries transient
        failures (incl. 429 rate limits) with backoff. Returns the assistant text, or None."""
        if not self.nvidia_key:
            return None
        url = "https://integrate.api.nvidia.com/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.nvidia_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.nvidia_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        body = json.dumps(payload).encode("utf-8")

        for attempt in range(1, _MAX_RETRIES + 1):
            req = urllib.request.Request(url, data=body, headers=headers, method="POST")
            try:
                with urllib.request.urlopen(req, timeout=_REQUEST_TIMEOUT) as response:
                    res_data = json.loads(response.read().decode("utf-8"))
                    _note_usage(res_data.get("usage"))
                    return res_data["choices"][0]["message"]["content"]
            except urllib.error.HTTPError as e:
                detail = ""
                try:
                    detail = e.read().decode("utf-8")[:300]
                except Exception:
                    pass
                if e.code in _NON_RETRYABLE_STATUS:
                    logger.error("NVIDIA NIM request rejected (HTTP %s): %s", e.code, detail)
                    return None  # auth/billing/model — won't fix on retry
                if attempt == _MAX_RETRIES:
                    logger.error("NVIDIA NIM error after %s attempts: HTTP %s %s", attempt, e.code, detail)
                    self._set_cooldown("nvidia")
                    return None
                wait = 2 ** (attempt - 1)
                logger.warning("NVIDIA NIM attempt %s failed (HTTP %s); retrying in %ss", attempt, e.code, wait)
                time.sleep(wait)
            except Exception as e:
                if attempt == _MAX_RETRIES:
                    logger.error("NVIDIA NIM error after %s attempts: %s", attempt, e)
                    self._set_cooldown("nvidia")
                    return None
                wait = 2 ** (attempt - 1)
                logger.warning("NVIDIA NIM attempt %s failed (%s); retrying in %ss", attempt, e, wait)
                time.sleep(wait)
        return None

    def _query_groq(self, messages: list, *, temperature: float = 0.7, max_tokens: int = 2048):
        """Call Groq (OpenAI-compatible chat completions). Retries transient failures
        (incl. 429 rate limits) with backoff. Returns the assistant text, or None."""
        if not self.groq_key:
            return None
        url = "https://api.groq.com/openai/v1/chat/completions"
        # Groq sits behind Cloudflare, which blocks the default urllib User-Agent
        # (HTTP 403, Cloudflare error 1010). Send a normal UA to pass the bot filter.
        headers = {
            "Authorization": f"Bearer {self.groq_key}",
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0 (compatible; Praxis924/1.0; +https://praxis924.local)",
            "Accept": "application/json",
        }
        payload = {
            "model": self.groq_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        body = json.dumps(payload).encode("utf-8")
        # Allow extra attempts for 429 (free-tier tokens-per-minute) since the limit
        # resets on a short window and Groq tells us exactly how long to wait.
        max_attempts = _MAX_RETRIES + 4
        for attempt in range(1, max_attempts + 1):
            req = urllib.request.Request(url, data=body, headers=headers, method="POST")
            try:
                with urllib.request.urlopen(req, timeout=_REQUEST_TIMEOUT) as response:
                    res_data = json.loads(response.read().decode("utf-8"))
                    _note_usage(res_data.get("usage"))
                    return res_data["choices"][0]["message"]["content"]
            except urllib.error.HTTPError as e:
                detail = ""
                try:
                    detail = e.read().decode("utf-8")[:300]
                except Exception:
                    pass
                if e.code == 429:
                    # A daily-quota (TPD) exhaustion won't clear for hours — bail out
                    # immediately so _chat can fail over to the next provider.
                    if "per day" in detail or "TPD" in detail:
                        logger.error("Groq daily token quota exhausted; failing over. %s", detail)
                        self._set_cooldown("groq", self._parse_wait_seconds(detail))
                        return None
                    if attempt == max_attempts:
                        logger.error("Groq rate limit not cleared after %s attempts: %s", attempt, detail)
                        return None
                    # Honour the server's suggested wait (Retry-After header or "try again in Xs").
                    wait = None
                    try:
                        ra = e.headers.get("retry-after") if e.headers else None
                        if ra:
                            wait = float(ra)
                    except Exception:
                        wait = None
                    if wait is None:
                        m = re.search(r"try again in ([\d.]+)s", detail)
                        wait = float(m.group(1)) if m else 2 ** (attempt - 1)
                    wait = min(wait + 0.5, 30)
                    logger.warning("Groq rate-limited (429); waiting %.1fs (attempt %s)", wait, attempt)
                    time.sleep(wait)
                    continue
                if e.code in _NON_RETRYABLE_STATUS:
                    logger.error("Groq request rejected (HTTP %s): %s", e.code, detail)
                    return None  # auth/billing/model — won't fix on retry
                if attempt == max_attempts:
                    logger.error("Groq error after %s attempts: HTTP %s %s", attempt, e.code, detail)
                    return None
                wait = 2 ** (attempt - 1)
                logger.warning("Groq attempt %s failed (HTTP %s); retrying in %ss", attempt, e.code, wait)
                time.sleep(wait)
            except Exception as e:
                if attempt == max_attempts:
                    logger.error("Groq error after %s attempts: %s", attempt, e)
                    return None
                wait = 2 ** (attempt - 1)
                logger.warning("Groq attempt %s failed (%s); retrying in %ss", attempt, e, wait)
                time.sleep(wait)
        return None

    def _query_gemini(self, messages: list, *, temperature: float = 0.7, max_tokens: int = 2048):
        """Call Google Gemini with OpenAI-style messages. Returns text or None."""
        if not self._gemini_client():
            return None
        from google.genai import types
        system = None
        contents = []
        for m in messages:
            if m["role"] == "system":
                system = m["content"]
            else:
                role = "user" if m["role"] == "user" else "model"
                contents.append(types.Content(role=role, parts=[types.Part.from_text(text=m["content"])]))
        try:
            cfg = types.GenerateContentConfig(
                system_instruction=system, temperature=temperature, max_output_tokens=max_tokens,
            )
            resp = self.gemini.models.generate_content(model=self.gemini_model, contents=contents, config=cfg)
            um = getattr(resp, "usage_metadata", None)
            if um is not None:
                _note_usage({"prompt_tokens": getattr(um, "prompt_token_count", None),
                             "completion_tokens": getattr(um, "candidates_token_count", None)})
            return resp.text
        except Exception as e:
            logger.error("Gemini generation error: %s", e)
            if "RESOURCE_EXHAUSTED" in str(e) or "429" in str(e):
                self._set_cooldown("gemini", self._parse_wait_seconds(str(e)))
            return None

    def _chat(self, messages: list, *, temperature: float = 0.7, max_tokens: int = 2048, use_cache: bool = True,
              feature: str = "chat", prompt_version: str | None = None,
              only_openai_model: str | None = None):
        """Route a chat completion to the active provider, then fail over down the
        priority chain (Groq -> NVIDIA -> Gemini -> HF) when it produces nothing —
        e.g. a quota-exhausted primary no longer takes the whole platform down.

        Providers that recently failed with a known-won't-clear-soon error (daily
        quota exhaustion, overloaded free-tier capacity) are skipped rather than
        re-tried — HF has no cooldown (no daily quota, always tried last) so the
        chain never goes fully empty.

        `use_cache=False` for calls that deliberately want VARIETY, not idempotent
        reuse: exercise generation asks several slots the same prompt on purpose (via
        round-robin objectives), so caching would hand every slot the same question —
        and a cached empty/invalid item would defeat the per-slot retry. The cache is
        right for section (re)generation; wrong for exercises.

        `only_openai_model` answers with exactly that OpenAI model or not at all: no
        failover and no cache. For text that was reviewed on one model, where another
        model's answer is worse than none. A blocked paid provider stays blocked.

        Tracing: each provider ATTEMPT is its own Langfuse generation named after
        `feature` (stable, so evaluators/dashboards can target it), with the model,
        tokens and a WARNING level when it produced nothing — the failover chain is
        visible in the trace instead of buried in log lines."""
        models = {
            "openai": self.openai_model, "openrouter": self.or_model, "groq": self.groq_model,
            "nvidia": self.nvidia_model, "gemini": self.gemini_model, "hf": self.hf_model,
        }
        if only_openai_model:
            models["openai"] = only_openai_model
            use_cache = False
        start = time.monotonic()
        model_parameters = {"temperature": temperature, "max_tokens": max_tokens}
        trace_meta, prompt_link = _prompt_trace(messages, feature)
        if prompt_version:
            trace_meta["prompt_version"] = str(prompt_version)

        def _obs(provider, status, out, cache_hit):
            # One lightweight structured line per LLM request — feature/provider/model/
            # latency/cache_hit/status. Logs, not a dashboard; invaluable when debugging
            # where tokens and latency actually go once traffic grows.
            logger.info(
                "llm_call feature=%s provider=%s model=%s cache_hit=%s latency_ms=%d out_chars=%d status=%s",
                feature, provider or "-", models.get(provider, self.model_name),
                cache_hit, int((time.monotonic() - start) * 1000), len(out) if out else 0, status,
            )

        if settings.DISABLE_LLM:
            _obs(None, "disabled", None, False)
            return None

        queries = {
            "openai": self._query_openai,
            "openrouter": self._query_openrouter,
            "nvidia": self._query_nvidia,
            "groq": self._query_groq,
            "gemini": self._query_gemini,
            "hf": self._query_huggingface,
        }
        if self.provider not in queries:
            _obs(self.provider, "no_provider", None, False)
            return None

        cache_key = self._cache_key(messages, temperature, max_tokens) if use_cache else None
        if cache_key is not None:
            cached = self._get_cached(cache_key)
            if cached:
                _obs(self.provider, "cache_hit", cached, True)
                # A span, not a generation: no model ran, so it must not count as
                # a model call or carry cost.
                tracing.start_child(
                    feature, input=messages, metadata={**trace_meta, "cache_hit": True},
                ).end(output=cached)
                return cached

        full_chain = [self.provider] + [p for p in ("openai", "openrouter", "groq", "nvidia", "gemini", "hf") if p != self.provider]
        if only_openai_model:
            full_chain = ["openai"]
        # Blast-radius guard: never fail over TO a paid provider when it is blocked.
        if not self._paid_ok:
            full_chain = [p for p in full_chain if p not in self._PAID_PROVIDERS]
        chain = [name for name in full_chain if not self._in_cooldown(name)]
        if not chain:
            chain = full_chain  # everything cooling down — try anyway rather than give up
        elif len(chain) < len(full_chain):
            skipped = [name for name in full_chain if name not in chain]
            logger.info("LLM chain skipping providers in cooldown: %s", ", ".join(skipped))
        for attempt, name in enumerate(chain, 1):
            gen = tracing.start_generation(
                feature, model=models.get(name) or self.model_name, input=messages,
                model_parameters=model_parameters, prompt=prompt_link,
                metadata={**trace_meta, "provider": name, "attempt": attempt, "failover": name != self.provider},
            )
            _last_usage.set(None)
            try:
                pinned = {"model": only_openai_model} if only_openai_model else {}
                result = queries[name](messages, temperature=temperature, max_tokens=max_tokens, **pinned)
            except BaseException as exc:
                gen.end(level="ERROR", status_message=f"{type(exc).__name__}: {exc}")
                raise
            if result:
                if name != self.provider:
                    logger.warning("LLM failover: %s answered after %s produced nothing.", name, self.provider)
                if cache_key is not None:
                    self._set_cached(cache_key, result)
                _last_model.set(models.get(name) or self.model_name)
                _obs(name, "success", result, False)
                gen.end(output=result, usage_details=_last_usage.get())
                return result
            gen.end(level="WARNING", status_message=f"{name} produced nothing; failing over")
        _obs("-", "all_failed", None, False)
        logger.error("All LLM providers failed (chain tried: %s).", ", ".join(chain))
        return None

    def _run_llm(self, system_prompt: str, user_message: str, *, temperature: float = 0.5, max_tokens: int = 2048,
                 use_cache: bool = True, feature: str = "chat", prompt_version: str | None = None):
        """Run a single-turn completion. Returns text or None."""
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ]
        return self._chat(messages, temperature=temperature, max_tokens=max_tokens, use_cache=use_cache,
                          feature=feature, prompt_version=prompt_version)

    def _authoring(self):
        """Lesson-authoring prompts come from the installed engine (see app/engine). The
        returned object wraps this service, so it still calls _chat/_run_llm here."""
        from app.engine import get_engine

        return get_engine().authoring(self)

    def _run_prompt(self, spec, **template_kwargs):
        """Run a named `PromptSpec` and log its identity (name, version, provider,
        output length) alongside the call — the minimal "which prompt produced this"
        trail needed before any real usage-metrics/tracing system exists."""
        user = spec.render_user(**template_kwargs)
        out = self._run_llm(spec.system_prompt, user, temperature=spec.temperature, max_tokens=spec.max_tokens,
                            feature=spec.name, prompt_version=getattr(spec, "version", None))
        logger.info(
            "LLM prompt=%s version=%s provider=%s output_chars=%s",
            spec.name, spec.version, self.provider, len(out) if out else 0,
        )
        return out

    @staticmethod
    def _safe_json_list(text):
        if not text:
            return []
        t = text.strip()
        t = re.sub(r"^```(json)?", "", t).strip()
        t = re.sub(r"```$", "", t).strip()
        try:
            data = json.loads(t)
        except Exception:
            # Fallback: slice string to extract the JSON block
            start = t.find('[')
            start_dict = t.find('{')
            if start == -1:
                start = start_dict
            elif start_dict != -1:
                start = min(start, start_dict)

            end = t.rfind(']')
            end_dict = t.rfind('}')
            if end == -1:
                end = end_dict
            elif end_dict != -1:
                end = max(end, end_dict)

            if start != -1 and end != -1 and end > start:
                try:
                    data = json.loads(t[start:end+1])
                except Exception:
                    return []
            else:
                return []
        if isinstance(data, list):
            return data
        if isinstance(data, dict):
            return [data]
        return []

    @staticmethod
    def _safe_json_dict(text):
        """Same fence-stripping/parsing as `_safe_json_list`, but for a single JSON
        object response. Returns {} on failure or if the parsed value is a list."""
        if not text:
            return {}
        t = text.strip()
        t = re.sub(r"^```(json)?", "", t).strip()
        t = re.sub(r"```$", "", t).strip()
        try:
            data = json.loads(t)
        except Exception:
            start = t.find('{')
            end = t.rfind('}')
            if start != -1 and end != -1 and end > start:
                try:
                    data = json.loads(t[start:end+1])
                except Exception:
                    return {}
            else:
                return {}
        return data if isinstance(data, dict) else {}

    @staticmethod
    def _coerce_enum_value(value, enum_cls):
        """Case-insensitive match of an AI-suggested string against an enum's values.
        Returns the enum's string value on match, else None (never raises)."""
        if not value or not isinstance(value, str):
            return None
        for member in enum_cls:
            if member.value.lower() == value.strip().lower():
                return member.value
        return None

    # ============================== Chat ==============================
    def chat_response(self, system_prompt: str, user_message: str, history_messages: list) -> str:
        """Send a chat thread (with role configuration + history) and return the reply."""
        if not self.available:
            return f"Simulated AI response for role guidance. You said: '{user_message}'"
        messages = [{"role": "system", "content": system_prompt}]
        for msg in history_messages:
            role = "user" if msg["sender"] == "user" else "assistant"
            messages.append({"role": role, "content": msg["content"]})
        messages.append({"role": "user", "content": user_message})
        return self._chat(messages) or "The AI service is unavailable right now. Please try again."

    # =========================== Streaming ============================
    def summarize_conversation(self, *, transcript: str, previous_summary: str = "") -> str | None:
        """Condense old chat turns into a short factual summary so they can drop
        out of the verbatim replay window. Called ONCE per overflow — never per
        turn — and its output is persisted and reused, so the prompt (and hence
        the response-cache key) stays stable between overflows.

        Returns None when no provider is configured or the call fails; the caller
        then keeps replaying verbatim rather than silently losing context.
        """
        if not self.available:
            return None
        from app.domains.mentor.prompts import CONVERSATION_SUMMARIZER_PRIOR as PRIOR_SUMMARY
        from app.domains.mentor.prompts_langfuse import CONVERSATION_SUMMARIZER as spec

        prior = PRIOR_SUMMARY.format(previous_summary=previous_summary) if previous_summary else ""
        out = self._chat(spec.messages(prior=prior, transcript=transcript),
                         temperature=spec.temperature, max_tokens=spec.max_tokens)
        text = (out or "").strip()
        return text or None

    def build_chat_messages(self, system_prompt: str, history_messages: list, user_message: str) -> list:
        """Build an OpenAI-style messages list from a system prompt + {sender,content} history."""
        messages = [{"role": "system", "content": system_prompt}]
        for msg in history_messages:
            role = "user" if msg["sender"] == "user" else "assistant"
            messages.append({"role": role, "content": msg["content"]})
        messages.append({"role": "user", "content": user_message})
        return messages

    def stream_chat(self, messages: list, *, temperature: float = 0.7, max_tokens: int = 2048,
                    feature: str = "stream-chat"):
        """Yield assistant text chunks for the active provider. Each provider self-heals:
        if streaming fails or yields nothing, it falls back to a single non-streamed chunk.

        Traced as ONE generation over the whole stream (time-to-first-token included).
        A fallback `_chat` shows up nested under it. A client disconnect still ends
        the generation, with whatever had streamed so far."""
        if settings.DISABLE_LLM or not self.available:
            yield from self._stream_chat_impl(messages, temperature=temperature, max_tokens=max_tokens)
            return
        trace_meta, prompt_link = _prompt_trace(messages, feature)
        gen = tracing.start_generation(
            feature, model=self.model_name, input=messages,
            model_parameters={"temperature": temperature, "max_tokens": max_tokens}, prompt=prompt_link,
            metadata={**trace_meta, "provider": self.provider, "streamed": True},
        )
        parts = []
        # Filled by the provider stream from its final usage chunk. A plain dict
        # passed down, not the _last_usage ContextVar: under Starlette each
        # streamed step runs in a fresh context, so a ContextVar would not survive.
        usage: dict = {}
        try:
            stream = self._stream_chat_impl(messages, temperature=temperature, max_tokens=max_tokens, usage=usage)
            for chunk in tracing.iterate_within(gen, stream):
                if chunk and not parts:
                    gen.update(completion_start_time=datetime.now(timezone.utc))
                parts.append(chunk)
                yield chunk
        except GeneratorExit:
            gen.end(output="".join(parts) or None, level="WARNING", status_message="client stopped reading the stream")
            raise
        except BaseException as exc:
            gen.end(output="".join(parts) or None, level="ERROR", status_message=f"{type(exc).__name__}: {exc}")
            raise
        out = "".join(parts)
        if out:
            gen.end(output=out, usage_details=usage or None)
        else:
            gen.end(level="WARNING", status_message="stream produced nothing")

    def _stream_chat_impl(self, messages: list, *, temperature: float, max_tokens: int, usage: dict | None = None):
        if settings.DISABLE_LLM:
            yield "Lucy is taking a short break due to heavy demand. Please try again in a few minutes."
            return
        if not self.available:
            yield "The AI service is not configured."
            return
        if self.provider == "openai":
            headers = {
                "Authorization": f"Bearer {self.openai_key}",
                "Content-Type": "application/json",
                "Accept": "text/event-stream",
            }
            yield from self._stream_openai("https://api.openai.com/v1/chat/completions", headers, messages, temperature, max_tokens, usage=usage)
        elif self.provider == "openrouter":
            headers = {
                "Authorization": f"Bearer {self.or_key}",
                "Content-Type": "application/json",
                "HTTP-Referer": "https://praxis924.com",
                "X-Title": "Praxis924",
                "Accept": "text/event-stream",
            }
            yield from self._stream_openai("https://openrouter.ai/api/v1/chat/completions", headers, messages, temperature, max_tokens, usage=usage)
        elif self.provider == "nvidia":
            headers = {
                "Authorization": f"Bearer {self.nvidia_key}",
                "Content-Type": "application/json",
                "Accept": "text/event-stream",
            }
            yield from self._stream_openai("https://integrate.api.nvidia.com/v1/chat/completions", headers, messages, temperature, max_tokens, usage=usage)
        elif self.provider == "groq":
            headers = {
                "Authorization": f"Bearer {self.groq_key}",
                "Content-Type": "application/json",
                "User-Agent": "Mozilla/5.0 (compatible; Praxis924/1.0; +https://praxis924.local)",
                "Accept": "text/event-stream",
            }
            yield from self._stream_openai("https://api.groq.com/openai/v1/chat/completions", headers, messages, temperature, max_tokens, usage=usage)
        elif self.provider == "hf":
            headers = {"Authorization": f"Bearer {self.hf_token}", "Content-Type": "application/json"}
            # No usage request here: HF's router fronts many backends and not all
            # accept stream_options.
            yield from self._stream_openai("https://router.huggingface.co/v1/chat/completions", headers, messages, temperature, max_tokens)
        elif self.provider == "gemini":
            yield from self._stream_gemini(messages, temperature, max_tokens, usage=usage)
        else:
            out = self._chat(messages, temperature=temperature, max_tokens=max_tokens)
            if out:
                yield out

    def _stream_openai(self, url: str, headers: dict, messages: list, temperature: float, max_tokens: int,
                       usage: dict | None = None):
        payload = {
            "model": self.model_name, "messages": messages,
            "temperature": temperature, "max_tokens": max_tokens, "stream": True,
        }
        if usage is not None:
            # Ask for a final usage chunk (tokens -> cost in Langfuse). If a provider
            # rejected it, got_any stays False and the _chat fallback below answers.
            payload["stream_options"] = {"include_usage": True}
        body = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=body, headers=headers, method="POST")
        got_any = False
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                for raw in resp:
                    line = raw.decode("utf-8", "ignore").strip()
                    if not line.startswith("data:"):
                        continue
                    data = line[len("data:"):].strip()
                    if data == "[DONE]":
                        break
                    try:
                        event = json.loads(data)
                    except Exception:
                        continue
                    if usage is not None and event.get("usage"):
                        usage.update(_usage_details(event["usage"]))
                    try:
                        delta = event["choices"][0].get("delta", {}).get("content")
                    except Exception:
                        delta = None
                    if delta:
                        got_any = True
                        yield delta
        except Exception as e:  # noqa: BLE001
            logger.warning("OpenAI-compatible stream error: %s", e)
        if not got_any:
            out = self._chat(messages, temperature=temperature, max_tokens=max_tokens)
            if out:
                yield out

    def _stream_gemini(self, messages: list, temperature: float, max_tokens: int, usage: dict | None = None):
        from google.genai import types
        system = None
        contents = []
        for m in messages:
            if m["role"] == "system":
                system = m["content"]
            else:
                role = "user" if m["role"] == "user" else "model"
                contents.append(types.Content(role=role, parts=[types.Part.from_text(text=m["content"])]))
        got_any = False
        try:
            cfg = types.GenerateContentConfig(
                system_instruction=system, temperature=temperature, max_output_tokens=max_tokens,
            )
            for chunk in self.gemini.models.generate_content_stream(model=self.model_name, contents=contents, config=cfg):
                um = getattr(chunk, "usage_metadata", None)
                if usage is not None and um is not None:
                    usage.update(_usage_details({"prompt_tokens": getattr(um, "prompt_token_count", None),
                                                 "completion_tokens": getattr(um, "candidates_token_count", None)}))
                if getattr(chunk, "text", None):
                    got_any = True
                    yield chunk.text
        except Exception as e:  # noqa: BLE001
            logger.warning("Gemini stream error: %s", e)
        if not got_any:
            out = self._query_gemini(messages, temperature=temperature, max_tokens=max_tokens)
            if out:
                yield out

    def optimize_content(self, raw_content: str, *, technology: str, framework: str, title: str) -> str:
        return self._authoring().optimize_content(raw_content, technology=technology, framework=framework, title=title)


    def generate_section(self, *, section_label: str, instructions: str, title: str, topic: str, source: str,
                          level: str = "basic", previously_written: str = "", exclusions=None,
                          pinned_version: str | None = None, evidence_grounded: bool = False,
                          existing_visuals: list | None = None):
        return unwrap(self._authoring().generate_section(section_label=section_label, instructions=instructions, title=title, topic=topic, source=source, level=level, previously_written=previously_written, exclusions=exclusions, pinned_version=pinned_version, evidence_grounded=evidence_grounded, existing_visuals=existing_visuals))


    def score_section(self, *, section_label: str, content: str, title: str = "", level: str = "basic") -> int:
        return self._authoring().score_section(section_label=section_label, content=content, title=title, level=level)


    def improve_section(self, *, section_label: str, content: str, source: str, score: int,
                         title: str = "", level: str = "basic", exclusions=None,
                         pinned_version: str | None = None,
                         evidence_grounded: bool = False, previously_written: str = "",
                         existing_visuals: list | None = None) -> str:
        return unwrap(self._authoring().improve_section(section_label=section_label, content=content, source=source, score=score, title=title, level=level, exclusions=exclusions, pinned_version=pinned_version, evidence_grounded=evidence_grounded, previously_written=previously_written, existing_visuals=existing_visuals))


    def revise_section(self, *, section_label: str, content: str, instruction: str,
                       title: str, topic: str, source: str,
                       existing_visuals: list | None = None) -> str | None:
        return unwrap(self._authoring().revise_section(section_label=section_label, content=content, instruction=instruction, title=title, topic=topic, source=source, existing_visuals=existing_visuals))


    def revise_exercise(self, *, kind: str, kind_label: str, question: str,
                        options: list | None, answer: str, solution: str,
                        instruction: str, title: str, topic: str, source: str,
                        lesson_content: str = "") -> dict | None:
        return self._authoring().revise_exercise(kind=kind, kind_label=kind_label, question=question, options=options, answer=answer, solution=solution, instruction=instruction, title=title, topic=topic, source=source, lesson_content=lesson_content)


    # ===================== Learner-language translation (Phase 3) =====================
    # 🔒 LOCKED (owner correction, 2026-08-21): "Hindi mode" on this platform means
    # HINGLISH, not formal/pure Hindi localization. Register: an English sentence
    # skeleton and vocabulary with Hindi mixed in for the explanation — e.g.
    # "Dependency Injection ka simple matlab hai ki class apni dependencies khud
    # create nahi karti, balki unhe bahar se receive karti hai." — NOT a wall of
    # Devanagari prose with a few English nouns dropped in. This is the DEFAULT
    # register, not an occasional fallback; the prompts below must keep saying so
    # explicitly, because an unqualified "translate into Hindi" reliably drifts
    # toward formal Devanagari prose (observed on this platform's own first live
    # generation run — a section came back almost entirely in Devanagari). Common
    # product/UI words (Submit, Next, Continue, Review, Practice, etc.) also stay
    # English — this governs lesson/exercise text; Phase 4's static-UI strings
    # follow the same rule and must NOT be translated into Devanagari by default.
    _LANGUAGE_NAMES = {"hi": "Hindi (Hinglish register — see note above)"}

    def translate_section(self, *, section_label: str, content: str, title: str, topic: str,
                          target_language: str) -> str | None:
        return self._authoring().translate_section(section_label=section_label, content=content, title=title, topic=topic, target_language=target_language)


    def translate_exercise(self, *, question: str, options: list | None, solution: str,
                           target_language: str) -> dict | None:
        return self._authoring().translate_exercise(question=question, options=options, solution=solution, target_language=target_language)


    def _fallback_exercises(self, kind: str, title: str, count: int) -> list:
        items = []
        for i in range(count):
            if kind == "mcq":
                items.append({
                    "question": f"[{title}] Sample MCQ #{i + 1}: Which statement is correct?",
                    "options": ["Option A", "Option B", "Option C", "Option D"],
                    "answer": "Option A",
                    "solution": "Configure HF_TOKEN for real questions.",
                })
            elif kind == "fill_blank":
                items.append({
                    "question": f"[{title}] Fill in the blank #{i + 1}: The core idea is ____.",
                    "options": [],
                    "answer": "concept",
                    "solution": "Configure HF_TOKEN for real questions.",
                })
            else:
                items.append({
                    "question": f"[{title}] Calculation #{i + 1}: Compute the result for the given inputs.",
                    "options": [],
                    "answer": "N/A",
                    "solution": "Configure HF_TOKEN for real questions.",
                })
        return items

    def extract_lesson_metadata(self, title: str, lesson_content: str) -> dict:
        return self._authoring().extract_lesson_metadata(title, lesson_content)


    def generate_exercises(self, *, kind: str, kind_label: str, title: str, topic: str, source: str, count: int,
                            lesson_content: str = "", objective: str = "", avoid: list | None = None,
                            pinned_version: str | None = None,
                            evidence_grounded: bool = False,
                            anchor_hints: list | None = None,
                            rejection_context: dict | None = None,
                            cognitive_angle: str = "") -> list | None:
        return self._authoring().generate_exercises(kind=kind, kind_label=kind_label, title=title, topic=topic, source=source, count=count, lesson_content=lesson_content, objective=objective, avoid=avoid, pinned_version=pinned_version, evidence_grounded=evidence_grounded, anchor_hints=anchor_hints, rejection_context=rejection_context, cognitive_angle=cognitive_angle)


    @staticmethod
    def _coerce_exercise_items(parsed) -> list:
        """Normalise exercise-generation output to a flat list of item dicts.

        Despite "Return a JSON array", the model often wraps the array in an object —
        `{"exercises": [...]}`, `{"questions": [...]}`, `{"exercise": [...]}`. `_safe_json_list`
        then hands back the WRAPPER as a single item with no "question" key, which reads as an
        empty/invalid exercise and silently drops the slot (this cost ~half the exercises on
        some lessons). Unwrap any dict whose value is the real list of items."""
        if isinstance(parsed, dict):
            parsed = [parsed]
        if not isinstance(parsed, list):
            return []
        items: list = []
        for el in parsed:
            if not isinstance(el, dict):
                continue
            if str(el.get("question", "")).strip():
                items.append(el)  # already a real item
            else:
                for value in el.values():  # wrapper object → flatten its list value
                    if isinstance(value, list):
                        items.extend(x for x in value if isinstance(x, dict))
        return items

    def generate_glossary(self, *, title: str, lesson_content: str, max_terms: int = 8) -> list:
        return self._authoring().generate_glossary(title=title, lesson_content=lesson_content, max_terms=max_terms)


    def review_lesson(self, *, title: str, topic: str, level: str, lesson_content: str) -> dict | None:
        return self._authoring().review_lesson(title=title, topic=topic, level=level, lesson_content=lesson_content)


    def review_exercises(self, *, title: str, topic: str, lesson_content: str,
                         exercises: list) -> list | None:
        return self._authoring().review_exercises(title=title, topic=topic, lesson_content=lesson_content, exercises=exercises)


    def classify_technology(self, *, name: str, description: str = "", existing_names: list[str] | None = None) -> dict | None:
        return self._authoring().classify_technology(name=name, description=description, existing_names=existing_names)


    def generate_syllabus(self, *, subject: str, technology: str, framework: str, notes: str = "") -> list | None:
        """Design an ordered, basics-to-advanced course outline. Returns a list of
        {title, topic, level} dicts. When NO provider is configured at all, returns a
        small generic dev-mode placeholder outline. When a provider IS configured but
        the call fails or returns unusable output, returns None (hard failure) so the
        caller can surface this instead of silently persisting a 4-lesson placeholder
        syllabus as if generation succeeded."""
        if not self.available:
            return [
                {"title": f"{subject}: Introduction & Fundamentals", "topic": subject, "level": "basic"},
                {"title": f"{subject}: Core Concepts", "topic": subject, "level": "basic"},
                {"title": f"{subject}: Practical Techniques", "topic": subject, "level": "intermediate"},
                {"title": f"{subject}: Advanced Topics", "topic": subject, "level": "advanced"},
            ]
        out = self._run_prompt(
            _prompt("syllabus_designer"),
            subject=subject, technology=technology or "-", framework=framework or "-", notes=notes or "-",
        )
        parsed = self._safe_json_list(out)
        if not parsed:
            logger.error("generate_syllabus: LLM call failed or returned unusable output for subject=%s", subject)
        return parsed or None

    def generate_framework_metadata(self, *, goal: str, technology: str, learning_level: str | None) -> dict:
        """Draft a Learning Path's metadata from a short goal string. Returns a dict
        with name, description, learning_outcome, estimated_duration, difficulty,
        path_type, icon, display_order. Never raises — falls back to a deterministic
        placeholder draft when no provider is configured or the LLM output is unusable."""
        def _fallback():
            return {
                "name": goal.strip() or "New Learning Path",
                "description": (
                    "Configure an LLM provider for AI-generated curriculum. "
                    f"This is a placeholder learning path for: {goal.strip() or 'your goal'}."
                ),
                "learning_outcome": None,
                "estimated_duration": None,
                "difficulty": None,
                "path_type": None,
                "icon": None,
                "display_order": None,
            }
        if not self.available:
            return _fallback()
        out = self._run_prompt(
            _prompt("learning_path_designer"),
            goal=goal, technology=technology or "-", learning_level=learning_level or "-",
        )
        parsed = self._safe_json_dict(out)
        if not parsed:
            return _fallback()
        parsed["difficulty"] = self._coerce_enum_value(parsed.get("difficulty"), DifficultyLevel)
        parsed["path_type"] = self._coerce_enum_value(parsed.get("path_type"), LearningPathType)
        return parsed

    def generate_curriculum_roadmap(
        self,
        *,
        technology: str,
        target_role: str,
        experience_level: str,
        target_duration: str,
        target_audience: str = "",
        current_experience: str = "",
        learning_goal: str = "",
        learning_style: str = "",
    ) -> list[dict]:
        """Design a full multi-path roadmap for a technology from a goal profile.
        Returns a list of path dicts (same shape as `generate_framework_metadata`'s
        output, plus `learning_level`). Never raises — falls back to a small generic
        starter roadmap when no provider is configured or the LLM output is unusable."""
        def _fallback():
            return [
                {
                    "name": f"{technology} Fundamentals",
                    "description": (
                        "Configure an LLM provider for AI-generated curriculum. "
                        f"This is a placeholder starter roadmap for {technology or 'this technology'}."
                    ),
                    "learning_outcome": None,
                    "estimated_duration": None,
                    "difficulty": None,
                    "path_type": None,
                    "icon": None,
                    "display_order": None,
                    "learning_level": LearningLevel.Foundation.value,
                },
                {
                    "name": f"Core {technology}",
                    "description": "Configure an LLM provider for AI-generated curriculum.",
                    "learning_outcome": None,
                    "estimated_duration": None,
                    "difficulty": None,
                    "path_type": None,
                    "icon": None,
                    "display_order": None,
                    "learning_level": LearningLevel.Intermediate.value,
                },
                {
                    "name": f"Advanced {technology}",
                    "description": "Configure an LLM provider for AI-generated curriculum.",
                    "learning_outcome": None,
                    "estimated_duration": None,
                    "difficulty": None,
                    "path_type": None,
                    "icon": None,
                    "display_order": None,
                    "learning_level": LearningLevel.Professional.value,
                },
            ]
        if not self.available:
            return _fallback()
        out = self._run_prompt(
            _prompt("curriculum_designer"),
            technology=technology,
            target_role=target_role or "-",
            target_audience=target_audience or "-",
            current_experience=current_experience or experience_level or "-",
            learning_goal=learning_goal or "-",
            target_duration=target_duration or "-",
            learning_style=learning_style or "-",
        )
        envelope = self._safe_json_dict(out)
        parsed = envelope.get("roadmap") if isinstance(envelope.get("roadmap"), list) else None
        if not parsed:
            return _fallback()
        result = self._map_roadmap_paths(parsed)
        return result or _fallback()

    # Domains that are really difficulty bands. The prompt forbids these, but a model
    # under-instructed by a weak provider still reaches for them, and letting one
    # through would seed the catalog with the exact shape ADR-0011 exists to prevent.
    _DIFFICULTY_WORDS = {
        "basic", "basics", "beginner", "beginners", "intermediate", "advanced",
        "foundation", "foundations", "expert", "professional", "level 1", "level 2",
        "level 3", "part 1", "part 2", "getting started", "introduction",
    }

    @staticmethod
    def _norm(text: str) -> set[str]:
        """Comparable word set for a name.

        "Data & Analysis" vs "Data Analysis and Visualization" must be recognisable as
        the same subject. The first version of the boundary check used a plain substring
        match and missed every violation, because the ampersand is not the word "and".
        Normalising to a token set removes that whole class of near-miss."""
        import re as _re
        words = _re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).split()
        return {w for w in words if w not in {"and", "the", "of", "for", "with", "in", "to", "a"}}

    @classmethod
    def _names_same_subject(cls, domain_name: str, path_name: str) -> bool:
        """True when a path title restates a domain — the padding pattern."""
        d, p = cls._norm(domain_name), cls._norm(path_name)
        if not d:
            return False
        shared = d & p
        # Two or more shared significant words means the path names the same subject:
        # "AI & Machine Learning" vs "Machine Learning and Deep Learning" shares
        # {machine, learning}. Requiring the domain to be a full subset missed that,
        # because the domain carries an extra qualifier ("ai") the path omits.
        # A single shared word is too weak — "Testing & Quality" vs "Software Testing
        # with Python" shares only {testing}, and that is a legitimate path.
        if len(shared) >= 2:
            return True
        # Single-word domains have no room for a two-word overlap, so require the whole
        # name to appear ("Automation" vs "Automation Tools").
        return len(d) == 1 and d.issubset(p)

    @staticmethod
    def _looks_like_a_lesson(title: str) -> bool:
        """Catch lesson-sized titles occupying a Learning Path slot.

        The prompt states the rule; this enforces the one test that actually caught the
        real failures. A stated rule was demonstrably not enough — the previous prompt
        already forbade lesson-sized paths and both a 70B model and a human expert
        produced "Introduction to Flask" / "Introduction to Python" anyway.

        Deliberately narrow: it only flags the unambiguous prefixes. Judging whether a
        path is *conceptually* too small is the author's job in review, not a regex's."""
        t = (title or "").strip().lower()
        return t.startswith((
            "introduction to", "intro to", "getting started with",
            "an introduction to", "basics of", "overview of", "what is ",
        ))

    def plan_curriculum(
        self,
        *,
        technology: str,
        target_role: str,
        experience_level: str = "",
        target_duration: str = "",
        target_audience: str = "",
        current_experience: str = "",
        learning_goal: str = "",
        learning_style: str = "",
        existing_domains: list[dict] | None = None,
    ) -> list[dict]:
        """Propose the knowledge STRUCTURE for a technology: domains, and the learning
        paths inside each. Returns `[{name, kind, description, rationale, existing,
        display_order, paths: [...]}]` where each path uses the same normalized shape
        as `generate_curriculum_roadmap`.

        Proposal only — this writes nothing. The caller reviews and approves, and a
        separate apply step persists whatever survived that review.

        Never raises: an unavailable provider or unusable output degrades to a single
        domain carrying the existing flat roadmap, so the planner is still usable
        rather than blocking authoring entirely."""
        existing = existing_domains or []
        existing_names = {str(d.get("name", "")).strip().lower() for d in existing}

        def _fallback() -> list[dict]:
            # Degrade to the flat roadmap, parked in one domain, rather than inventing
            # a structure the model did not actually propose.
            paths = self.generate_curriculum_roadmap(
                technology=technology, target_role=target_role,
                experience_level=experience_level, target_duration=target_duration,
                target_audience=target_audience, current_experience=current_experience,
                learning_goal=learning_goal, learning_style=learning_style,
            )
            home = existing[0]["name"] if existing else "Fundamentals"
            return [{
                "name": home,
                "kind": "core",
                "description": None,
                "rationale": "Planner unavailable — paths grouped into a single domain for review.",
                "existing": bool(existing),
                "display_order": 1,
                "paths": paths,
            }]

        if not self.available:
            return _fallback()

        def _render(d: dict) -> str:
            line = f"- {d.get('name')} ({d.get('kind', 'specialization')})"
            rng = d.get("expected_paths")
            # Worded as guidance at the point of use too, so the range cannot read as an
            # instruction even if the model skims the rules section above.
            if rng:
                line = f"{line} — typically around {rng} learning paths (guidance, not a quota)"
            # Existing paths hold real lessons: the plan must place them, not re-propose them.
            if d.get("paths"):
                from app.domains.curriculum.services.plan_existing_paths import render_existing
                line = f"{line}\n{render_existing(str(d.get('name')), d['paths'])}"
            return line

        rendered_existing = (
            "\n".join(_render(d) for d in existing)
            if existing else "(none yet — propose the full structure)"
        )
        out = self._run_prompt(
            _prompt("curriculum_planner"),
            technology=technology,
            target_role=target_role or "-",
            target_audience=target_audience or "-",
            current_experience=current_experience or experience_level or "-",
            learning_goal=learning_goal or "-",
            target_duration=target_duration or "-",
            learning_style=learning_style or "-",
            existing_domains=rendered_existing,
        )
        envelope = self._safe_json_dict(out)
        raw = envelope.get("domains") if isinstance(envelope.get("domains"), list) else None
        if not raw:
            return _fallback()

        planned: list[dict] = []
        seen: set[str] = set()
        # "Data & Analysis" vs "Data Analysis and Visualization" without the false
        # positives that splitting on "&" produced.
        for i, domain in enumerate(raw):
            if not isinstance(domain, dict):
                continue
            name = str(domain.get("name") or "").strip()
            if not name:
                continue
            key = name.lower()
            if key in seen:
                continue          # a domain proposed twice is a planning error, not two domains
            # Reject difficulty bands outright. Better to drop the domain and let the
            # author notice something is missing than to persist the wrong axis.
            if key in self._DIFFICULTY_WORDS:
                continue
            paths = self._map_roadmap_paths(domain.get("paths") or [])
            if not paths:
                continue          # the prompt forbids empty domains; enforce it here too
            seen.add(key)
            kind = str(domain.get("kind") or "specialization").strip().lower()
            planned.append({
                "name": name,
                "kind": kind if kind in DOMAIN_KINDS else "specialization",
                "description": domain.get("description"),
                "rationale": domain.get("rationale"),
                # Trust membership of the supplied list over the model's own flag.
                "existing": key in existing_names,
                "display_order": domain.get("display_order") or (i + 1),
                "paths": paths,
            })
        if not planned:
            return _fallback()
        # Deterministic quality checks, unit-tested in test_curriculum_validators.py.
        # They attach review_flag and never alter a name — the author decides.
        validate_plan(planned, [str(d.get("name", "")) for d in existing])
        return planned

    def plan_lessons(
        self,
        *,
        technology: str,
        domain: str,
        path: str,
        description: str = "",
        outcome: str = "",
        level: str = "",
        notes: str = "",
        siblings: list[str] | None = None,
    ) -> list[dict]:
        """Propose the ordered lessons inside ONE Learning Path. Writes nothing.

        Returns `[{title, topic, level, objective}]`. No lesson count is requested — the
        prompt carries none, and `validate_lesson_plan` reports outliers afterwards as a
        review signal. Returns [] when no provider is usable, so the caller can say so
        rather than persisting placeholder lessons.

        `siblings` are the other Learning Paths in the same domain. They are context, not
        a rule: without them the planner reaches into a neighbour's capability because it
        has no way of knowing the neighbour exists."""
        if not self.available:
            return []
        out = self._run_prompt(
            _prompt("lesson_planner"),
            technology=technology or "-", domain=domain or "-", path=path,
            description=description or "-", outcome=outcome or "-",
            level=level or "-", notes=notes or "-",
            siblings="\n".join(f"- {s}" for s in (siblings or [])) or "- (none)",
        )
        envelope = self._safe_json_dict(out)
        raw = envelope.get("lessons") if isinstance(envelope.get("lessons"), list) else None
        if not raw:
            return []
        lessons = []
        for item in raw:
            if not isinstance(item, dict):
                continue
            title = str(item.get("title") or "").strip()
            if not title:
                continue
            lvl = str(item.get("level") or "basic").strip().lower()
            lessons.append({
                "title": title,
                "topic": str(item.get("topic") or "").strip() or None,
                "level": lvl if lvl in {"basic", "intermediate", "advanced"} else "basic",
                "objective": str(item.get("objective") or "").strip() or None,
            })
        return lessons

    def _map_roadmap_paths(self, raw_paths: list) -> list[dict]:
        """Normalize a list of raw LLM roadmap-path dicts (using the prompt-facing
        keys `duration`/`type`/`learning_outcomes`) onto the stable draft shape
        (`estimated_duration`/`path_type`/`learning_outcome`) shared by every
        curriculum-generation prompt's output."""
        result = []
        for path in raw_paths:
            if not isinstance(path, dict):
                continue
            outcomes = path.get("learning_outcomes")
            learning_outcome = (
                "; ".join(o for o in outcomes if isinstance(o, str))
                if isinstance(outcomes, list) and outcomes
                else path.get("learning_outcome")
            )
            result.append({
                "name": path.get("name"),
                "description": path.get("description"),
                "learning_outcome": learning_outcome,
                "estimated_duration": path.get("duration") or path.get("estimated_duration"),
                "difficulty": self._coerce_enum_value(path.get("difficulty"), DifficultyLevel),
                "path_type": self._coerce_enum_value(path.get("type") or path.get("path_type"), LearningPathType),
                "icon": path.get("icon"),
                "display_order": path.get("display_order"),
                "learning_level": self._coerce_enum_value(path.get("learning_level"), LearningLevel),
            })
        return result

    def suggest_curriculum_gaps(self, *, technology: str, target_role: str, paths: list[dict]) -> list[dict]:
        """Self-critique an already-drafted roadmap for missing prerequisite topics.
        `paths` is the current draft (list of {name, learning_level, ...} dicts).
        Returns a list of suggested additional path dicts (same shape as
        `generate_curriculum_roadmap`'s output) to optionally append — never
        removes or reorders the admin's existing draft. Never raises — returns an
        empty list when no provider is configured or the LLM output is unusable."""
        if not self.available or not paths:
            return []
        path_lines = "\n".join(
            f"- [{p.get('learning_level', '-')}] {p.get('name', 'Untitled')}: {p.get('description', '') or '-'}"
            for p in paths
            if isinstance(p, dict)
        )
        out = self._run_prompt(
            _prompt("curriculum_gap_reviewer"), technology=technology, target_role=target_role or "-", path_lines=path_lines,
        )
        parsed = self._safe_json_list(out)
        for suggestion in parsed:
            if not isinstance(suggestion, dict):
                continue
            suggestion["difficulty"] = self._coerce_enum_value(suggestion.get("difficulty"), DifficultyLevel)
            suggestion["path_type"] = self._coerce_enum_value(suggestion.get("path_type"), LearningPathType)
            suggestion["learning_level"] = self._coerce_enum_value(suggestion.get("learning_level"), LearningLevel)
        return [s for s in parsed if isinstance(s, dict)]

    def review_curriculum_granularity(self, *, technology: str, target_role: str, paths: list[dict]) -> list[dict]:
        """Self-review an already-drafted roadmap for paths too narrow to justify a
        full course (e.g. a path just for "Pointers"), merging them into broader
        paths. `paths` is the current draft. Returns the FULL revised roadmap when
        a merge is warranted, or an empty list when no merge is needed (or no
        provider is configured) — an empty list always means "leave the draft as
        is", never "replace it with nothing"."""
        if not self.available or not paths:
            return []
        path_lines = "\n".join(
            f"- [{p.get('learning_level', '-')}] {p.get('name', 'Untitled')}: {p.get('description', '') or '-'}"
            for p in paths
            if isinstance(p, dict)
        )
        out = self._run_prompt(
            _prompt("curriculum_granularity_reviewer"), technology=technology, target_role=target_role or "-", path_lines=path_lines,
        )
        envelope = self._safe_json_dict(out)
        raw = envelope.get("roadmap") if isinstance(envelope.get("roadmap"), list) else None
        if not raw:
            return []
        return self._map_roadmap_paths(raw)

    def arrange_lessons(self, *, subject: str, lessons: list) -> dict:
        return self._authoring().arrange_lessons(subject=subject, lessons=lessons)


    def restructure_syllabus(self, *, subject: str, lessons: list, feedback: str,
                             max_lessons: int = 50) -> dict | None:
        return self._authoring().restructure_syllabus(subject=subject, lessons=lessons, feedback=feedback, max_lessons=max_lessons)


    # ====================== Coding challenge + grader =====================
    # Lesson level → LeetCode-style difficulty pill.
    _DIFFICULTY_BY_LEVEL = {"basic": "Easy", "intermediate": "Medium", "advanced": "Hard"}

    def generate_challenge_list(
        self, *, title: str, topic: str, source: str, level: str = "basic", strict: bool = False,
    ) -> list[dict]:
        return self._authoring().generate_challenge_list(title=title, topic=topic, source=source, level=level, strict=strict)


    def generate_coding_challenge(
        self, *, title: str, topic: str, source: str, level: str = "basic",
        focus_title: str | None = None, focus_difficulty: str | None = None,
        focus_hint: str | None = None, strict: bool = False,
    ) -> dict | None:
        return self._authoring().generate_coding_challenge(title=title, topic=topic, source=source, level=level, focus_title=focus_title, focus_difficulty=focus_difficulty, focus_hint=focus_hint, strict=strict)


    def grade_code(self, *, challenge: str, code: str) -> dict:
        return self._authoring().grade_code(challenge=challenge, code=code)


    def interview_plan(self, *, subject: str, level: str, language: str, lessons: list[dict], avoid: list[str]) -> dict | None:
        """Interview questions written from `lessons` ({title, content}), or None if the AI is
        unavailable. interview_service checks every question before a learner sees it."""
        return self._authoring().interview_plan(subject=subject, level=level, language=language, lessons=lessons, avoid=avoid)


    def interview_grade(self, *, kind: str, level: str, question: str, key_points: list[str], answer: str, note: str = "") -> dict | None:
        """Mark one written answer or code: {score 0-100, feedback, follow_up}, or None if it could not be marked."""
        return self._authoring().interview_grade(kind=kind, level=level, question=question, key_points=key_points, answer=answer, note=note)


    def generate_roadmap(
        self,
        role: str,
        experience: str,
        skills: str,
        *,
        goal: str = "skill_enhancement",
        focus: str = "",
        timeline_weeks: int = 4,
        track: str = "",
    ) -> str:
        return self._authoring().generate_roadmap(role, experience, skills, goal=goal, focus=focus, timeline_weeks=timeline_weeks, track=track)


llm_service = LLMService()
