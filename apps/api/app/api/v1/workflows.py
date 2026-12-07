from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_scoped_db, require
from app.core.exceptions import NotFound
from app.models.workflow import WorkflowRun, WorkflowStep
from app.security.rbac import Permission
from app.security.tenant import TenantContext
from app.workflows.runner import WorkflowRunner
from sqlalchemy import select

router = APIRouter(prefix="/workflows", tags=["workflows"])


@router.post("/{pr_id}/start")
async def start(
    pr_id: uuid.UUID,
    ctx: TenantContext = Depends(require(Permission.WORKFLOW_START)),
    db: AsyncSession = Depends(get_scoped_db),
):
    runner = WorkflowRunner(db, ctx)
    run = await runner.start_or_resume(pr_id)
    await db.commit()
    return {"id": str(run.id), "status": run.status.value, "current_step": run.current_step}


@router.post("/{run_id}/resume")
async def resume(
    run_id: uuid.UUID,
    ctx: TenantContext = Depends(require(Permission.WORKFLOW_START)),
    db: AsyncSession = Depends(get_scoped_db),
):
    runner = WorkflowRunner(db, ctx)
    run = await runner.resume(run_id)
    await db.commit()
    return {"id": str(run.id), "status": run.status.value, "current_step": run.current_step}


@router.get("/{run_id}")
async def get_run(
    run_id: uuid.UUID,
    ctx: TenantContext = Depends(require(Permission.WORKFLOW_VIEW)),
    db: AsyncSession = Depends(get_scoped_db),
):
    res = await db.execute(
        select(WorkflowRun).where(
            WorkflowRun.organization_id == ctx.organization_id, WorkflowRun.id == run_id
        )
    )
    run = res.scalar_one_or_none()
    if not run:
        raise NotFound("Workflow not found")
    steps = (await db.execute(
        select(WorkflowStep).where(
            WorkflowStep.organization_id == ctx.organization_id,
            WorkflowStep.workflow_run_id == run.id,
        ).order_by(WorkflowStep.created_at)
    )).scalars().all()
    return {
        "id": str(run.id),
        "status": run.status.value,
        "current_step": run.current_step,
        "state": run.state_json,
        "steps": [
            {"step_name": s.step_name, "status": s.status.value, "attempt": s.attempt,
             "started_at": s.started_at, "completed_at": s.completed_at,
             "error": s.error_message}
            for s in steps
        ],
    }

@router.get("/by-pr/{pr_id}")
async def list_for_pr(
    pr_id: uuid.UUID,
    ctx: TenantContext = Depends(require(Permission.WORKFLOW_VIEW)),
    db: AsyncSession = Depends(get_scoped_db),
):
    res = await db.execute(
        select(WorkflowRun).where(
            WorkflowRun.organization_id == ctx.organization_id,
            WorkflowRun.purchase_request_id == pr_id,
        ).order_by(WorkflowRun.created_at.desc())
    )
    return [
        {"id": str(r.id), "status": r.status.value, "current_step": r.current_step}
        for r in res.scalars().all()
    ]
