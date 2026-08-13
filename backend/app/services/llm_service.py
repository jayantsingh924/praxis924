# Praxis924 — LLM operations via Hugging Face Inference Providers (OpenAI-compatible router).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.

import hashlib
import logging
import time
import urllib.request
import urllib.error
import json
import re
import redis
from app.core.config import settings
from app.models.content import DOMAIN_KINDS, DifficultyLevel, LearningPathType, LearningLevel
from app.prompts.curriculum_designer import CURRICULUM_DESIGNER
from app.prompts.curriculum_planner import CURRICULUM_PLANNER
from app.prompts.lesson_planner import LESSON_PLANNER
from app.services.curriculum_validators import validate_plan
from app.prompts.learning_path_designer import LEARNING_PATH_DESIGNER
from app.prompts.curriculum_gap_reviewer import CURRICULUM_GAP_REVIEWER
from app.prompts.curriculum_granularity_reviewer import CURRICULUM_GRANULARITY_REVIEWER
from app.prompts.syllabus_designer import SYLLABUS_DESIGNER

logger = logging.getLogger("Praxis924.LLM")

_MAX_RETRIES = 2
# Per-attempt socket timeout for sync chat calls. Kept short so a hung/overloaded
# provider fails over quickly instead of eating the whole request's time budget
# (nginx's proxy_read_timeout is the hard ceiling for the full _chat() failover chain).
_REQUEST_TIMEOUT = 90
# Client errors that won't resolve by retrying (auth, billing, missing model).
_NON_RETRYABLE_STATUS = {400, 401, 402, 403, 404}


