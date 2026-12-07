from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFound
from app.models.supplier import Supplier
from app.repositories.supplier_repo import SupplierRepository
from app.schemas.supplier import SupplierCreate
from app.security.tenant import TenantContext


class SupplierService:
    def __init__(self, db: AsyncSession, ctx: TenantContext):
        self.db = db
        self.ctx = ctx
        self.repo = SupplierRepository(db, ctx)

    async def create(self, body: SupplierCreate) -> Supplier:
        sup = Supplier(
            organization_id=self.ctx.organization_id,
            name=body.name,
            contact_name=body.contact_name,
            email=body.email,
            phone=body.phone,
            address=body.address,
            payment_terms=body.payment_terms,
            delivery_performance=body.delivery_performance,
            rating=body.rating,
            risk_level=body.risk_level,
        )
        return await self.repo.add(sup)

    async def get(self, sid: uuid.UUID) -> Supplier:
        sup = await self.repo.get(sid)
        if sup is None:
            raise NotFound("Supplier not found")
        return sup

    async def search(self, q: str) -> list[Supplier]:
        return await self.repo.search(q)
