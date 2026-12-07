from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.models.ai import ToolExecution
from app.security.tenant import TenantContext
from app.tools.base import Tool
from app.tools.draft_po import DraftPOTool
from app.tools.policy_search import PolicySearchTool
from app.tools.supplier_info import SupplierInfoTool

log = get_logger(__name__)

TOOL_REGISTRY: dict[str, type[Tool]] = {
    SupplierInfoTool.name: SupplierInfoTool,
    PolicySearchTool.name: PolicySearchTool,
    DraftPOTool.name: DraftPOTool,
}


async def execute_tool(
    *,
    db: AsyncSession,
    ctx: TenantContext,
    tool_name: str,
    raw_args: dict,
    workflow_run_id: uuid.UUID | None = None,
) -> dict:
    cls = TOOL_REGISTRY.get(tool_name)
    if not cls:
        raise ValueError(f"Unknown tool: {tool_name}")
    tool = cls(db, ctx)
    authorized = tool.authorize()
    te = ToolExecution(
        organization_id=ctx.organization_id,
        user_id=ctx.user_id,
        workflow_run_id=workflow_run_id,
        tool_name=tool_name,
        authorized=authorized,
        status="denied" if not authorized else "running",
        execution_metadata={"args_keys": list(raw_args.keys())},
    )
    db.add(te)
    await db.flush()

    if not authorized:
        raise PermissionError(f"Tool {tool_name} not authorized for role {ctx.role.value}")

    try:
        args = tool.input_schema.model_validate(raw_args)
        out = await tool.execute(args)
        te.status = "success"
        await db.flush()
        return out.model_dump(mode="json")
    except Exception as exc:
        te.status = "error"
        te.error_message = str(exc)[:300]
        await db.flush()
        raise
