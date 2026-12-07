from __future__ import annotations

import uuid
from collections.abc import AsyncIterator

from fastapi import Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import Forbidden, Unauthorized
from app.core.security import decode_token
from app.db.base import Role
from app.db.session import SessionLocal, set_session_tenant
from app.security.rbac import Permission, has_permission
from app.security.tenant import TenantContext


async def get_db() -> AsyncIterator[AsyncSession]:
    async with SessionLocal() as session:
        yield session


async def get_tenant_context(
    authorization: str | None = Header(default=None),
) -> TenantContext:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise Unauthorized()
    token = authorization.split(" ", 1)[1].strip()
    claims = decode_token(token)
    try:
        ctx = TenantContext(
            organization_id=uuid.UUID(claims["org"]),
            user_id=uuid.UUID(claims["sub"]),
            role=Role(claims["role"]),
        )
    except (KeyError, ValueError) as exc:
        raise Unauthorized("Malformed token claims") from exc
    return ctx


async def get_scoped_db(
    ctx: TenantContext = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
) -> AsyncIterator[AsyncSession]:
    # Activates Postgres RLS for this transaction.
    set_session_tenant(db, str(ctx.organization_id))
    await db.execute(__import__("sqlalchemy").text("SELECT 1"))
    yield db


def require(perm: Permission):
    async def _dep(ctx: TenantContext = Depends(get_tenant_context)) -> TenantContext:
        if not has_permission(ctx.role, perm):
            raise Forbidden()
        return ctx
    return _dep
