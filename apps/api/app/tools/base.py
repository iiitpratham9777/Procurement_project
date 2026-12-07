from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.security.rbac import Permission, has_permission
from app.security.tenant import TenantContext


class ToolInput(BaseModel):
    pass


class ToolOutput(BaseModel):
    pass


class Tool:
    name: str = ""
    required_permission: Permission
    input_schema: type[ToolInput]
    output_schema: type[ToolOutput]

    def __init__(self, db: AsyncSession, ctx: TenantContext):
        self.db = db
        self.ctx = ctx

    def authorize(self) -> bool:
        return has_permission(self.ctx.role, self.required_permission)

    @abstractmethod
    async def execute(self, args: Any) -> Any: ...
