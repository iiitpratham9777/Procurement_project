from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_scoped_db, require
from app.schemas.supplier import SupplierCreate, SupplierOut
from app.security.rbac import Permission
from app.security.tenant import TenantContext
from app.services.supplier_service import SupplierService

router = APIRouter(prefix="/suppliers", tags=["suppliers"])


@router.post("", response_model=SupplierOut, status_code=201)
async def create_supplier(
    body: SupplierCreate,
    ctx: TenantContext = Depends(require(Permission.SUPPLIER_WRITE)),
    db: AsyncSession = Depends(get_scoped_db),
):
    svc = SupplierService(db, ctx)
    sup = await svc.create(body)
    await db.commit()
    return sup


@router.get("", response_model=list[SupplierOut])
async def search_suppliers(
    q: str = Query(default="", max_length=100),
    ctx: TenantContext = Depends(require(Permission.SUPPLIER_READ)),
    db: AsyncSession = Depends(get_scoped_db),
):
    svc = SupplierService(db, ctx)
    return await svc.search(q)


@router.get("/{sid}", response_model=SupplierOut)
async def get_supplier(
    sid: uuid.UUID,
    ctx: TenantContext = Depends(require(Permission.SUPPLIER_READ)),
    db: AsyncSession = Depends(get_scoped_db),
):
    svc = SupplierService(db, ctx)
    return await svc.get(sid)
