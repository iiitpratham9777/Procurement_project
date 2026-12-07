from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_tenant_context
from app.core.exceptions import Unauthorized
from app.core.security import create_access_token, verify_password
from app.models.user import User
from app.schemas.auth import LoginRequest, MeResponse, TokenResponse
from app.security.tenant import TenantContext

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest, db: AsyncSession = Depends(get_db)):
    # Login looks up by email across orgs — user is not yet tenant-scoped.
    # This is the ONE endpoint that runs without a TenantContext.
    res = await db.execute(select(User).where(User.email == body.email, User.is_active.is_(True)))
    user = res.scalars().first()
    if not user or not verify_password(body.password, user.password_hash):
        raise Unauthorized("Invalid credentials")
    token = create_access_token(
        user_id=user.id, organization_id=user.organization_id, role=user.role.value
    )
    return TokenResponse(access_token=token)


@router.get("/me", response_model=MeResponse)
async def me(ctx: TenantContext = Depends(get_tenant_context), db: AsyncSession = Depends(get_db)):
    res = await db.execute(
        select(User).where(User.id == ctx.user_id, User.organization_id == ctx.organization_id)
    )
    user = res.scalar_one_or_none()
    if not user:
        raise Unauthorized()
    return MeResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=user.role,
        organization_id=user.organization_id,
    )
