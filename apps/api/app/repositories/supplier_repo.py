from __future__ import annotations

import uuid

from app.models.supplier import Supplier
from app.repositories.base import TenantRepository


class SupplierRepository(TenantRepository[Supplier]):
    model = Supplier

    async def search(self, q: str, *, limit: int = 25) -> list[Supplier]:
        stmt = self.where(Supplier.name.ilike(f"%{q}%")).limit(limit)
        res = await self.session.execute(stmt)
        return list(res.scalars().all())

    async def get_by_id(self, id_: uuid.UUID) -> Supplier | None:
        return await self.get(id_)
