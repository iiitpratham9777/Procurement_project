from __future__ import annotations

import uuid
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFound
from app.models.quotation import Quotation, QuotationItem
from app.security.tenant import TenantContext


class QuotationService:
    def __init__(self, db: AsyncSession, ctx: TenantContext):
        self.db = db
        self.ctx = ctx

    async def list_for_request(self, pr_id: uuid.UUID) -> list[Quotation]:
        res = await self.db.execute(
            select(Quotation).where(
                Quotation.organization_id == self.ctx.organization_id,
                Quotation.request_id == pr_id,
            )
        )
        return list(res.scalars().all())

    async def get(self, qid: uuid.UUID) -> Quotation:
        res = await self.db.execute(
            select(Quotation).where(
                Quotation.organization_id == self.ctx.organization_id,
                Quotation.id == qid,
            )
        )
        q = res.scalar_one_or_none()
        if not q:
            raise NotFound("Quotation not found")
        return q

    async def recalculate_totals(self, qid: uuid.UUID) -> Quotation:
        q = await self.get(qid)
        res = await self.db.execute(
            select(QuotationItem).where(
                QuotationItem.organization_id == self.ctx.organization_id,
                QuotationItem.quotation_id == q.id,
            )
        )
        items = list(res.scalars().all())
        subtotal = Decimal("0")
        tax_total = Decimal("0")
        for it in items:
            line = (it.quantity * it.unit_price).quantize(Decimal("0.01"))
            tax = (line * it.tax_rate).quantize(Decimal("0.01"))
            it.total_price = (line + tax).quantize(Decimal("0.01"))
            subtotal += line
            tax_total += tax
        q.subtotal = subtotal.quantize(Decimal("0.01"))
        q.tax_total = tax_total.quantize(Decimal("0.01"))
        q.grand_total = (q.subtotal + q.tax_total).quantize(Decimal("0.01"))
        await self.db.flush()
        return q
