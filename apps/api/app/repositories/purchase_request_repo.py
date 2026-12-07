from __future__ import annotations

import uuid

from app.db.base import PurchaseRequestStatus
from app.models.purchase_request import PurchaseRequest
from app.repositories.base import TenantRepository


class PurchaseRequestRepository(TenantRepository[PurchaseRequest]):
    model = PurchaseRequest

    async def list_for_requester(self, requester_id: uuid.UUID) -> list[PurchaseRequest]:
        stmt = self.where(PurchaseRequest.requester_id == requester_id).order_by(
            PurchaseRequest.created_at.desc()
        )
        res = await self.session.execute(stmt)
        return list(res.scalars().all())

    async def list_by_status(self, status: PurchaseRequestStatus) -> list[PurchaseRequest]:
        stmt = self.where(PurchaseRequest.status == status).order_by(
            PurchaseRequest.created_at.desc()
        )
        res = await self.session.execute(stmt)
        return list(res.scalars().all())
