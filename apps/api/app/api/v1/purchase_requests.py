from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_scoped_db, require
from app.db.base import PurchaseRequestStatus
from app.models.purchase_request import PurchaseRequest
from app.schemas.purchase_request import PRCreate, PROut
from app.schemas.quotation import QuotationOut
from app.security.rbac import Permission, has_permission
from app.security.tenant import TenantContext
from app.services.purchase_request_service import PurchaseRequestService
from app.services.quotation_service import QuotationService

router = APIRouter(prefix="/purchase-requests", tags=["purchase-requests"])


@router.post("", response_model=PROut, status_code=201)
async def create_pr(
    body: PRCreate,
    ctx: TenantContext = Depends(require(Permission.PR_CREATE)),
    db: AsyncSession = Depends(get_scoped_db),
):
    svc = PurchaseRequestService(db, ctx)
    pr = await svc.create(body)
    items = await svc.load_items(pr.id)
    await db.commit()
    return (
        PROut.model_validate(pr, update={"items": items})
        if False
        else PROut(
            id=pr.id,
            organization_id=pr.organization_id,
            requester_id=pr.requester_id,
            title=pr.title,
            description=pr.description,
            department=pr.department,
            priority=pr.priority,
            expected_delivery_date=pr.expected_delivery_date,
            estimated_budget=pr.estimated_budget,
            currency=pr.currency,
            status=pr.status,
            items=[
                {
                    "id": i.id,
                    **{
                        k: getattr(i, k)
                        for k in ["product_name", "description", "quantity", "estimated_unit_price"]
                    },
                }
                for i in items
            ],
        )
    )


def _to_out(pr, items) -> PROut:
    return PROut(
        id=pr.id,
        organization_id=pr.organization_id,
        requester_id=pr.requester_id,
        title=pr.title,
        description=pr.description,
        department=pr.department,
        priority=pr.priority,
        expected_delivery_date=pr.expected_delivery_date,
        estimated_budget=pr.estimated_budget,
        currency=pr.currency,
        status=pr.status,
        items=[
            {
                "id": i.id,
                **{
                    k: getattr(i, k)
                    for k in ["product_name", "description", "quantity", "estimated_unit_price"]
                },
            }
            for i in items
        ],
    )


@router.get("", response_model=list[PROut])
async def list_prs(
    limit: int = Query(default=100, ge=1, le=200),
    ctx: TenantContext = Depends(require(Permission.PR_VIEW_OWN)),
    db: AsyncSession = Depends(get_scoped_db),
):
    """List PRs in the caller's org; roles without PR_VIEW_ALL only see their own."""
    stmt = select(PurchaseRequest).where(PurchaseRequest.organization_id == ctx.organization_id)
    if not has_permission(ctx.role, Permission.PR_VIEW_ALL):
        stmt = stmt.where(PurchaseRequest.requester_id == ctx.user_id)
    stmt = stmt.order_by(PurchaseRequest.created_at.desc()).limit(limit)
    svc = PurchaseRequestService(db, ctx)
    prs = (await db.execute(stmt)).scalars().all()
    return [_to_out(pr, await svc.load_items(pr.id)) for pr in prs]


@router.get("/{pr_id}", response_model=PROut)
async def get_pr(
    pr_id: uuid.UUID,
    ctx: TenantContext = Depends(require(Permission.PR_VIEW_OWN)),
    db: AsyncSession = Depends(get_scoped_db),
):
    svc = PurchaseRequestService(db, ctx)
    pr = await svc.get(pr_id)
    items = await svc.load_items(pr.id)
    return PROut(
        id=pr.id,
        organization_id=pr.organization_id,
        requester_id=pr.requester_id,
        title=pr.title,
        description=pr.description,
        department=pr.department,
        priority=pr.priority,
        expected_delivery_date=pr.expected_delivery_date,
        estimated_budget=pr.estimated_budget,
        currency=pr.currency,
        status=pr.status,
        items=[
            {
                "id": i.id,
                **{
                    k: getattr(i, k)
                    for k in ["product_name", "description", "quantity", "estimated_unit_price"]
                },
            }
            for i in items
        ],
    )


@router.post("/{pr_id}/transition/{target}", response_model=PROut)
async def transition_pr(
    pr_id: uuid.UUID,
    target: PurchaseRequestStatus,
    ctx: TenantContext = Depends(require(Permission.PR_TRANSITION)),
    db: AsyncSession = Depends(get_scoped_db),
):
    svc = PurchaseRequestService(db, ctx)
    pr = await svc.transition(pr_id, target)
    items = await svc.load_items(pr.id)
    await db.commit()
    return PROut(
        id=pr.id,
        organization_id=pr.organization_id,
        requester_id=pr.requester_id,
        title=pr.title,
        description=pr.description,
        department=pr.department,
        priority=pr.priority,
        expected_delivery_date=pr.expected_delivery_date,
        estimated_budget=pr.estimated_budget,
        currency=pr.currency,
        status=pr.status,
        items=[
            {
                "id": i.id,
                **{
                    k: getattr(i, k)
                    for k in ["product_name", "description", "quantity", "estimated_unit_price"]
                },
            }
            for i in items
        ],
    )


@router.get("/{pr_id}/quotations", response_model=list[QuotationOut])
async def list_quotations(
    pr_id: uuid.UUID,
    ctx: TenantContext = Depends(require(Permission.PR_VIEW_OWN)),
    db: AsyncSession = Depends(get_scoped_db),
):
    svc = QuotationService(db, ctx)
    return await svc.list_for_request(pr_id)
