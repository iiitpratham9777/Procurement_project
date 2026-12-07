from __future__ import annotations

import hashlib
import math
from abc import ABC, abstractmethod

from app.core.config import get_settings

_settings = get_settings()


class EmbeddingProvider(ABC):
    dim: int

    @abstractmethod
    async def embed(self, texts: list[str]) -> list[list[float]]: ...


class MockEmbeddings(EmbeddingProvider):
    """Deterministic hash-based embeddings for offline dev/CI.

    Not semantically meaningful, but stable — good enough to prove
    org-scoped retrieval plumbing works. Swap to OpenAI for real quality.
    """
    dim = _settings.embedding_dim

    async def embed(self, texts: list[str]) -> list[list[float]]:
        out: list[list[float]] = []
        for t in texts:
            h = hashlib.sha256(t.encode()).digest()
            seed = int.from_bytes(h[:8], "big")
            vec = []
            for i in range(self.dim):
                seed = (seed * 6364136223846793005 + 1442695040888963407) & ((1 << 64) - 1)
                v = (seed / (1 << 64)) * 2 - 1
                vec.append(v)
            norm = math.sqrt(sum(x * x for x in vec)) or 1.0
            out.append([x / norm for x in vec])
        return out


class OpenAIEmbeddings(EmbeddingProvider):
    dim = _settings.embedding_dim

    def __init__(self) -> None:
        from openai import AsyncOpenAI
        self._client = AsyncOpenAI(api_key=_settings.openai_api_key)

    async def embed(self, texts: list[str]) -> list[list[float]]:
        r = await self._client.embeddings.create(model=_settings.embedding_model, input=texts)
        return [d.embedding for d in r.data]


def get_embedding_provider() -> EmbeddingProvider:
    if _settings.ai_provider == "openai" and _settings.openai_api_key:
        return OpenAIEmbeddings()
    return MockEmbeddings()
