from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import Forbidden, NotFound
from app.db.base import PurchaseRequestStatus as S
from app.db.base import Role
from app.models.purchase_request import PurchaseRequest, PurchaseRequestItem
from app.repositories.purchase_request_repo import PurchaseRequestRepository
from app.schemas.purchase_request import PRCreate
from app.security.tenant import TenantContext
from app.services.state_machine import assert_transition


class PurchaseRequestService:
    def __init__(self, db: AsyncSession, ctx: TenantContext):
        self.db = db
        self.ctx = ctx
        self.repo = PurchaseRequestRepository(db, ctx)

    async def create(self, body: PRCreate) -> PurchaseRequest:
        pr = PurchaseRequest(
            organization_id=self.ctx.organization_id,
            requester_id=self.ctx.user_id,
            title=body.title,
            description=body.description,
            department=body.department,
            priority=body.priority,
            expected_delivery_date=body.expected_delivery_date,
            estimated_budget=body.estimated_budget,
            currency=body.currency,
            status=S.DRAFT,
        )
        self.db.add(pr)
        await self.db.flush()
        for it in body.items:
            self.db.add(PurchaseRequestItem(
                organization_id=self.ctx.organization_id,
                request_id=pr.id,
                product_name=it.product_name,
                description=it.description,
                quantity=it.quantity,
                estimated_unit_price=it.estimated_unit_price,
            ))
        await self.db.flush()
        return pr

    async def get(self, pr_id: uuid.UUID) -> PurchaseRequest:
        pr = await self.repo.get(pr_id)
        if pr is None:
            raise NotFound("Purchase request not found")
        if self.ctx.role == Role.EMPLOYEE and pr.requester_id != self.ctx.user_id:
            raise NotFound("Purchase request not found")
        return pr

    async def transition(self, pr_id: uuid.UUID, target: S) -> PurchaseRequest:
        pr = await self.get(pr_id)
        if self.ctx.role == Role.EMPLOYEE and pr.requester_id != self.ctx.user_id:
            raise Forbidden()
        assert_transition(pr.status, target)
        pr.status = target
        await self.db.flush()
        return pr

    async def load_items(self, pr_id: uuid.UUID) -> list[PurchaseRequestItem]:
        res = await self.db.execute(
            select(PurchaseRequestItem).where(
                PurchaseRequestItem.organization_id == self.ctx.organization_id,
                PurchaseRequestItem.request_id == pr_id,
            )
        )
        return list(res.scalars().all())
