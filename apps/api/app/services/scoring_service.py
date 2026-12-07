from __future__ import annotations

import uuid
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from pydantic import BaseModel, Field

Q = Decimal("0.0001")


class Weights(BaseModel):
    price: Decimal = Field(default=Decimal("0.40"), ge=0, le=1)
    delivery: Decimal = Field(default=Decimal("0.20"), ge=0, le=1)
    availability: Decimal = Field(default=Decimal("0.15"), ge=0, le=1)
    payment_terms: Decimal = Field(default=Decimal("0.10"), ge=0, le=1)
    performance: Decimal = Field(default=Decimal("0.15"), ge=0, le=1)

    def total(self) -> Decimal:
        return (
            self.price + self.delivery + self.availability + self.payment_terms + self.performance
        )


@dataclass
class SupplierCandidate:
    supplier_id: uuid.UUID
    grand_total: Decimal
    delivery_days: int
    has_all_items: bool
    payment_terms_days: int = 30
    performance: Decimal = Decimal("0.8")  # 0..1

    @property
    def availability_pct(self) -> Decimal:
        return Decimal("1") if self.has_all_items else Decimal("0")


@dataclass
class ScoreBreakdown:
    supplier_id: uuid.UUID
    price_score: Decimal
    delivery_score: Decimal
    availability_score: Decimal
    payment_score: Decimal
    performance_score: Decimal
    weighted: Decimal


def _min_max(values: list[Decimal], *, invert: bool) -> list[Decimal]:
    lo, hi = min(values), max(values)
    if hi == lo:
        return [Decimal("1") for _ in values]
    out = [(v - lo) / (hi - lo) for v in values]
    if invert:
        out = [Decimal("1") - x for x in out]
    return [x.quantize(Q, rounding=ROUND_HALF_UP) for x in out]


def score_suppliers(cands: list[SupplierCandidate], weights: Weights) -> list[ScoreBreakdown]:
    if not cands:
        return []
    if abs(weights.total() - Decimal("1")) > Decimal("0.001"):
        raise ValueError(f"Weights must sum to 1, got {weights.total()}")

    price_scores = _min_max([c.grand_total for c in cands], invert=True)  # cheaper = higher
    delivery_scores = _min_max([Decimal(c.delivery_days) for c in cands], invert=True)
    avail_scores = [c.availability_pct for c in cands]
    payment_scores = _min_max([Decimal(c.payment_terms_days) for c in cands], invert=True)
    perf_scores = _min_max([c.performance for c in cands], invert=False)

    out: list[ScoreBreakdown] = []
    for i, c in enumerate(cands):
        weighted = (
            price_scores[i] * weights.price
            + delivery_scores[i] * weights.delivery
            + avail_scores[i] * weights.availability
            + payment_scores[i] * weights.payment_terms
            + perf_scores[i] * weights.performance
        ).quantize(Q, rounding=ROUND_HALF_UP)
        out.append(
            ScoreBreakdown(
                supplier_id=c.supplier_id,
                price_score=price_scores[i],
                delivery_score=delivery_scores[i],
                availability_score=avail_scores[i],
                payment_score=payment_scores[i],
                performance_score=perf_scores[i],
                weighted=weighted,
            )
        )
    return out
