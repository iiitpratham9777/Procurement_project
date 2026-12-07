from __future__ import annotations

import uuid
from decimal import Decimal

from pydantic import BaseModel, Field
from sqlalchemy import select

from app.db.base import POStatus, PurchaseRequestStatus
from app.models.purchase_order import PurchaseOrder, PurchaseOrderItem
from app.models.purchase_request import PurchaseRequest
from app.security.rbac import Permission
from app.tools.base import Tool


class DraftPOInput(BaseModel):
    request_id: uuid.UUID
    supplier_id: uuid.UUID
    items: list[dict] = Field(min_length=1)


class DraftPOOutput(BaseModel):
    draft_po_id: uuid.UUID
    status: str


class DraftPOTool(Tool):
    """Creates a DRAFT PO. NEVER creates a final one — human confirmation required."""

    name = "prepare_draft_purchase_order"
    required_permission = Permission.TOOL_EXECUTE
    input_schema = DraftPOInput
    output_schema = DraftPOOutput

    async def execute(self, args: DraftPOInput) -> DraftPOOutput:
        pr_res = await self.db.execute(
            select(PurchaseRequest).where(
                PurchaseRequest.organization_id == self.ctx.organization_id,
                PurchaseRequest.id == args.request_id,
            )
        )
        pr = pr_res.scalar_one_or_none()
        if not pr:
            raise ValueError("Purchase request not found")
        if pr.status not in (
            PurchaseRequestStatus.PENDING_APPROVAL,
            PurchaseRequestStatus.APPROVED,
        ):
            raise ValueError(f"PR status {pr.status} does not permit draft PO")

        po = PurchaseOrder(
            organization_id=self.ctx.organization_id,
            request_id=pr.id,
            supplier_id=args.supplier_id,
            po_number=f"PO-{uuid.uuid4().hex[:8].upper()}",
            status=POStatus.DRAFT,
            currency=pr.currency,
            total_amount=Decimal("0"),
        )
        self.db.add(po)
        await self.db.flush()
        total = Decimal("0")
        for it in args.items:
            line = (Decimal(str(it["quantity"])) * Decimal(str(it["unit_price"]))).quantize(
                Decimal("0.01")
            )
            self.db.add(
                PurchaseOrderItem(
                    organization_id=self.ctx.organization_id,
                    purchase_order_id=po.id,
                    product_name=it["product_name"],
                    quantity=Decimal(str(it["quantity"])),
                    unit_price=Decimal(str(it["unit_price"])),
                    line_total=line,
                )
            )
            total += line
        po.total_amount = total
        await self.db.flush()
        return DraftPOOutput(draft_po_id=po.id, status=po.status.value)
