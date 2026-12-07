from __future__ import annotations

import uuid
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Date, ForeignKey, Numeric, String, Text
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, PurchaseRequestStatus, TimestampMixin, uuid_pk

if TYPE_CHECKING:
    from app.models.quotation import Quotation


class PurchaseRequest(Base, TimestampMixin):
    __tablename__ = "purchase_requests"
    __table_args__ = (CheckConstraint("estimated_budget >= 0", name="budget_nonneg"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    requester_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    department: Mapped[str] = mapped_column(String(80), nullable=False)
    priority: Mapped[str] = mapped_column(String(20), default="normal", nullable=False)
    expected_delivery_date: Mapped[date | None] = mapped_column(Date)
    estimated_budget: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="USD", nullable=False)
    status: Mapped[PurchaseRequestStatus] = mapped_column(
        SAEnum(PurchaseRequestStatus, name="pr_status_enum", native_enum=True),
        default=PurchaseRequestStatus.DRAFT,
        nullable=False,
        index=True,
    )

    items: Mapped[list[PurchaseRequestItem]] = relationship(back_populates="request", lazy="raise")
    quotations: Mapped[list[Quotation]] = relationship(back_populates="request", lazy="raise")


class PurchaseRequestItem(Base, TimestampMixin):
    __tablename__ = "purchase_request_items"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="quantity_positive"),
        CheckConstraint("estimated_unit_price >= 0", name="unit_price_nonneg"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    request_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("purchase_requests.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    product_name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    quantity: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    estimated_unit_price: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)

    request: Mapped[PurchaseRequest] = relationship(back_populates="items", lazy="raise")
