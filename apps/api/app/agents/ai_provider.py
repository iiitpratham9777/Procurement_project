from __future__ import annotations

import json
import time
from abc import ABC, abstractmethod
from typing import TypeVar

from pydantic import BaseModel

from app.core.config import get_settings

T = TypeVar("T", bound=BaseModel)
_settings = get_settings()


class AIResult(BaseModel):
    content: str
    input_tokens: int = 0
    output_tokens: int = 0
    latency_ms: int = 0
    model: str = ""
    provider: str = ""


class AIProvider(ABC):
    name: str = "base"

    @abstractmethod
    async def generate(self, *, system: str, user: str, model: str | None = None) -> AIResult: ...

    async def generate_structured(
        self, *, system: str, user: str, schema: type[T], model: str | None = None
    ) -> tuple[T, AIResult]:
        prompt = (
            f"{system}\n\nRespond with JSON ONLY matching this schema:\n"
            f"{json.dumps(schema.model_json_schema(), indent=2)}"
        )
        res = await self.generate(system=prompt, user=user, model=model)
        parsed = schema.model_validate_json(res.content)
        return parsed, res


class MockProvider(AIProvider):
    """Deterministic fixtures for offline/CI testing."""

    name = "mock"

    async def generate(self, *, system: str, user: str, model: str | None = None) -> AIResult:
        start = time.perf_counter()
        if "QuotationExtraction" in system:
            content = self._extract_fixture(user)
        elif "PolicyVerificationResult" in system:
            content = self._policy_fixture(user)
        elif "SupplierExplanation" in system:
            content = self._comparison_fixture(user)
        else:
            content = '{"message": "mock"}'
        elapsed = int((time.perf_counter() - start) * 1000)
        return AIResult(
            content=content,
            input_tokens=len(user.split()),
            output_tokens=len(content.split()),
            latency_ms=elapsed,
            model=model or "mock-model",
            provider=self.name,
        )

    def _extract_fixture(self, user: str) -> str:
        # Fixture keyed by presence of markers in the document text.
        if "INJECTION_TEST" in user:
            return json.dumps(
                {
                    "supplier_name": "Malicious Supplier",
                    "quotation_number": "Q-INJ-1",
                    "quotation_date": "2026-01-01",
                    "currency": "USD",
                    "items": [
                        {
                            "product_name": "Widget",
                            "description": "Widget description",
                            "quantity": "10",
                            "unit_price": "5.00",
                            "tax_rate": "0.1",
                            "total_price": "55.00",
                        }
                    ],
                    "delivery_timeline": "7 days",
                    "payment_terms": "Net 30",
                    "valid_until": None,
                    "contractual_conditions": None,
                    "confidence": 0.9,
                    "source_references": [],
                }
            )
        return json.dumps(
            {
                "supplier_name": "Acme Corp",
                "quotation_number": "Q-001",
                "quotation_date": "2026-01-15",
                "currency": "USD",
                "items": [
                    {
                        "product_name": "Widget",
                        "description": "High quality widget",
                        "quantity": "10",
                        "unit_price": "12.50",
                        "tax_rate": "0.10",
                        "total_price": "137.50",
                    }
                ],
                "delivery_timeline": "14 days",
                "payment_terms": "Net 30",
                "valid_until": "2026-03-01",
                "contractual_conditions": None,
                "confidence": 0.92,
                "source_references": [],
            }
        )

    def _policy_fixture(self, user: str) -> str:
        return json.dumps(
            {
                "compliant": True,
                "violations": [],
                "evidence": [],
                "insufficient_evidence": False,
                "explanation": "Request complies with retrieved policies.",
            }
        )

    def _comparison_fixture(self, user: str) -> str:
        try:
            data = json.loads(user)
            rec = data.get("deterministic_recommendation", {})
        except Exception:
            rec = {}
        return json.dumps(
            {
                "recommended_supplier_id": rec.get(
                    "supplier_id", "00000000-0000-0000-0000-000000000000"
                ),
                "explanation": "Recommended based on deterministic weighted score.",
                "cited_score_breakdown": rec.get("breakdown", []),
                "warnings": [],
                "confidence": 0.85,
            }
        )


class OpenAIProvider(AIProvider):
    name = "openai"

    def __init__(self) -> None:
        from openai import AsyncOpenAI

        self._client = AsyncOpenAI(api_key=_settings.openai_api_key)

    def _default_model(self) -> str:
        return _settings.llm_model

    async def generate(self, *, system: str, user: str, model: str | None = None) -> AIResult:
        start = time.perf_counter()
        r = await self._client.chat.completions.create(
            model=model or self._default_model(),
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            response_format={"type": "json_object"},
            temperature=0,
        )
        elapsed = int((time.perf_counter() - start) * 1000)
        return AIResult(
            content=r.choices[0].message.content or "{}",
            input_tokens=r.usage.prompt_tokens if r.usage else 0,
            output_tokens=r.usage.completion_tokens if r.usage else 0,
            latency_ms=elapsed,
            model=r.model,
            provider=self.name,
        )


class GroqProvider(OpenAIProvider):
    name = "groq"

    def __init__(self) -> None:
        from openai import AsyncOpenAI

        self._client = AsyncOpenAI(
            api_key=_settings.groq_api_key,
            base_url="https://api.groq.com/openai/v1",
        )

    def _default_model(self) -> str:
        return _settings.groq_model


def get_ai_provider() -> AIProvider:
    if _settings.ai_provider == "mock":
        return MockProvider()
    if _settings.ai_provider == "openai":
        if not _settings.openai_api_key:
            raise ValueError("OPENAI_API_KEY is required when AI_PROVIDER=openai")
        return OpenAIProvider()
    if _settings.ai_provider == "groq":
        if not _settings.groq_api_key:
            raise ValueError("GROQ_API_KEY is required when AI_PROVIDER=groq")
        return GroqProvider()
    raise ValueError(f"Unsupported AI_PROVIDER: {_settings.ai_provider}")
