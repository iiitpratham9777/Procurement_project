from __future__ import annotations

import uuid

from pydantic import BaseModel, Field

from app.agents.base import BaseAgent
from app.agents.ai_provider import AIProvider, AIResult


class PolicyViolation(BaseModel):
    policy_document_id: uuid.UUID | None = None
    chunk_id: uuid.UUID | None = None
    rule: str
    severity: str = Field(pattern=r"^(low|medium|high)$")
    evidence_quote_hash: str | None = None


class PolicyVerificationResult(BaseModel):
    compliant: bool
    violations: list[PolicyViolation]
    evidence: list[dict] = []
    insufficient_evidence: bool = False
    explanation: str


SYSTEM = """You verify purchase requests against retrieved organization policies.
Rules:
- Use ONLY the retrieved policy excerpts. Do not invent policies.
- If evidence is insufficient, set insufficient_evidence=true.
- Return JSON matching PolicyVerificationResult schema exactly.
"""


class PolicyAgent(BaseAgent):
    def __init__(self, provider: AIProvider):
        super().__init__(provider)

    async def verify(
        self, request_snapshot: dict, policies: list[dict]
    ) -> tuple[PolicyVerificationResult, AIResult]:
        import json
        user = json.dumps({"request": request_snapshot, "policies": policies})
        return await self._structured(system=SYSTEM, user=user, schema=PolicyVerificationResult)
