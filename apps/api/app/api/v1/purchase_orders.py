from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_scoped_db, require
from app.core.exceptions import Forbidden, NotFound
from app.db.base import POStatus, Role, WorkflowStatus
from app.models.purchase_order import PurchaseOrder
from app.models.workflow import WorkflowRun
from app.security.rbac import Permission
from app.security.tenant import TenantContext
from app.workflows.runner import WorkflowRunner

router = APIRouter(prefix="/purchase-orders", tags=["purchase-orders"])


@router.get("")
async def list_pos(
    ctx: TenantContext = Depends(require(Permission.PO_FINALIZE)),
    db: AsyncSession = Depends(get_scoped_db),
):
    res = await db.execute(
        select(PurchaseOrder).where(PurchaseOrder.organization_id == ctx.organization_id)
    )
    return [
        {"id": str(p.id), "po_number": p.po_number, "status": p.status.value,
         "total_amount": str(p.total_amount), "currency": p.currency}
        for p in res.scalars().all()
    ]


@router.get("/{po_id}")
async def get_po(
    po_id: uuid.UUID,
    ctx: TenantContext = Depends(require(Permission.PO_FINALIZE)),
    db: AsyncSession = Depends(get_scoped_db),
):
    res = await db.execute(
        select(PurchaseOrder).where(
            PurchaseOrder.organization_id == ctx.organization_id, PurchaseOrder.id == po_id
        )
    )
    po = res.scalar_one_or_none()
    if not po:
        raise NotFound("PO not found")
    return {"id": str(po.id), "po_number": po.po_number, "status": po.status.value,
            "total_amount": str(po.total_amount), "currency": po.currency}


@router.post("/{po_id}/finalize")
async def finalize(
    po_id: uuid.UUID,
    ctx: TenantContext = Depends(require(Permission.PO_FINALIZE)),
    db: AsyncSession = Depends(get_scoped_db),
):
    res = await db.execute(
        select(PurchaseOrder).where(
            PurchaseOrder.organization_id == ctx.organization_id, PurchaseOrder.id == po_id
        ).with_for_update()
    )
    po = res.scalar_one_or_none()
    if not po:
        raise NotFound("PO not found")
    if po.status != POStatus.DRAFT:
        raise Forbidden("Only drafts can be finalized")
    # Find workflow for this PR and resume human_confirm step.
    run_res = await db.execute(
        select(WorkflowRun).where(
            WorkflowRun.organization_id == ctx.organization_id,
            WorkflowRun.purchase_request_id == po.request_id,
            WorkflowRun.status == WorkflowStatus.PAUSED,
        )
    )
    run = run_res.scalar_one_or_none()
    if run:
        state = dict(run.state_json)
        state["final_po_id"] = str(po.id)
        state.setdefault("completed_steps", []).append("human_confirm")
        run.state_json = state
        run.status = WorkflowStatus.RUNNING
        await db.flush()
        runner = WorkflowRunner(db, ctx)
        await runner._run_to_pause(run)
    else:
        # Direct finalize fallback (approver action with no workflow paused)
        po.status = POStatus.FINAL
        po.confirmed_by = ctx.user_id
    await db.commit()
    return {"status": "FINAL"}
