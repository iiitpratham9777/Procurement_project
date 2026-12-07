from __future__ import annotations

import uuid
from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field


class QuotationOut(BaseModel):
    id: uuid.UUID
    organization_id: uuid.UUID
    request_id: uuid.UUID
    supplier_id: uuid.UUID
    quotation_number: str
    quotation_date: date | None
    currency: str
    subtotal: Decimal
    tax_total: Decimal
    grand_total: Decimal
    delivery_days: int | None
    payment_terms: str | None
    valid_until: date | None
    confidence: Decimal

    model_config = {"from_attributes": True}
