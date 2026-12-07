from __future__ import annotations

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_scoped_db, require
from app.core.exceptions import NotFound
from app.db.base import ApprovalDecision, PurchaseRequestStatus
from app.models.approval import Approval
from app.models.purchase_request import PurchaseRequest
from app.models.workflow import WorkflowRun
from app.security.rbac import Permission
from app.security.tenant import TenantContext
from app.services.state_machine import assert_transition
from app.workflows.runner import WorkflowRunner

router = APIRouter(prefix="/approvals", tags=["approvals"])


class DecideBody(BaseModel):
    decision: ApprovalDecision
    comment: str | None = Field(default=None, max_length=1000)


@router.get("/pending")
async def pending(
    ctx: TenantContext = Depends(require(Permission.APPROVAL_DECIDE)),
    db: AsyncSession = Depends(get_scoped_db),
):
    res = await db.execute(
        select(Approval).where(
            Approval.organization_id == ctx.organization_id,
            Approval.decision == ApprovalDecision.PENDING,
        )
    )
    return [
        {
            "id": str(a.id),
            "purchase_request_id": str(a.purchase_request_id),
            "workflow_run_id": str(a.workflow_run_id) if a.workflow_run_id else None,
        }
        for a in res.scalars().all()
    ]


@router.post("/{approval_id}/decide")
async def decide(
    approval_id: uuid.UUID,
    body: DecideBody,
    ctx: TenantContext = Depends(require(Permission.APPROVAL_DECIDE)),
    db: AsyncSession = Depends(get_scoped_db),
):
    res = await db.execute(
        select(Approval)
        .where(
            Approval.organization_id == ctx.organization_id,
            Approval.id == approval_id,
        )
        .with_for_update()
    )
    ap = res.scalar_one_or_none()
    if not ap:
        raise NotFound("Approval not found")
    if ap.decision != ApprovalDecision.PENDING:
        raise NotFound("Already decided")

    ap.decision = body.decision
    ap.approver_id = ctx.user_id
    ap.comment = body.comment
    ap.decided_at = datetime.now(UTC)
    await db.flush()

    pr_res = await db.execute(
        select(PurchaseRequest).where(
            PurchaseRequest.organization_id == ctx.organization_id,
            PurchaseRequest.id == ap.purchase_request_id,
        )
    )
    pr = pr_res.scalar_one()
    if body.decision == ApprovalDecision.APPROVED:
        assert_transition(pr.status, PurchaseRequestStatus.APPROVED)
        pr.status = PurchaseRequestStatus.APPROVED
    elif body.decision == ApprovalDecision.REJECTED:
        assert_transition(pr.status, PurchaseRequestStatus.REJECTED)
        pr.status = PurchaseRequestStatus.REJECTED
    await db.flush()

    if ap.workflow_run_id:
        run_res = await db.execute(
            select(WorkflowRun).where(
                WorkflowRun.organization_id == ctx.organization_id,
                WorkflowRun.id == ap.workflow_run_id,
            )
        )
        run = run_res.scalar_one()
        state = dict(run.state_json)
        state["approval_decision"] = body.decision.value
        state.setdefault("completed_steps", []).append("human_approval")
        run.state_json = state
        await db.flush()
        if body.decision == ApprovalDecision.APPROVED:
            runner = WorkflowRunner(db, ctx)
            run.status = __import__(
                "app.db.base", fromlist=["WorkflowStatus"]
            ).WorkflowStatus.RUNNING
            await db.flush()
            await runner._run_to_pause(run)

    await db.commit()
    return {"status": body.decision.value}
