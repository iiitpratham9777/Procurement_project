from __future__ import annotations

import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.db.base import Base, Role
from app.models.organization import Organization
from app.models.supplier import Supplier
from app.repositories.base import TenantScopedError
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


@pytest.fixture
async def session(engine):
    maker = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    async with maker() as s:
        yield s
        await s.rollback()


@pytest.fixture
async def two_orgs(session: AsyncSession):
    a = Organization(id=uuid.uuid4(), name="Org A", slug="org-a")
    b = Organization(id=uuid.uuid4(), name="Org B", slug="org-b")
    session.add_all([a, b])
    await session.flush()
    return a, b


def ctx(org: Organization) -> TenantContext:
    return TenantContext(
        organization_id=org.id, user_id=uuid.uuid4(), role=Role.PROCUREMENT_MANAGER
    )


@pytest.mark.asyncio
async def test_repository_list_is_org_scoped(session, two_orgs):
    a, b = two_orgs
    session.add_all(
        [
            Supplier(organization_id=a.id, name="A Supplier"),
            Supplier(organization_id=b.id, name="B Supplier"),
        ]
    )
    await session.flush()

    repo_a = SupplierRepository(session, ctx(a))
    repo_b = SupplierRepository(session, ctx(b))

    a_results = await repo_a.list_all()
    b_results = await repo_b.list_all()

    assert [s.name for s in a_results] == ["A Supplier"]
    assert [s.name for s in b_results] == ["B Supplier"]


@pytest.mark.asyncio
async def test_get_returns_none_for_cross_tenant(session, two_orgs):
    a, b = two_orgs
    supplier_b = Supplier(organization_id=b.id, name="B Supplier")
    session.add(supplier_b)
    await session.flush()

    repo_a = SupplierRepository(session, ctx(a))
    assert await repo_a.get(supplier_b.id) is None


@pytest.mark.asyncio
async def test_add_rejects_wrong_org(session, two_orgs):
    a, b = two_orgs
    repo_a = SupplierRepository(session, ctx(a))
    with pytest.raises(TenantScopedError):
        await repo_a.add(Supplier(organization_id=b.id, name="Leak"))
