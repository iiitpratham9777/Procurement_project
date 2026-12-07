from __future__ import annotations

import uuid
from decimal import Decimal

from pydantic import BaseModel, EmailStr, Field


class SupplierCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    contact_name: str | None = None
    email: EmailStr | None = None
    phone: str | None = None
    address: str | None = None
    payment_terms: str | None = None
    delivery_performance: Decimal = Field(default=Decimal("0"), ge=0, le=100)
    rating: Decimal = Field(default=Decimal("0"), ge=0, le=5)
    risk_level: str = Field(default="low", pattern=r"^(low|medium|high)$")


class SupplierOut(SupplierCreate):
    id: uuid.UUID
    organization_id: uuid.UUID
    email: str | None = None  # output: don't re-validate stored values

    model_config = {"from_attributes": True}
