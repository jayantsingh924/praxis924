# Praxis924 — LangChain provider singleton.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
#
# Same provider priority as llm_service.py: Groq → Gemini → HuggingFace.
# Import `lc_llm` anywhere to get a ready-to-use ChatModel.

import logging
from langchain_core.language_models.chat_models import BaseChatModel

logger = logging.getLogger("Praxis924.LangChain")


def _build_llm() -> BaseChatModel | None:
    """Instantiate the highest-priority available provider."""
    from app.core.config import settings

    if settings.GROQ_API_KEY:
        from langchain_groq import ChatGroq
        model = settings.GROQ_MODEL or "llama-3.3-70b-versatile"
        logger.info("LangChain provider: Groq (model=%s)", model)
        return ChatGroq(
            model=model,
            api_key=settings.GROQ_API_KEY,
            temperature=0.7,
            max_tokens=2048,
            max_retries=2,
        )

    if settings.GEMINI_API_KEY:
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
            model = settings.GEMINI_MODEL or "gemini-2.0-flash"
            logger.info("LangChain provider: Gemini (model=%s)", model)
            return ChatGoogleGenerativeAI(
                model=model,
                google_api_key=settings.GEMINI_API_KEY,
                temperature=0.7,
                max_output_tokens=2048,
            )
        except Exception as exc:
            logger.error("LangChain: Gemini init failed (%s); trying HuggingFace.", exc)

    if settings.HF_TOKEN:
        try:
            from langchain_huggingface import HuggingFaceEndpoint, ChatHuggingFace
            model = settings.HF_MODEL or "Qwen/Qwen2.5-72B-Instruct"
            logger.info("LangChain provider: HuggingFace (model=%s)", model)
            endpoint = HuggingFaceEndpoint(
                repo_id=model,
                huggingfacehub_api_token=settings.HF_TOKEN,
                temperature=0.7,
                max_new_tokens=2048,
            )
            return ChatHuggingFace(llm=endpoint)
        except Exception as exc:
            logger.error("LangChain: HuggingFace init failed (%s).", exc)

    logger.warning("LangChain: no provider configured — lc_llm will be None.")
    return None


# Lazy singleton — only built once on first import
_lc_llm: BaseChatModel | None = None


def get_lc_llm() -> BaseChatModel:
    """Return the shared LangChain ChatModel, building it on first call."""
    global _lc_llm
    if _lc_llm is None:
        _lc_llm = _build_llm()
    if _lc_llm is None:
        raise RuntimeError("No LLM provider configured. Set GROQ_API_KEY, GEMINI_API_KEY, or HF_TOKEN.")
    return _lc_llm


# Convenience alias — `from app.core.lc_setup import lc_llm`
# Access via property so it initialises lazily on first use.
class _LLMProxy:
    def __getattr__(self, name):
        return getattr(get_lc_llm(), name)

    def __or__(self, other):
        return get_lc_llm().__or__(other)

    def invoke(self, *a, **kw):
        return get_lc_llm().invoke(*a, **kw)

    def stream(self, *a, **kw):
        return get_lc_llm().stream(*a, **kw)

    async def ainvoke(self, *a, **kw):
        return await get_lc_llm().ainvoke(*a, **kw)

    async def astream(self, *a, **kw):
        async for chunk in get_lc_llm().astream(*a, **kw):
            yield chunk

    def with_structured_output(self, *a, **kw):
        return get_lc_llm().with_structured_output(*a, **kw)

    def bind_tools(self, *a, **kw):
        return get_lc_llm().bind_tools(*a, **kw)


lc_llm = _LLMProxy()