def _rich_formatting_guide(section_label: str) -> str:
    """Shared instructions for callout boxes, an opening TL;DR, and optional
    Mermaid diagrams — appended to every section generate/improve/revise prompt
    so these conventions stay consistent across the whole pipeline. The
    frontend markdown renderer recognizes these exact blockquote/fence forms."""
    tldr = (
        "- Start the section with a one-line takeaway: `> **TL;DR:** <the single most important "
        "sentence a learner should remember>`. This must be the very first line.\n"
        if section_label.strip().lower() != "summary" else ""
    )
    return (
        "\nCALLOUTS — use a blockquote with one of these exact bold labels for asides that deserve "
        "visual separation (don't force one in if there's no genuine aside):\n"
        "- `> **Note:** ...` — background info or a clarification.\n"
        "- `> **Warning:** ...` — a common mistake, gotcha, or something that breaks if ignored.\n"
        "- `> **Tip:** ...` — a best practice or shortcut.\n"
        f"{tldr}\n"
        "DIAGRAMS — when explaining an architecture, a request/response flow, or a sequence of steps "
        "between multiple components, include ONE diagram as a fenced ```mermaid code block "
        "(flowchart TD/LR or sequenceDiagram, keep it under 8 nodes). Skip diagrams entirely for "
        "purely conceptual or definitional content with no flow to visualize — don't force one in.\n"
    )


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

    def _query_openai(self, messages: list, *, temperature: float = 0.7, max_tokens: int = 2048):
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
            "model": self.openai_model,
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
            return resp.text
        except Exception as e:
            logger.error("Gemini generation error: %s", e)
            if "RESOURCE_EXHAUSTED" in str(e) or "429" in str(e):
                self._set_cooldown("gemini", self._parse_wait_seconds(str(e)))
            return None

    def _chat(self, messages: list, *, temperature: float = 0.7, max_tokens: int = 2048, use_cache: bool = True,
              feature: str = "chat"):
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
        right for section (re)generation; wrong for exercises."""
        models = {
            "openai": self.openai_model, "openrouter": self.or_model, "groq": self.groq_model,
            "nvidia": self.nvidia_model, "gemini": self.gemini_model, "hf": self.hf_model,
        }
        start = time.monotonic()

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
                return cached

        full_chain = [self.provider] + [p for p in ("openai", "openrouter", "groq", "nvidia", "gemini", "hf") if p != self.provider]
        # Blast-radius guard: never fail over TO a paid provider when it is blocked.
        if not self._paid_ok:
            full_chain = [p for p in full_chain if p not in self._PAID_PROVIDERS]
        chain = [name for name in full_chain if not self._in_cooldown(name)]
        if not chain:
            chain = full_chain  # everything cooling down — try anyway rather than give up
        elif len(chain) < len(full_chain):
            skipped = [name for name in full_chain if name not in chain]
            logger.info("LLM chain skipping providers in cooldown: %s", ", ".join(skipped))
        for name in chain:
            result = queries[name](messages, temperature=temperature, max_tokens=max_tokens)
            if result:
                if name != self.provider:
                    logger.warning("LLM failover: %s answered after %s produced nothing.", name, self.provider)
                if cache_key is not None:
                    self._set_cached(cache_key, result)
                _obs(name, "success", result, False)
                return result
        _obs("-", "all_failed", None, False)
        logger.error("All LLM providers failed (chain tried: %s).", ", ".join(chain))
        return None

    def _run_llm(self, system_prompt: str, user_message: str, *, temperature: float = 0.5, max_tokens: int = 2048,
                 use_cache: bool = True, feature: str = "chat"):
        """Run a single-turn completion. Returns text or None."""
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ]
        return self._chat(messages, temperature=temperature, max_tokens=max_tokens, use_cache=use_cache,
                          feature=feature)

    def _run_prompt(self, spec, **template_kwargs):
        """Run a named `PromptSpec` and log its identity (name, version, provider,
        output length) alongside the call — the minimal "which prompt produced this"
        trail needed before any real usage-metrics/tracing system exists."""
        user = spec.render_user(**template_kwargs)
        out = self._run_llm(spec.system_prompt, user, temperature=spec.temperature, max_tokens=spec.max_tokens,
                            feature=spec.name)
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
        system = (
            "You compress tutoring conversations. Produce a terse, factual summary of what the "
            "learner asked and what was explained, preserving concrete facts (topics, code, "
            "decisions, unresolved questions). No preamble, no commentary, no markdown headings."
        )
        prior = f"Summary of even earlier turns:\n{previous_summary}\n\n" if previous_summary else ""
        user = (
            f"{prior}Conversation turns to compress:\n{transcript}\n\n"
            "Return only the summary text, under 150 words."
        )
        out = self._chat(
            [{"role": "system", "content": system}, {"role": "user", "content": user}],
            temperature=0.1, max_tokens=400,
        )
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

    def stream_chat(self, messages: list, *, temperature: float = 0.7, max_tokens: int = 2048):
        """Yield assistant text chunks for the active provider. Each provider self-heals:
        if streaming fails or yields nothing, it falls back to a single non-streamed chunk."""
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
            yield from self._stream_openai("https://api.openai.com/v1/chat/completions", headers, messages, temperature, max_tokens)
        elif self.provider == "openrouter":
            headers = {
                "Authorization": f"Bearer {self.or_key}",
                "Content-Type": "application/json",
                "HTTP-Referer": "https://praxis924.com",
                "X-Title": "Praxis924",
                "Accept": "text/event-stream",
            }
            yield from self._stream_openai("https://openrouter.ai/api/v1/chat/completions", headers, messages, temperature, max_tokens)
        elif self.provider == "nvidia":
            headers = {
                "Authorization": f"Bearer {self.nvidia_key}",
                "Content-Type": "application/json",
                "Accept": "text/event-stream",
            }
            yield from self._stream_openai("https://integrate.api.nvidia.com/v1/chat/completions", headers, messages, temperature, max_tokens)
        elif self.provider == "groq":
            headers = {
                "Authorization": f"Bearer {self.groq_key}",
                "Content-Type": "application/json",
                "User-Agent": "Mozilla/5.0 (compatible; Praxis924/1.0; +https://praxis924.local)",
                "Accept": "text/event-stream",
            }
            yield from self._stream_openai("https://api.groq.com/openai/v1/chat/completions", headers, messages, temperature, max_tokens)
        elif self.provider == "hf":
            headers = {"Authorization": f"Bearer {self.hf_token}", "Content-Type": "application/json"}
            yield from self._stream_openai("https://router.huggingface.co/v1/chat/completions", headers, messages, temperature, max_tokens)
        elif self.provider == "gemini":
            yield from self._stream_gemini(messages, temperature, max_tokens)
        else:
            out = self._chat(messages, temperature=temperature, max_tokens=max_tokens)
            if out:
                yield out

    def _stream_openai(self, url: str, headers: dict, messages: list, temperature: float, max_tokens: int):
        payload = {
            "model": self.model_name, "messages": messages,
            "temperature": temperature, "max_tokens": max_tokens, "stream": True,
        }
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
                        delta = json.loads(data)["choices"][0].get("delta", {}).get("content")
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

    def _stream_gemini(self, messages: list, temperature: float, max_tokens: int):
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
                if getattr(chunk, "text", None):
                    got_any = True
                    yield chunk.text
        except Exception as e:  # noqa: BLE001
            logger.warning("Gemini stream error: %s", e)
        if not got_any:
            out = self._query_gemini(messages, temperature=temperature, max_tokens=max_tokens)
            if out:
                yield out

    # ========================= Content editing ========================
    def optimize_content(self, raw_content: str, *, technology: str, framework: str, title: str) -> str:
        """Improve and restructure raw learning content into a clear, learner-friendly
        lesson. Returns optimized Markdown, or the raw content if no provider is configured."""
        system_prompt = (
            "You are an expert technical educator and content editor for a developer "
            "skill-practice platform. Improve the given learning content so it is "
            "accurate, well-structured, and easy to learn from.\n"
            "Guidelines:\n"
            "- Keep it technically correct and concise; fix errors and fill obvious gaps.\n"
            "- Use clear Markdown: headings, short paragraphs, bullet lists, and fenced "
            "code blocks with language hints.\n"
            "- Add a brief summary, key concepts, and at least one practical code example "
            "where relevant.\n"
            "- Do NOT invent unrelated topics. Stay within the provided subject.\n"
            "- Return ONLY the optimized Markdown content, with no surrounding commentary."
        )
        user_message = (
            f"Technology: {technology}\n"
            f"Framework/Library: {framework}\n"
            f"Lesson title: {title}\n\n"
            f"Raw content (YAML/source):\n{raw_content}"
        )
        if not self.available:
            logger.warning("optimize_content called without an LLM provider; returning raw content.")
            return raw_content
        return self._run_llm(system_prompt, user_message, temperature=0.4) or raw_content

    # ==================== Structured lesson generation ===================
    @staticmethod
    def _exclusions_block(exclusions) -> str:
        """A hard 'do not teach these' directive for section prompts. Empty when there are
        none. Kept identical between generate and improve so a rewrite can't reintroduce a
        topic the first draft correctly left out."""
        items = [e for e in (exclusions or []) if e and e.strip()]
        if not items:
            return ""
        return (
            "EXCLUSIONS — these topics are deliberately reserved for OTHER lessons and MUST NOT "
            "appear here, not even in passing, a comparison, a tip, or a 'you could also use…' "
            "aside. Do not name them, import them, or show their syntax: "
            + ", ".join(items)
            + ".\n\n"
        )

    @staticmethod
    def _version_block(pinned_version: str | None) -> str:
        """Version context for a research-grounded prompt. Empty when there is no pinned
        version, which keeps every seed-grounded prompt byte-identical to its pre-Phase-2
        form (the prompts are shared, and every Learning Path is currently dataset-less).

        ⚠️ The wording is "be consistent with", NOT "mention the version". A lesson that
        states a version its evidence never mentioned is worse than one that states none —
        it manufactures a specific, checkable claim out of nothing. The failure this fixes
        was never that the model ignored the pin: `generate_section` had no version argument
        at all, so the model was never told.
        """
        v = (pinned_version or "").strip()
        if not v:
            return ""
        return (
            f"VERSION — the source material below documents version {v}. Anything you state "
            "about behaviour, syntax, defaults or available options MUST be consistent with "
            f"{v} as the source shows it. Do not describe behaviour from a different version "
            "as if it were current, and do not assert a version number the source does not "
            "state.\n\n"
        )

    @staticmethod
    def _evidence_block(evidence_grounded: bool) -> str:
        """Fidelity instructions for a prompt whose source is RETRIEVED EVIDENCE rather than
        the lesson's own seed. Empty otherwise.

        ⚠️ Conditional, and that is the point. `generate_section` is shared by
        research-grounded and seed-grounded generation, and every Learning Path in the
        database is currently dataset-less — so an unconditional "follow the cited evidence"
        would reach 24 paths that have no evidence, where it is at best noise and at worst an
        invitation to invent citations. The caller passes the flag because only the caller
        knows whether evidence was actually used.

        The source arrives as `[CODE]` / `[WARNING]` / `[API]` … labelled blocks, so this can
        refer to those labels concretely instead of gesturing at "the source material".

        On the verbatim clause: the observed failure was the evidence saying
        `uv add "fastapi[standard]"` and the generated section writing `pip install fastapi
        uvicorn` three times. Both work; only one is what the cited source says, and a learner
        following the lesson otherwise diverges from the documentation it claims to rest on.
        This is prompt-side and therefore NOT guaranteed — it is measured by that probe, not
        enforced by a check, because evidence legitimately contains commands a given section
        should not use.
        """
        if not evidence_grounded:
            return ""
        return (
            "EVIDENCE — the source below is retrieved documentation, split into labelled "
            "blocks ([CODE], [EXAMPLE], [API], [WARNING], [BEST PRACTICE], [FACT]). Use it "
            "as the authority for this section:\n"
            "- Take concrete details from the evidence rather than from memory: reproduce "
            "commands, install syntax, decorators, function signatures and parameter names "
            "EXACTLY as the evidence writes them. Do not substitute a different tool or a "
            "generic equivalent that you consider interchangeable.\n"
            "- Prefer the evidence's own example over inventing one. When a [CODE] or "
            "[EXAMPLE] block shows the pattern this section teaches, build on that code.\n"
            "- Respect a [WARNING] block: if the evidence flags a pitfall relevant to this "
            "section, say so rather than dropping it.\n"
            "- Never cite, quote or name a source, URL or document. Attribution is handled "
            "outside the text you write.\n"
            "- If the evidence does not cover something this section needs, write it plainly "
            "from your own knowledge — do not present it as if the evidence said it.\n\n"
        )

    def generate_section(self, *, section_label: str, instructions: str, title: str, topic: str, source: str,
                          level: str = "basic", previously_written: str = "", exclusions=None,
                          pinned_version: str | None = None, evidence_grounded: bool = False):
        """Returns the section Markdown. In dev mode (no HF_TOKEN) returns a placeholder.
        When a provider IS configured but the call fails, returns None so the caller can
        mark the lesson failed instead of persisting placeholder content."""
        if not self.available:
            return (
                f"## {section_label}\n\n_{instructions}_\n\n"
                f"This section covers **{title}**{f' — {topic}' if topic else ''}, based on the source below. "
                f"Configure HF_TOKEN for AI-authored content.\n\n"
                f"```\n{(source or '').strip()[:600]}\n```"
            )
        system = (
            "You are an expert technical educator creating ONE lesson in a multi-lesson course for a "
            "developer skill-practice platform. Write clear, accurate, and SCANNABLE Markdown — a learner "
            "should be able to skim it and grasp the structure before reading a word closely."
        )
        anti_repeat_block = (
            f"Content already written for earlier sections of THIS SAME lesson — do NOT repeat the same "
            f"explanations, examples, or points; cover new ground only:\n{previously_written}\n\n"
        ) if previously_written else ""
        user = (
            f"Lesson: {title}\nTopic: {topic or '-'}\nLesson level: {level}\n\n"
            f"Write the **{section_label}** section.\n{instructions}\n\n"
            f"SCOPE — stay strictly within what this single lesson's title and level promise. This is one "
            f"lesson among many; do not front-load concepts, patterns, or full working applications that "
            f"belong to a *later* lesson. For example, a '{level}'-level lesson titled '{title}' should "
            "only exercise the exact mechanism named in the title (e.g. a single minimal route), never a "
            "complete CRUD app, database layer, or advanced validation unless the title itself says so. "
            "If the practical example needs setup steps (install, virtual env, run command, verify in "
            "browser), include those explicitly and concretely — don't skip straight to code.\n\n"
            "FORMATTING — this is not optional, dense walls of prose are a failure mode:\n"
            "- Break the section into short paragraphs of 2-4 sentences max. Never write a paragraph "
            "longer than 5 sentences.\n"
            "- Use `###` sub-headings to divide distinct ideas whenever the section covers more than one.\n"
            "- Prefer bullet or numbered lists over prose whenever you're listing steps, options, rules, "
            "or comparable items — numbered lists for sequential steps, bullets for unordered items.\n"
            "- **Bold** key terms, keywords, and the first time you name something important, so a skimmer's "
            "eye catches the vocabulary.\n"
            "- Put any code in fenced ```language code blocks, never inline paragraphs of code.\n"
            "- Prefer a short table over prose when comparing 3+ items across the same 2-3 attributes.\n"
            f"{_rich_formatting_guide(section_label)}\n"
            f"{anti_repeat_block}"
            f"{self._exclusions_block(exclusions)}"
            f"{self._evidence_block(evidence_grounded)}"
            f"{self._version_block(pinned_version)}"
            f"Base it strictly on this source material:\n{source or '(no source provided)'}\n\n"
            "Return ONLY the section content in Markdown — no preamble or headings beyond the content."
        )
        out = self._run_llm(system, user, temperature=0.5)
        return out if (out and out.strip()) else None  # None => hard failure (provider configured)

    def score_section(self, *, section_label: str, content: str, title: str = "", level: str = "basic") -> int:
        if not self.available:
            return 8  # fallback: assume acceptable so the loop ends
        system = (
            "You are a strict content-quality reviewer. Score the lesson section from 0 to 10 "
            "for accuracy, clarity, completeness, and usefulness. Also penalize scope creep: if the "
            "content covers concepts, patterns, or full applications more advanced than the lesson's "
            "own title/level (e.g. a 'getting started' lesson containing a full CRUD app or database "
            "code), score it below 7 regardless of how well-written it is. Also penalize poor formatting: "
            "if the section is a wall of long, undifferentiated paragraphs with no sub-headings, no bullet "
            "lists for steps/rules/options, and no bold key terms, score it below 7 even if the prose "
            "itself is accurate — it must be scannable, not just correct. Respond with ONLY the integer."
        )
        out = self._run_llm(
            system,
            f"Lesson title: {title or '-'}\nLesson level: {level}\nSection type: {section_label}\n\n"
            f"Content:\n{content}",
            temperature=0.0,
        )
        if not out:
            return 7
        m = re.search(r"\d+", out)
        if not m:
            return 7
        return max(0, min(10, int(m.group())))

    def improve_section(self, *, section_label: str, content: str, source: str, score: int,
                         title: str = "", level: str = "basic", exclusions=None,
                         pinned_version: str | None = None,
                         evidence_grounded: bool = False) -> str:
        if not self.available:
            return content
        system = (
            "You are an expert technical educator improving a lesson section. Fix inaccuracies, "
            "add missing depth, rein in scope creep (cut anything that belongs in a later lesson), "
            "and improve clarity and examples. Return ONLY the improved Markdown."
        )
        user = (
            f"Lesson title: {title or '-'}\nLesson level: {level}\nSection type: {section_label}\n"
            f"Current score: {score}/10 (target >= 7)\n\n"
            f"Current content:\n{content}\n\nSource material:\n{source or '(none)'}\n\n"
            f"{self._exclusions_block(exclusions)}"
            f"{self._evidence_block(evidence_grounded)}"
            f"{self._version_block(pinned_version)}"
            "Rewrite it to be significantly better, and make sure it stays scoped to exactly what this "
            "lesson's title promises — no borrowing content from later, more advanced lessons. Make it "
            "scannable: short paragraphs (2-4 sentences), `###` sub-headings between distinct ideas, "
            "bullet/numbered lists for steps or rules instead of prose, **bold** key terms, and code in "
            "fenced code blocks.\n"
            f"{_rich_formatting_guide(section_label)}"
        )
        return self._run_llm(system, user, temperature=0.5) or content

    def revise_section(self, *, section_label: str, content: str, instruction: str,
                       title: str, topic: str, source: str) -> str | None:
        """Rewrite an existing section following an admin's free-form instruction
        (e.g. "add more code examples", "make it beginner-friendly").

        Returns the revised Markdown, or None when no provider is configured OR the
        call fails — callers must treat None as "leave the section untouched"."""
        if not self.available:
            return None
        system = (
            "You are an expert technical educator revising a lesson section for a developer "
            "skill-practice platform. Apply the editor's instruction faithfully while keeping "
            "the content accurate and well-structured. Preserve anything the instruction "
            "doesn't ask to change. Keep it scannable: short paragraphs, `###` sub-headings between "
            "distinct ideas, bullet/numbered lists for steps or rules, **bold** key terms, and code in "
            "fenced code blocks. Return ONLY the revised section in Markdown — no preamble."
        )
        user = (
            f"Lesson: {title}\nTopic: {topic or '-'}\nSection: {section_label}\n\n"
            f"EDITOR'S INSTRUCTION:\n{instruction}\n\n"
            f"CURRENT SECTION CONTENT:\n{content}\n\n"
            f"Reference source material (stay consistent with it):\n{source or '(none)'}\n"
            f"{_rich_formatting_guide(section_label)}"
        )
        out = self._run_llm(system, user, temperature=0.5)
        return out if (out and out.strip()) else None

    def revise_exercise(self, *, kind: str, kind_label: str, question: str,
                        options: list | None, answer: str, solution: str,
                        instruction: str, title: str, topic: str, source: str,
                        lesson_content: str = "") -> dict | None:
        """AI-revise one exercise following an admin's free-form instruction
        (e.g. "make it harder", "fix the answer", "rewrite the distractors").

        Returns a dict with keys question/options/answer/solution, or None when no
        provider is configured OR the call fails — callers must treat None as
        "leave the exercise untouched"."""
        if not self.available:
            return None
        system = (
            "You are an expert exam author revising ONE practice exercise for a developer "
            "lesson. Apply the editor's instruction faithfully while keeping the exercise "
            "accurate, unambiguous, and answerable. Preserve anything the instruction does not "
            "ask you to change, and keep the same exercise type. Respond as STRICT JSON only — "
            "no markdown, no commentary."
        )
        opts_json = json.dumps(options or [])
        user = (
            f"Lesson: {title}\nTopic: {topic or '-'}\nExercise type: {kind_label}\n\n"
            f"EDITOR'S INSTRUCTION:\n{instruction}\n\n"
            f"CURRENT EXERCISE (JSON):\n"
            f'{{"question": {json.dumps(question)}, "options": {opts_json}, '
            f'"answer": {json.dumps(answer or "")}, "solution": {json.dumps(solution or "")}}}\n\n'
            f"Lesson content the learner read:\n{(lesson_content or '(none)')[:3000]}\n\n"
            f"Background source material:\n{source or '(none)'}\n\n"
            'Return a JSON object with keys: "question" (string), '
            '"options" (array of strings; non-empty ONLY for multiple-choice, else []), '
            '"answer" (string; for multiple-choice it MUST exactly match one of the options), '
            '"solution" (string explanation or calculation steps).'
        )
        out = self._run_llm(system, user, temperature=0.5)
        parsed = self._safe_json_dict(out)
        return parsed or None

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
        """Analyze generated lesson content to extract structured metadata (type, difficulty, objectives, skills, capabilities)."""
        if not self.available:
            return {
                "lesson_type": "theory",
                "difficulty": "beginner",
                "learning_objectives": ["Understand the core concept of the lesson"],
                "skills": ["conceptual"],
                "exercise_capabilities": ["mcq", "fill_blank"]
            }
        system = (
            "You are an expert curriculum metadata extractor. Analyze the given lesson content and "
            "extract structured pedagogical characteristics. Respond as STRICT JSON only matching the schema."
        )
        user = (
            f"Lesson Title: {title}\n\n"
            f"Lesson Content:\n{lesson_content[:3000]}\n\n"
            "Return a JSON object with exactly these keys:\n"
            '- "lesson_type" (string: one of "setup", "theory", "programming", "database", "algorithms")\n'
            '- "difficulty" (string: one of "beginner", "intermediate", "advanced")\n'
            '- "learning_objectives" (array of strings: 2-4 key learning objectives the student should master)\n'
            '- "skills" (array of strings: subset of ["conceptual", "procedural", "coding", "mathematical", "analytical"])\n'
            '- "exercise_capabilities" (array of strings: subset of ["mcq", "fill_blank", "calculation"] indicating what is logical and relevant to assess based on the content)\n\n'
            "Ensure 'calculation' is ONLY included in capabilities if the lesson requires actual numerical calculations or math. "
            "Ensure 'setup' is the lesson_type if the lesson details software installation, command configuration, or local setup."
        )
        out = self._run_llm(system, user, temperature=0.2)
        parsed = self._safe_json_dict(out)
        return parsed

    def generate_exercises(self, *, kind: str, kind_label: str, title: str, topic: str, source: str, count: int,
                            lesson_content: str = "", objective: str = "", avoid: list | None = None,
                            pinned_version: str | None = None,
                            evidence_grounded: bool = False,
                            anchor_hints: list | None = None) -> list | None:
        if not self.available:
            return self._fallback_exercises(kind, title, count)
        system = (
            "You are an expert exam author generating high-quality practice exercises for a "
            "developer lesson. Respond as STRICT JSON only — no markdown, no commentary."
        )
        objective_prompt = f"Specifically, target and evaluate the learning objective: '{objective}'." if objective else ""
        # Anti-repeat: slots are planned round-robin over a lesson's objectives, so several
        # slots legitimately share one objective. Without the list of questions already
        # written for this lesson, each such slot regenerates the SAME question from the same
        # inputs — a lesson ends up with 3 distinct questions triplicated. This block is the
        # exercise-side equivalent of the sections' `previously_written`.
        avoid_prompt = ""
        if avoid:
            joined = "\n".join(f"- {q}" for q in avoid if q)
            avoid_prompt = (
                "\nQuestions ALREADY written for this lesson — you MUST ask about different "
                "aspects, values, or operators; do not paraphrase or re-ask any of these:\n"
                f"{joined}\n"
            )
        # Deterministic anchor list. The existing "prefer 'Which decorator/command does Y?'"
        # instruction was measured as insufficient on its own: the model obligingly wrote
        # "Which command is used to receive a body from a PUT request?" — the preferred SHAPE
        # around a generic subject. It cannot anchor on a concrete detail it was never shown a
        # list of, so the caller extracts the anchors from the evidence and names them here.
        # This is not a stronger plea; the candidate set is computed, and the same set is what
        # the deterministic gate checks the result against.
        anchor_prompt = ""
        hints = [str(h) for h in (anchor_hints or []) if str(h).strip()][:14]
        if evidence_grounded and hints:
            anchor_prompt = (
                "\nANCHOR — every question MUST turn on at least one of these exact items "
                "taken from the source material, and the item must appear in the question or "
                "its correct answer:\n"
                + "\n".join(f"- {h}" for h in hints)
                + "\nA question that names only the lesson's own subject (its language, "
                  "library, or headline class) is answerable from the lesson title alone and "
                  "will be rejected, however it is phrased.\n"
            )
        user = (
            f"Lesson: {title}\nTopic: {topic or '-'}\n\n"
            f"Generate exactly {count} {kind_label} exercises that test what THIS lesson actually taught — "
            "the specific commands, decorators, syntax, or steps shown below — not generic textbook "
            "definitions a learner could answer without ever reading the lesson (avoid questions like "
            f"'What is X?'; prefer 'Which decorator/command/line does Y?').\n"
            f"{objective_prompt}\n"
            f"{anchor_prompt}"
            f"{avoid_prompt}\n"
            f"Lesson content the learner just read:\n{(lesson_content or '(none)')[:3000]}\n\n"
            f"Background source material:\n{source or '(none)'}\n\n"
            f"{self._evidence_block(evidence_grounded)}"
            f"{self._version_block(pinned_version)}"
            'Return a JSON array. Each item must have keys: "question" (string), '
            '"options" (array of strings; non-empty ONLY for multiple-choice, else []), '
            '"answer" (string), "solution" (string explanation or calculation steps).'
        )
        # No cache: exercises want variety, and a cached empty/invalid item would defeat
        # the per-slot retry (see _chat's use_cache note).
        out = self._run_llm(system, user, temperature=0.6, use_cache=False)
        if out is None:
            return None  # genuine provider failure — caller should fail/re-run the lesson
        # Provider answered but the output was empty/unparseable/all-wrapper: return [] (NOT
        # None) so the caller retries this ONE slot instead of failing the whole lesson. One
        # bad response must not zero out a lesson's 10 exercises.
        return self._coerce_exercise_items(self._safe_json_list(out))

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
        """Extract the key technical terms this lesson introduces, with a one-sentence
        definition each — powers the "hover for definition" badges on first mention.
        Best-effort: unlike section/exercise generation, returns [] (never None/raises)
        on any failure so a glossary hiccup can never fail the whole lesson."""
        if not self.available or not (lesson_content or "").strip():
            return []
        system = (
            "You extract a short glossary of key technical terms from a lesson. "
            "Respond as STRICT JSON only — no markdown, no commentary."
        )
        user = (
            f"Lesson: {title}\n\n"
            f"Lesson content:\n{lesson_content[:4000]}\n\n"
            f"Pick up to {max_terms} of the most important technical terms this lesson introduces or relies "
            "on (skip generic words a developer already knows, e.g. 'function' or 'variable', unless this "
            "lesson specifically redefines them). For each, write ONE short, precise sentence a learner can "
            "understand without re-reading the lesson.\n\n"
            'Return a JSON array. Each item must have keys: "term" (string, exactly as it appears in the '
            'lesson, e.g. "Dependency Injection"), "definition" (string, one sentence).'
        )
        out = self._run_llm(system, user, temperature=0.3)
        parsed = self._safe_json_list(out)
        if not parsed:
            return []
        return [
            {"term": str(item.get("term", "")).strip(), "definition": str(item.get("definition", "")).strip()}
            for item in parsed
            if isinstance(item, dict) and str(item.get("term", "")).strip() and str(item.get("definition", "")).strip()
        ]

    def review_lesson(self, *, title: str, topic: str, level: str, lesson_content: str) -> dict | None:
        """Independent whole-lesson quality review — ONE structured-JSON call,
        deliberately separate from the per-section self-review loop that runs
        during generation (that loop asks the writer to grade itself; this one
        scores the finished lesson end-to-end).

        Returns {"scores": {accuracy, pedagogy, completeness, beginner_friendly},
        "findings": [{severity, area, note, confidence}], "suggestions":
        [{issue, recommendation, priority}]}, scores clamped to 0-10 and
        confidence to 0-1. Routes to REVIEW_LLM_PROVIDER when configured
        (operator-chosen independent reviewer, no failover), else the normal
        `_chat()` failover chain. Dev fallback (no provider at all) returns a
        deterministic placeholder; a configured-but-failed call returns None so
        the review step can record `review_status="failed"`."""
        if not self.available:
            return {
                "scores": {"accuracy": 8, "pedagogy": 8, "completeness": 8, "beginner_friendly": 8},
                "findings": [],
                "suggestions": [{
                    "issue": "No LLM provider configured — placeholder review.",
                    "recommendation": "Set GROQ_API_KEY / GEMINI_API_KEY / HF_TOKEN for a real AI review.",
                    "priority": "low",
                }],
            }
        system = (
            "You are an independent lesson-quality reviewer for a developer learning platform. "
            "You did NOT write this lesson — audit it critically and impartially. "
            "Score each dimension 0-10 and report concrete findings. "
            "Respond as STRICT JSON only — no markdown, no commentary."
        )
        user = (
            f"Lesson title: {title}\nTopic: {topic or '-'}\nDeclared level: {level}\n\n"
            f"Full lesson content:\n{lesson_content}\n\n"
            "Return a JSON object with exactly these keys:\n"
            '- "scores": object with integer/decimal values 0-10 for "accuracy" (technically correct, '
            'no hallucinated APIs/facts), "pedagogy" (well-structured teaching: motivation, examples, '
            'progression), "completeness" (covers what the title/level promises, no obvious gaps), '
            'and "beginner_friendly" (approachable at the declared level, jargon explained)\n'
            '- "findings": array (empty if none) of {"severity": "high"|"medium"|"low", '
            '"area": "accuracy"|"pedagogy"|"completeness"|"beginner_friendly", '
            '"note": string (specific, quotable problem), '
            '"confidence": number 0-1 (how certain you are this is a real problem)}\n'
            '- "suggestions": array (empty if none) of {"issue": string, "recommendation": string, '
            '"priority": "high"|"medium"|"low"}\n\n'
            "Report only genuine problems — do not invent findings to fill the array."
        )
        messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        forced = (settings.REVIEW_LLM_PROVIDER or "").strip().lower()
        queries = {
            "openai": self._query_openai,
            "openrouter": self._query_openrouter,
            "nvidia": self._query_nvidia,
            "groq": self._query_groq,
            "gemini": self._query_gemini,
            "hf": self._query_huggingface,
        }
        if forced in queries:
            out = queries[forced](messages, temperature=0.2, max_tokens=2048)
        else:
            out = self._chat(messages, temperature=0.2, max_tokens=2048)
        parsed = self._safe_json_dict(out)
        raw_scores = parsed.get("scores")
        if not isinstance(raw_scores, dict):
            return None  # hard failure — provider configured but no usable review

        def _clamp(value, lo, hi, default):
            try:
                return max(lo, min(hi, float(value)))
            except (TypeError, ValueError):
                return default

        scores = {
            dim: _clamp(raw_scores.get(dim), 0.0, 10.0, 5.0)
            for dim in ("accuracy", "pedagogy", "completeness", "beginner_friendly")
        }
        findings = []
        for f in parsed.get("findings") or []:
            if not isinstance(f, dict) or not str(f.get("note", "")).strip():
                continue
            findings.append({
                "severity": str(f.get("severity", "medium")).strip().lower() or "medium",
                "area": str(f.get("area", "accuracy")).strip().lower() or "accuracy",
                "note": str(f["note"]).strip(),
                "confidence": _clamp(f.get("confidence"), 0.0, 1.0, 0.5),
            })
        suggestions = []
        for s in parsed.get("suggestions") or []:
            if not isinstance(s, dict) or not str(s.get("recommendation", "")).strip():
                continue
            suggestions.append({
                "issue": str(s.get("issue", "")).strip(),
                "recommendation": str(s["recommendation"]).strip(),
                "priority": str(s.get("priority", "medium")).strip().lower() or "medium",
            })
        return {"scores": scores, "findings": findings, "suggestions": suggestions}

    def review_exercises(self, *, title: str, topic: str, lesson_content: str,
                         exercises: list) -> list | None:
        """Grade a lesson's exercises for ANSWER CORRECTNESS against the lesson
        itself (backlog B7). Sections have had a scored review loop since day one;
        exercises had none, so a confidently wrong answer key shipped silently —
        FastAPI Path 1 taught Flask path-converter syntax as the correct FastAPI
        form, contradicting its own lesson body.

        ONE call for the whole lesson, never one per exercise: at ~10 exercises a
        per-item call would multiply every lesson's quota cost by 10 and put free
        tiers into 429 territory, which is the platform's most common failure.

        Returns a list of {"index": int, "verdict": "ok"|"wrong"|"ambiguous",
        "note": str} — one entry per flagged exercise (a clean lesson returns []).
        Returns None when no provider is configured or the call fails; callers
        must treat None as "keep everything", never as "reject everything"."""
        if not self.available or not exercises:
            return None
        system = (
            "You are an independent exam-quality auditor. You did NOT write these "
            "questions. For each one decide whether the marked answer is actually "
            "correct FOR THE TECHNOLOGY TAUGHT, and whether exactly one option is "
            "correct. Judge against real-world correctness first and the lesson text "
            "second — if the lesson itself is wrong, the answer is still wrong. "
            "Respond as STRICT JSON only — no markdown, no commentary."
        )
        listing = []
        for i, ex in enumerate(exercises):
            options = ex.get("options") or []
            listing.append(
                f'{i}. Q: {ex.get("question", "")}\n'
                f'   OPTIONS: {json.dumps([str(o) for o in options])}\n'
                f'   MARKED ANSWER: {ex.get("answer", "")}'
            )
        user = (
            f"Lesson: {title}\nTopic: {topic or '-'}\n\n"
            f"Lesson content the learner read:\n{(lesson_content or '(none)')[:3000]}\n\n"
            f"EXERCISES TO AUDIT:\n" + "\n\n".join(listing) + "\n\n"
            'Return a JSON object with one key "verdicts": an array containing an entry ONLY for '
            'exercises that have a problem. Each entry is {"index": <the number above>, '
            '"verdict": "wrong" (the marked answer is factually incorrect, or a different option '
            'is the correct one) or "ambiguous" (more than one option is correct, or the question '
            'cannot be answered from its options), "note": "<one specific sentence>"}.\n'
            "Return an empty array if every exercise is sound. Do NOT invent problems — flag only "
            "what you are confident about, and never flag an exercise merely for being easy."
        )
        messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        forced = (settings.REVIEW_LLM_PROVIDER or "").strip().lower()
        queries = {
            "openai": self._query_openai,
            "openrouter": self._query_openrouter,
            "nvidia": self._query_nvidia,
            "groq": self._query_groq,
            "gemini": self._query_gemini,
            "hf": self._query_huggingface,
        }
        if forced in queries:
            out = queries[forced](messages, temperature=0.1, max_tokens=1536)
        else:
            out = self._chat(messages, temperature=0.1, max_tokens=1536)
        parsed = self._safe_json_dict(out)
        raw = parsed.get("verdicts")
        if raw is None:
            # The house JSON pitfall: the model wraps or renames the array. Accept a
            # bare list, or the only NON-EMPTY list-valued key present, before giving
            # up. A renamed key holding an empty list is not evidence the lesson is
            # clean — it is indistinguishable from malformed output, so it falls
            # through to None ("could not audit") rather than a false all-clear.
            if isinstance(parsed, list):
                raw = parsed
            else:
                lists = [v for v in parsed.values() if isinstance(v, list) and v]
                raw = lists[0] if len(lists) == 1 else None
        if not isinstance(raw, list):
            return None  # provider configured but no usable audit — keep everything

        verdicts = []
        for entry in raw:
            if not isinstance(entry, dict):
                continue
            try:
                index = int(entry.get("index"))
            except (TypeError, ValueError):
                continue
            if not 0 <= index < len(exercises):
                continue
            verdict = str(entry.get("verdict", "")).strip().lower()
            if verdict not in ("wrong", "ambiguous"):
                continue
            verdicts.append({
                "index": index,
                "verdict": verdict,
                "note": str(entry.get("note", "")).strip(),
            })
        return verdicts

    def classify_technology(self, *, name: str, description: str = "", existing_names: list[str] | None = None) -> dict | None:
        """Advisory taxonomy classification — is `name` a top-level Technology, or
        should it nest under an existing one as a Framework/Library? ONE structured
        call, only invoked on a taxonomy-table miss. Returns {"kind":
        "technology"|"framework"|"library", "parent_name": str|None, "confidence":
        0-1, "reason": str}. Without any provider returns None so the caller advises
        nothing (never blocks creation)."""
        if not self.available:
            return None
        existing = ", ".join(sorted(existing_names or [])) or "(none yet)"
        system = (
            "You classify software technologies for a learning-platform catalog. "
            "A 'technology' is a language/platform/runtime (e.g. Python, JavaScript). "
            "A 'framework' or 'library' builds ON TOP of a technology (e.g. FastAPI on "
            "Python, React on JavaScript) and should nest under it, not stand alone. "
            "Respond as STRICT JSON only — no markdown, no commentary."
        )
        user = (
            f"Name to classify: {name}\nDescription: {description or '-'}\n"
            f"Existing top-level technologies in the catalog: {existing}\n\n"
            "Return a JSON object with exactly these keys:\n"
            '- "kind": "technology" | "framework" | "library"\n'
            '- "parent_name": the technology it belongs under (string), or null if it '
            "is itself a top-level technology. Prefer an existing catalog name when one fits.\n"
            '- "confidence": number 0-1\n'
            '- "reason": one short sentence justifying the classification'
        )
        messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        parsed = self._safe_json_dict(self._chat(messages, temperature=0.1, max_tokens=512))
        kind = str(parsed.get("kind", "")).strip().lower()
        if kind not in {"technology", "framework", "library"}:
            return None  # unusable output — advise nothing
        raw_parent = parsed.get("parent_name")
        parent_name = str(raw_parent).strip() if raw_parent else None
        try:
            confidence = max(0.0, min(1.0, float(parsed.get("confidence"))))
        except (TypeError, ValueError):
            confidence = 0.5
        return {
            "kind": kind,
            "parent_name": parent_name or None,
            "confidence": confidence,
            "reason": str(parsed.get("reason", "")).strip() or None,
        }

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
            SYLLABUS_DESIGNER,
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
            LEARNING_PATH_DESIGNER,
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
            CURRICULUM_DESIGNER,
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
                return f"{line} — typically around {rng} learning paths (guidance, not a quota)"
            return line

        rendered_existing = (
            "\n".join(_render(d) for d in existing)
            if existing else "(none yet — propose the full structure)"
        )
        out = self._run_prompt(
            CURRICULUM_PLANNER,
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
            LESSON_PLANNER,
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
            CURRICULUM_GAP_REVIEWER, technology=technology, target_role=target_role or "-", path_lines=path_lines,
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
            CURRICULUM_GRANULARITY_REVIEWER, technology=technology, target_role=target_role or "-", path_lines=path_lines,
        )
        envelope = self._safe_json_dict(out)
        raw = envelope.get("roadmap") if isinstance(envelope.get("roadmap"), list) else None
        if not raw:
            return []
        return self._map_roadmap_paths(raw)

    def arrange_lessons(self, *, subject: str, lessons: list) -> dict:
        """Reorder EXISTING lessons into the best basics→advanced learning sequence.
        `lessons` is a list of {id, title, topic, level}. Returns
        {"order": [id, ...], "rationale": str}. Never invents or drops lessons — the
        returned order is filtered to known ids and missing ids are appended unchanged."""
        known_ids = [str(l["id"]) for l in lessons]

        def _result(order, rationale=None):
            # Keep only known ids (de-duped), then append any the model left out.
            seen, clean = set(), []
            for cid in order:
                cid = str(cid)
                if cid in known_ids and cid not in seen:
                    seen.add(cid)
                    clean.append(cid)
            clean.extend(cid for cid in known_ids if cid not in seen)
            return {"order": clean, "rationale": rationale}

        if not self.available or len(lessons) < 2:
            return _result(known_ids, "AI unavailable — kept the current order." if not self.available else None)

        system = (
            "You are an expert curriculum designer. Re-sequence an EXISTING set of lessons "
            "into the best learning order (prerequisites and fundamentals first, advanced last). "
            "Do NOT invent, rename, merge, or drop lessons. Respond as STRICT JSON only."
        )
        catalog = "\n".join(
            f'- id={l["id"]} | title="{l.get("title","")}" | topic="{l.get("topic","") or ""}" | level={l.get("level","")}'
            for l in lessons
        )
        user = (
            f"Subject: {subject}\n\nLessons (unordered):\n{catalog}\n\n"
            'Return JSON: {"order": [<lesson id>, ...], "rationale": "<one short sentence>"}. '
            "The `order` array MUST contain every id exactly once, in the recommended teaching order."
        )
        out = self._run_llm(system, user, temperature=0.2)
        parsed = self._safe_json_list(out)
        obj = parsed[0] if parsed and isinstance(parsed[0], dict) else {}
        order = obj.get("order") if isinstance(obj.get("order"), list) else known_ids
        rationale = obj.get("rationale") if isinstance(obj.get("rationale"), str) else None
        return _result(order, rationale)

    def restructure_syllabus(self, *, subject: str, lessons: list, feedback: str,
                             max_lessons: int = 50) -> dict | None:
        """Restructure an EXISTING syllabus according to external reviewer feedback
        (e.g. a critique from another AI tool). Returns
        {"rationale": str, "lessons": [{"id": <existing id or null>, "title", "topic",
        "level", "summary"}]} in the recommended teaching order — where an item with
        an id keeps/renames that existing lesson, an item without id is a NEW lesson,
        and existing ids omitted from the list are to be REMOVED.

        Returns None when no provider is configured or the output is unusable —
        callers must not touch the syllabus in that case."""
        if not self.available:
            return None
        system = (
            "You are an expert curriculum designer revising a course syllabus based on "
            "reviewer feedback. Apply the feedback faithfully: merge, rename, add, remove "
            "and reorder lessons as it recommends. Reuse existing lessons (by id) whenever "
            "a planned lesson matches or extends one — only omit an id when the lesson "
            "should be deleted, and only add id-less items for genuinely new lessons. "
            "Respond as STRICT JSON only — no markdown, no commentary."
        )
        catalog = "\n".join(
            f'- id={l["id"]} | title="{l.get("title", "")}" | topic="{l.get("topic", "") or ""}" | level={l.get("level", "")}'
            for l in lessons
        )
        user = (
            f"Subject: {subject}\n\nCURRENT LESSONS (in current order):\n{catalog}\n\n"
            f"REVIEWER FEEDBACK TO APPLY:\n{feedback}\n\n"
            "Return JSON: {\"rationale\": \"<2-3 sentences summarising the changes>\", "
            "\"lessons\": [{\"id\": \"<existing lesson id, or null for a new lesson>\", "
            "\"title\": \"<final lesson title>\", \"topic\": \"<short topic>\", "
            "\"level\": \"basic|intermediate|advanced\", "
            "\"summary\": \"<one-line description of what the lesson covers>\"}]}.\n"
            f"The lessons array is the COMPLETE final syllabus in teaching order (max {max_lessons} items). "
            "If the feedback proposes a specific final lesson list, follow it closely."
        )
        out = self._run_llm(system, user, temperature=0.3)
        parsed = self._safe_json_list(out)
        obj = parsed[0] if parsed and isinstance(parsed[0], dict) else None
        if not obj or not isinstance(obj.get("lessons"), list) or not obj["lessons"]:
            return None
        return obj

    # ====================== Coding challenge + grader =====================
    # Lesson level → LeetCode-style difficulty pill.
    _DIFFICULTY_BY_LEVEL = {"basic": "Easy", "intermediate": "Medium", "advanced": "Hard"}

    def generate_challenge_list(
        self, *, title: str, topic: str, source: str, level: str = "basic", strict: bool = False,
    ) -> list[dict]:
        """Propose a set of small coding-challenge questions for a lesson. Returns a list of
        {title, difficulty, topics, blurb} summaries — the full problem is generated when the
        learner picks one. Falls back to a single generic stub when no LLM provider is
        configured; with strict=True a failed/unavailable generation returns [] instead, so
        callers persisting the result never store placeholder junk."""
        difficulty = self._DIFFICULTY_BY_LEVEL.get((level or "basic").lower(), "Easy")

        def _fallback():
            if strict:
                return []
            return [{
                "title": f"Practice: {title}",
                "difficulty": difficulty,
                "topics": [t for t in [topic] if t],
                "blurb": f'A hands-on exercise covering the key idea of "{title}".',
            }]
        if not self.available:
            return _fallback()
        system = (
            "You are an expert programming instructor and competitive-programming problem setter. "
            "Propose a set of small, self-contained coding challenges (each solvable in <30 lines of "
            "Python) that reinforce the lesson. Respond as STRICT JSON only."
        )
        user = (
            f"Lesson: {title}\nTopic: {topic or '-'}\nLevel: {level} (base difficulty: {difficulty})\n\n"
            f"Base them on this lesson material:\n{(source or '')[:2000]}\n\n"
            "Return a JSON array of 5-6 objects, ordered easiest first, each with:\n"
            '- "title": short problem title\n'
            '- "difficulty": one of "Easy","Medium","Hard"\n'
            '- "topics": array of 1-3 short topic tags\n'
            '- "blurb": one sentence describing what the problem asks (no examples, no code)'
        )
        parsed = self._safe_json_list(self._run_llm(system, user, temperature=0.6))
        items: list[dict] = []
        for obj in parsed or []:
            if not isinstance(obj, dict):
                continue
            q_title = str(obj.get("title") or "").strip()
            if not q_title:
                continue
            diff = str(obj.get("difficulty") or difficulty).strip().capitalize()
            if diff not in ("Easy", "Medium", "Hard"):
                diff = difficulty
            topics = obj.get("topics")
            topics = [str(x).strip() for x in topics if str(x).strip()] if isinstance(topics, list) else []
            items.append({
                "title": q_title,
                "difficulty": diff,
                "topics": topics or ([topic] if topic else []),
                "blurb": str(obj.get("blurb") or "").strip(),
            })
        return items or _fallback()

    def generate_coding_challenge(
        self, *, title: str, topic: str, source: str, level: str = "basic",
        focus_title: str | None = None, focus_difficulty: str | None = None,
        focus_hint: str | None = None, strict: bool = False,
    ) -> dict | None:
        """Design a LeetCode-style, self-contained coding challenge for a lesson. Returns
        {title, description, starting_code, difficulty, topics, examples, constraints, hints,
        follow_up}. When `focus_*` is set (a question picked from generate_challenge_list), the
        problem is built for that specific question. Falls back to a generic stub when no LLM
        provider is configured; with strict=True a failed/unavailable generation returns None
        instead, so callers persisting the result never store placeholder junk."""
        difficulty = self._DIFFICULTY_BY_LEVEL.get((level or "basic").lower(), "Easy")
        if focus_difficulty and focus_difficulty.strip().capitalize() in ("Easy", "Medium", "Hard"):
            difficulty = focus_difficulty.strip().capitalize()

        def _fallback():
            if strict:
                return None
            return {
                "title": focus_title or f"Practice: {title}",
                "description": (
                    f"Write a Python function that demonstrates a key idea from \"{title}\". "
                    "Configure an LLM provider for a lesson-specific challenge."
                ),
                "starting_code": "def solution():\n    # Your code here\n    pass\n",
                "difficulty": difficulty,
                "topics": [t for t in [topic] if t],
                "examples": [],
                "constraints": [],
                "hints": [],
                "follow_up": None,
            }
        if not self.available:
            return _fallback()
        system = (
            "You are an expert programming instructor and competitive-programming problem setter. "
            "Design ONE small, self-contained coding challenge (solvable in <30 lines) that reinforces "
            "the lesson, formatted like a LeetCode problem. Respond as STRICT JSON only."
        )
        user = (
            f"Lesson: {title}\nTopic: {topic or '-'}\nLevel: {level} (difficulty: {difficulty})\n\n"
            f"Base it on this lesson material:\n{(source or '')[:2000]}\n\n"
            "Return a JSON object with these keys:\n"
            '- "title": short problem title\n'
            f'- "difficulty": one of "Easy","Medium","Hard" (prefer "{difficulty}")\n'
            '- "topics": array of 1-3 short topic tags\n'
            '- "description": clear problem statement — the function name to write, its parameters, '
            "and expected behaviour (Markdown allowed, no example/constraint blocks here)\n"
            '- "examples": array of 1-3 objects {"input": str, "output": str, "explanation": str}\n'
            '- "constraints": array of short constraint strings (e.g. "1 <= n <= 1000")\n'
            '- "hints": array of 1-3 progressively-revealing hint strings\n'
            '- "starting_code": Python boilerplate with the empty function signature and a `pass`\n'
            '- "follow_up": optional one-line follow-up question, or "" if none'
        )
        if focus_title:
            user += (
                f'\n\nThe challenge MUST be this specific problem (already shown to the learner): '
                f'"{focus_title}"{f" — {focus_hint}" if focus_hint else ""}. '
                f'Keep the title exactly "{focus_title}" and difficulty "{difficulty}".'
            )
        parsed = self._safe_json_list(self._run_llm(system, user, temperature=0.5))
        obj = parsed[0] if parsed and isinstance(parsed[0], dict) else {}
        if not obj.get("description"):
            return _fallback()

        def _str_list(val) -> list[str]:
            if not isinstance(val, list):
                return []
            return [str(x).strip() for x in val if str(x).strip()]

        examples = []
        if isinstance(obj.get("examples"), list):
            for ex in obj["examples"]:
                if not isinstance(ex, dict):
                    continue
                inp, out = ex.get("input"), ex.get("output")
                if inp is None and out is None:
                    continue
                expl = ex.get("explanation")
                examples.append({
                    "input": str(inp if inp is not None else ""),
                    "output": str(out if out is not None else ""),
                    "explanation": str(expl).strip() if expl else None,
                })

        diff = str(obj.get("difficulty") or difficulty).strip().capitalize()
        if diff not in ("Easy", "Medium", "Hard"):
            diff = difficulty
        follow = str(obj.get("follow_up") or "").strip() or None

        return {
            "title": focus_title or str(obj.get("title") or f"Practice: {title}"),
            "description": str(obj["description"]),
            "starting_code": str(obj.get("starting_code") or "def solution():\n    pass\n"),
            "difficulty": diff,
            "topics": _str_list(obj.get("topics")) or ([topic] if topic else []),
            "examples": examples,
            "constraints": _str_list(obj.get("constraints")),
            "hints": _str_list(obj.get("hints")),
            "follow_up": follow,
        }

    def grade_code(self, *, challenge: str, code: str) -> dict:
        """AI-grade a code submission against a challenge. Returns
        {"passed": bool, "feedback": str, "scores": {"correctness","complexity","style"} | None}.
        Scores are 0-100 sub-scores mirroring how a real interview debrief is broken down."""
        if not self.available:
            return {
                "passed": False, "scores": None,
                "feedback": "AI grader unavailable — configure an LLM provider to get live feedback.",
            }
        system = (
            "You are a strict but encouraging code reviewer for a learning platform. Evaluate the "
            "submission against the FULL problem (statement, examples, and constraints) for "
            "correctness, time/space complexity, and Python style (PEP 8). Respond as STRICT JSON only."
        )
        user = (
            f"Challenge:\n{challenge}\n\nSubmitted code:\n```python\n{code}\n```\n\n"
            "Return a JSON object:\n"
            '{"passed": <true only if it correctly solves the challenge including edge cases>,\n'
            ' "scores": {"correctness": <0-100>, "complexity": <0-100 efficiency vs the optimal approach>, '
            '"style": <0-100 PEP 8 / readability>},\n'
            ' "feedback": "<concise review: what is right, what is wrong or missing, and one concrete improvement>"}'
        )
        parsed = self._safe_json_list(self._run_llm(system, user, temperature=0.2))
        obj = parsed[0] if parsed and isinstance(parsed[0], dict) else {}
        if "feedback" not in obj:
            return {"passed": False, "scores": None, "feedback": "Could not grade the submission. Please try again."}

        def _clamp(val) -> int | None:
            try:
                return max(0, min(100, int(val)))
            except (TypeError, ValueError):
                return None

        scores = None
        raw = obj.get("scores")
        if isinstance(raw, dict):
            clamped = {k: _clamp(raw.get(k)) for k in ("correctness", "complexity", "style")}
            if all(v is not None for v in clamped.values()):
                scores = clamped
        return {"passed": bool(obj.get("passed")), "scores": scores, "feedback": str(obj["feedback"])}

    # ========================= Mock interview ============================
    def interview_question(self, *, subject: str, level: str, history: list, qnum: int, total: int) -> str:
        """Produce the next interviewer question. `history` is a list of
        {"role": "user"|"assistant", "content": str}."""
        if not self.available:
            return f"(Question {qnum}/{total}) Explain a core concept of {subject} at a {level} level."
        system = (
            f"You are a senior technical interviewer conducting a {level}-level interview on {subject}. "
            f"Ask ONE focused question at a time (question {qnum} of {total}). Build progressively on the "
            "candidate's previous answers. Ask ONLY the question — no preamble, no commentary, no scoring."
        )
        messages = [{"role": "system", "content": system}]
        for m in history:
            role = "user" if m.get("role") == "user" else "assistant"
            messages.append({"role": role, "content": m["content"]})
        if not history:
            messages.append({"role": "user", "content": "Begin the interview with your first question."})
        else:
            messages.append({"role": "user", "content": "Ask your next question."})
        return self._chat(messages, temperature=0.6) or (
            f"(Question {qnum}/{total}) Tell me more about {subject}."
        )

    def interview_evaluate(self, *, subject: str, level: str, history: list) -> dict:
        """Score a finished interview. Returns {"score": int 0-100, "feedback": str}."""
        transcript = "\n".join(
            f'{"Candidate" if m.get("role") == "user" else "Interviewer"}: {m["content"]}'
            for m in history
        )
        if not self.available:
            return {"score": 0, "feedback": "AI evaluation unavailable — configure an LLM provider."}
        system = (
            f"You are evaluating a {level}-level {subject} interview. Assess conceptual depth, "
            "correctness, and communication. Respond as STRICT JSON only."
        )
        user = (
            f"Transcript:\n{transcript}\n\n"
            'Return a JSON object: {"score": <integer 0-100>, "feedback": "<a few sentences: strengths, '
            'gaps, and concrete advice>"}.'
        )
        parsed = self._safe_json_list(self._run_llm(system, user, temperature=0.2))
        obj = parsed[0] if parsed and isinstance(parsed[0], dict) else {}
        try:
            score = max(0, min(100, int(obj.get("score", 0))))
        except (TypeError, ValueError):
            score = 0
        return {"score": score, "feedback": str(obj.get("feedback") or "No feedback produced.")}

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
        """Generate a goal-aware learning roadmap as a JSON string (uses the
        standard provider chain via _chat: Groq -> NVIDIA -> Gemini -> HF)."""
        weeks = max(2, min(int(timeline_weeks or 4), 12))

        # Tailor the framing to *why* the learner is here.
        goal_briefs = {
            "interview_prep": (
                "The learner is preparing for technical interviews. Emphasize data structures & "
                "algorithms, system design, problem-solving patterns, and behavioral prep. "
                "Use task types like 'Algorithm', 'System Design', 'Coding', 'Behavioral'."
            ),
            "skill_enhancement": (
                "The learner wants to deepen mastery of their chosen technology. Emphasize core "
                "concepts, hands-on practice, and best practices, basics -> advanced. "
                "Use task types like 'Theory', 'Coding', 'Patterns', 'Project'."
            ),
            "job_switch": (
                "The learner is switching into a new technology/role. Start from fundamentals of the "
                "target stack and ramp quickly to job-ready skills, with practical projects. "
                "Use task types like 'Theory', 'Coding', 'Project', 'Patterns'."
            ),
            "certification": (
                "The learner is preparing for a certification/exam. Organize around the exam syllabus, "
                "with focused study units and practice questions. "
                "Use task types like 'Theory', 'Practice', 'Mock Exam'."
            ),
        }
        brief = goal_briefs.get(goal, goal_briefs["skill_enhancement"])

        system_prompt = (
            "You are an expert technical curriculum designer. "
            f"Generate a highly-tailored {weeks}-week learning roadmap.\n"
            f"{brief}\n"
            "Format the output strictly as a JSON array of Weeks. Do NOT include markdown code fences. "
            "Return only the raw JSON.\n"
            "Schema:\n"
            "[\n"
            "  {\n"
            "    \"id\": \"week-1\",\n"
            "    \"title\": \"Week 01: Week Title\",\n"
            "    \"subtitle\": \"Focus Area Subtitle\",\n"
            "    \"status\": \"active\",\n"
            "    \"tasks\": [\n"
            "      { \"id\": \"w1-t1\", \"title\": \"Task Title\", \"type\": \"Theory\", \"status\": \"pending\", \"tag\": \"Optional short tag\" }\n"
            "    ]\n"
            "  }\n"
            "]\n"
            f"Produce exactly {weeks} weeks with 2-4 tasks each. The first week status must be 'active' "
            "and all subsequent weeks 'locked'. Every task status must start as 'pending'.\n"
            "Customize based on: "
            f"Goal: {goal}; Target Role: {role}; Primary Track: {track or 'general'}; "
            f"Experience: {experience}; Focus Areas: {focus or 'balanced'}; Known Skills: {skills}."
        )
        if not self.available:
            return ""
        return self._chat(
            [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": "Create the roadmap as raw JSON."},
            ],
            temperature=0.6,
            max_tokens=2048,
        ) or ""


llm_service = LLMService()
