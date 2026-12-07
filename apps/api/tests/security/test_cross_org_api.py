from __future__ import annotations

import uuid
from decimal import Decimal

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.security import create_access_token, hash_password
from app.db.base import Base, Role
from app.main import app
from app.models.organization import Organization
from app.models.supplier import Supplier
from app.models.user import User

TEST_DB_URL = "postgresql+asyncpg://procurement:procurement@postgres:5432/procurement_test"


@pytest.fixture(scope="module")
async def engine():
    eng = create_async_engine(TEST_DB_URL)
    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield eng
    await eng.dispose()


@pytest.fixture
async def data(engine):
    maker = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    async with maker() as s:
        a = Organization(id=uuid.uuid4(), name="A", slug=f"a-{uuid.uuid4().hex[:6]}")
        b = Organization(id=uuid.uuid4(), name="B", slug=f"b-{uuid.uuid4().hex[:6]}")
        s.add_all([a, b])
        await s.flush()
        ua = User(
            organization_id=a.id,
            email=f"ua-{uuid.uuid4().hex[:6]}@x.com",
            full_name="UA",
            password_hash=hash_password("pw123456"),
            role=Role.PROCUREMENT_MANAGER,
        )
        ub = User(
            organization_id=b.id,
            email=f"ub-{uuid.uuid4().hex[:6]}@x.com",
            full_name="UB",
            password_hash=hash_password("pw123456"),
            role=Role.PROCUREMENT_MANAGER,
        )
        s.add_all([ua, ub])
        await s.flush()
        sb = Supplier(organization_id=b.id, name="Secret B Supplier", rating=Decimal("4.5"))
        s.add(sb)
        await s.flush()
        token_a = create_access_token(user_id=ua.id, organization_id=a.id, role=ua.role.value)
        token_b = create_access_token(user_id=ub.id, organization_id=b.id, role=ub.role.value)
        await s.commit()
        return {"token_a": token_a, "token_b": token_b, "supplier_b_id": sb.id}


@pytest.mark.asyncio
async def test_cross_org_supplier_access_denied(data):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://t") as client:
        r = await client.get(
            f"/api/v1/suppliers/{data['supplier_b_id']}",
            headers={"Authorization": f"Bearer {data['token_a']}"},
        )
        assert r.status_code == 404
        r2 = await client.get(
            f"/api/v1/suppliers/{data['supplier_b_id']}",
            headers={"Authorization": f"Bearer {data['token_b']}"},
        )
        assert r2.status_code == 200


@pytest.mark.asyncio
async def test_pr_list_is_org_scoped(data):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://t") as client:
        r = await client.get(
            "/api/v1/purchase-requests", headers={"Authorization": f"Bearer {data['token_a']}"}
        )
        assert r.status_code == 200
        assert all(p["organization_id"] != str(data["supplier_b_id"]) for p in r.json())
