# Praxis924 — text embeddings via Hugging Face feature-extraction.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

import json
import logging
import time
import urllib.request
from typing import List, Optional
from app.core.config import settings

logger = logging.getLogger("Praxis924.Embeddings")

_MAX_RETRIES = 4


class EmbeddingService:
    def __init__(self):
        self.token = settings.HF_TOKEN
        self.model = settings.EMBED_MODEL
        self.dim = settings.EMBED_DIM

    @property
    def available(self) -> bool:
        return bool(self.token)

    def _call(self, inputs: List[str]) -> Optional[list]:
        # HF retired api-inference.huggingface.co; feature-extraction now lives behind
        # the Inference Providers router under an explicit pipeline path.
        url = f"https://router.huggingface.co/hf-inference/models/{self.model}/pipeline/feature-extraction"
        payload = {"inputs": inputs, "options": {"wait_for_model": True}}
        # Retry transient failures (flaky DNS / model warm-up) with backoff so a single
        # hiccup doesn't abort the whole batched index job.
        for attempt in range(1, _MAX_RETRIES + 1):
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Authorization": f"Bearer {self.token}", "Content-Type": "application/json"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=60) as resp:
                    return json.loads(resp.read().decode("utf-8"))
            except Exception as e:
                if attempt == _MAX_RETRIES:
                    logger.error("Embedding request failed after %s attempts: %s", attempt, e)
                    return None
                wait = 2 ** (attempt - 1)
                logger.warning("Embedding request attempt %s failed (%s); retrying in %ss", attempt, e, wait)
                time.sleep(wait)
        return None

    def embed(self, texts: List[str], *, batch_size: int = 32) -> Optional[List[List[float]]]:
        """Return one embedding vector per input text, or None if embeddings are
        unavailable/failed (callers should fall back to keyword retrieval)."""
        if not self.available or not texts:
            return None
        out: List[List[float]] = []
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            res = self._call(batch)
            if res is None:
                return None
            # sentence-transformers feature-extraction returns List[List[float]]
            # (one vector per input). Be defensive about shapes.
            if isinstance(res, list) and res and isinstance(res[0], (int, float)):
                # single vector returned for a single input
                res = [res]
            if not isinstance(res, list) or len(res) != len(batch):
                logger.error("Unexpected embedding response shape; aborting.")
                return None
            for vec in res:
                if not isinstance(vec, list):
                    return None
                out.append([float(x) for x in vec])
        return out

    def embed_one(self, text: str) -> Optional[List[float]]:
        res = self.embed([text])
        return res[0] if res else None


embedding_service = EmbeddingService()
