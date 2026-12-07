from __future__ import annotations

import uuid
from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field


class QuotationItemExtraction(BaseModel):
    product_name: str
    description: str | None = None
    quantity: Decimal = Field(gt=0)
    unit_price: Decimal = Field(ge=0)
    tax_rate: Decimal = Field(ge=0, le=1)
    total_price: Decimal = Field(ge=0)


class SourceReference(BaseModel):
    document_id: uuid.UUID | None = None
    page: int | None = None
    chunk_id: uuid.UUID | None = None
    excerpt_hash: str | None = None


class QuotationExtraction(BaseModel):
    supplier_name: str
    quotation_number: str
    quotation_date: date | None = None
    currency: str = Field(pattern=r"^[A-Z]{3}$")
    items: list[QuotationItemExtraction]
    delivery_timeline: str | None = None
    payment_terms: str | None = None
    valid_until: date | None = None
    contractual_conditions: str | None = None
    confidence: float = Field(ge=0, le=1)
    source_references: list[SourceReference] = []
