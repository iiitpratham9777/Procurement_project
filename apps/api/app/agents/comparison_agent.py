from __future__ import annotations

import uuid

from pydantic import BaseModel, Field

from app.agents.ai_provider import AIProvider, AIResult
from app.agents.base import BaseAgent


class SupplierExplanation(BaseModel):
    recommended_supplier_id: uuid.UUID
    explanation: str
    cited_score_breakdown: list[dict] = []
    warnings: list[str] = []
    confidence: float = Field(ge=0, le=1)


SYSTEM = """You explain a supplier recommendation produced by deterministic scoring.
Rules:
- The recommended_supplier_id MUST equal the deterministic argmax you are given.
- Do not invent numbers. Reference the provided score_breakdown only.
- Return JSON matching SupplierExplanation schema exactly.
"""


class ComparisonAgent(BaseAgent):
    def __init__(self, provider: AIProvider):
        super().__init__(provider)

    async def explain(
        self,
        request_snapshot: dict,
        scores: list[dict],
        deterministic_recommendation: dict,
    ) -> tuple[SupplierExplanation, AIResult]:
        import json

        payload = {
            "request": request_snapshot,
            "scores": scores,
            "deterministic_recommendation": deterministic_recommendation,
        }
        result, raw = await self._structured(
            system=SYSTEM, user=json.dumps(payload), schema=SupplierExplanation
        )
        # Post-guard: enforce match with deterministic argmax.
        if str(result.recommended_supplier_id) != str(
            deterministic_recommendation.get("supplier_id")
        ):
            result.recommended_supplier_id = uuid.UUID(
                str(deterministic_recommendation["supplier_id"])
            )
            result.warnings.append("AI recommendation was overridden by deterministic result.")
        return result, raw
