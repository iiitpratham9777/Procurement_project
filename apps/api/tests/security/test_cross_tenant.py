"""End-to-end tenant isolation test at repo layer.

API-layer variant arrives in Phase 3 once auth + routes exist.
"""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.db.base import Base, Role
from app.models.organization import Organization
from app.models.supplier import Supplier
from app.repositories.supplier_repo import SupplierRepository
from app.security.tenant import TenantContext

TEST_DB_URL = "postgresql+asyncpg://procurement:procurement@localhost:5432/procurement_test"


@pytest.fixture(scope="module")
async def engine():
    eng = create_async_engine(TEST_DB_URL)
    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield eng
    await eng.dispose()


@pytest.mark.asyncio
async def test_cross_organization_supplier_access_denied(engine):
    maker = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    async with maker() as s:
        a = Organization(id=uuid.uuid4(), name="Org A", slug="org-a-x")
        b = Organization(id=uuid.uuid4(), name="Org B", slug="org-b-x")
        s.add_all([a, b])
        await s.flush()
        sup_b = Supplier(organization_id=b.id, name="Secret Supplier")
        s.add(sup_b)
        await s.flush()

        repo_a = SupplierRepository(
            s,
            TenantContext(
                organization_id=a.id, user_id=uuid.uuid4(), role=Role.PROCUREMENT_MANAGER
            ),
        )
        assert await repo_a.get(sup_b.id) is None
        assert all(x.organization_id == a.id for x in await repo_a.list_all())
