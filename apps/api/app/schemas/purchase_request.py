from __future__ import annotations

import uuid
from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field

from app.db.base import PurchaseRequestStatus


class PRItemIn(BaseModel):
    product_name: str = Field(min_length=1, max_length=200)
    description: str | None = None
    quantity: Decimal = Field(gt=0)
    estimated_unit_price: Decimal = Field(ge=0)


class PRCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1)
    department: str = Field(min_length=1, max_length=80)
    priority: str = Field(default="normal", pattern=r"^(low|normal|high|urgent)$")
    expected_delivery_date: date | None = None
    estimated_budget: Decimal = Field(ge=0)
    currency: str = Field(default="USD", pattern=r"^[A-Z]{3}$")
    items: list[PRItemIn] = Field(min_length=1)


class PRItemOut(PRItemIn):
    id: uuid.UUID


class PROut(BaseModel):
    id: uuid.UUID
    organization_id: uuid.UUID
    requester_id: uuid.UUID
    title: str
    description: str
    department: str
    priority: str
    expected_delivery_date: date | None
    estimated_budget: Decimal
    currency: str
    status: PurchaseRequestStatus
    items: list[PRItemOut] = []

    model_config = {"from_attributes": True}
