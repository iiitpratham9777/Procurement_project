from __future__ import annotations

from pydantic import BaseModel

from app.agents.ai_provider import AIProvider, AIResult


class BaseAgent:
    def __init__(self, provider: AIProvider):
        self.provider = provider

    async def _structured(self, *, system: str, user: str, schema: type[BaseModel]):
        return await self.provider.generate_structured(system=system, user=user, schema=schema)
