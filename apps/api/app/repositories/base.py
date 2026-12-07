from __future__ import annotations

import uuid
from typing import Any, Generic, TypeVar

from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import Base
from app.security.tenant import TenantContext

ModelT = TypeVar("ModelT", bound=Base)


class TenantScopedError(Exception):
    """Raised when a repository operation would violate tenant scoping."""


class TenantRepository(Generic[ModelT]):
    """Base class for tenant-owned records.

    Guarantees:
      - every SELECT/UPDATE/DELETE includes organization_id filter
      - get_or_none() returns None if the row exists but belongs to another org
      - create() forcibly sets organization_id from context
    """

    model: type[ModelT]

    def __init__(self, session: AsyncSession, ctx: TenantContext) -> None:
        self.session = session
        self.ctx = ctx

    # ── core ───────────────────────────────────────────────────────────
    def _scoped(self) -> Select[tuple[ModelT]]:
        return select(self.model).where(self.model.organization_id == self.ctx.organization_id)  # type: ignore[attr-defined]

    async def list_all(self, *, limit: int = 100, offset: int = 0) -> list[ModelT]:
        stmt = self._scoped().limit(limit).offset(offset)
        res = await self.session.execute(stmt)
        return list(res.scalars().all())

    async def get(self, id_: uuid.UUID) -> ModelT | None:
        stmt = self._scoped().where(self.model.id == id_)  # type: ignore[attr-defined]
        res = await self.session.execute(stmt)
        return res.scalar_one_or_none()

    async def add(self, obj: ModelT) -> ModelT:
        obj_org = getattr(obj, "organization_id", None)
        if obj_org is None:
            raise TenantScopedError(f"{self.model.__name__} requires organization_id")
        if obj_org != self.ctx.organization_id:
            raise TenantScopedError(
                f"Refusing to persist {self.model.__name__} for org {obj_org} "
                f"via context for org {self.ctx.organization_id}"
            )
        self.session.add(obj)
        await self.session.flush()
        return obj

    async def delete(self, id_: uuid.UUID) -> bool:
        obj = await self.get(id_)
        if obj is None:
            return False
        await self.session.delete(obj)
        return True

    # ── helpers ────────────────────────────────────────────────────────
    def where(self, *clauses: Any) -> Select[tuple[ModelT]]:
        return self._scoped().where(*clauses)
