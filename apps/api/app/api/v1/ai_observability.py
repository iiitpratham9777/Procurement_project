from __future__ import annotations

from decimal import Decimal

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_scoped_db, require
from app.db.base import ApprovalDecision, POStatus
from app.models.ai import AIRequest
from app.models.approval import Approval
from app.models.purchase_order import PurchaseOrder
from app.models.purchase_request import PurchaseRequest
from app.models.supplier import Supplier
from app.security.rbac import Permission
from app.security.tenant import TenantContext

router = APIRouter(prefix="/ai-observability", tags=["ai-observability"])


@router.get("/usage")
async def usage(
    ctx: TenantContext = Depends(require(Permission.AI_OBS_VIEW)),
    db: AsyncSession = Depends(get_scoped_db),
):
    pr_count = (await db.execute(
        select(func.count()).select_from(PurchaseRequest).where(
            PurchaseRequest.organization_id == ctx.organization_id
        )
    )).scalar_one()
    supplier_count = (await db.execute(
        select(func.count()).select_from(Supplier).where(
            Supplier.organization_id == ctx.organization_id
        )
    )).scalar_one()
    pending_ap = (await db.execute(
        select(func.count()).select_from(Approval).where(
            Approval.organization_id == ctx.organization_id,
            Approval.decision == ApprovalDecision.PENDING,
        )
    )).scalar_one()
    final_pos = (await db.execute(
        select(func.count()).select_from(PurchaseOrder).where(
            PurchaseOrder.organization_id == ctx.organization_id,
            PurchaseOrder.status == POStatus.FINAL,
        )
    )).scalar_one()
    ai_rows = (await db.execute(
        select(AIRequest).where(AIRequest.organization_id == ctx.organization_id)
    )).scalars().all()
    total_tokens = sum(r.total_tokens for r in ai_rows)
    total_cost = sum((r.estimated_cost_usd for r in ai_rows), start=Decimal("0"))
    return {
        "total_prs": pr_count,
        "active_suppliers": supplier_count,
        "pending_approvals": pending_ap,
        "approved_pos": final_pos,
        "ai_requests": len(ai_rows),
        "total_tokens": total_tokens,
        "estimated_cost_usd": str(total_cost),
    }
