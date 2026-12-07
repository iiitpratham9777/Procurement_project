from __future__ import annotations

import uuid

from pydantic import BaseModel

from app.security.rbac import Permission
from app.tools.base import Tool


class SupplierInfoInput(BaseModel):
    supplier_id: uuid.UUID


class SupplierInfoOutput(BaseModel):
    id: uuid.UUID
    name: str
    rating: float
    delivery_performance: float
    risk_level: str


class SupplierInfoTool(Tool):
    name = "get_authorized_supplier_information"
    required_permission = Permission.SUPPLIER_READ
    input_schema = SupplierInfoInput
    output_schema = SupplierInfoOutput

    async def execute(self, args: SupplierInfoInput) -> SupplierInfoOutput:
        from sqlalchemy import select

        from app.models.supplier import Supplier
        res = await self.db.execute(
            select(Supplier).where(
                Supplier.organization_id == self.ctx.organization_id,
                Supplier.id == args.supplier_id,
            )
        )
        s = res.scalar_one_or_none()
        if not s:
            raise ValueError("Supplier not found in org scope")
        return SupplierInfoOutput(
            id=s.id, name=s.name, rating=float(s.rating),
            delivery_performance=float(s.delivery_performance), risk_level=s.risk_level,
        )
