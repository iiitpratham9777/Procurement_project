"""End-to-end workflow: submit PR, upload quotation, run to human pause."""

from __future__ import annotations

import io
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
async def setup(engine):
    maker = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    async with maker() as s:
        org = Organization(id=uuid.uuid4(), name="TestOrg", slug=f"t-{uuid.uuid4().hex[:6]}")
        s.add(org)
        await s.flush()
        emp = User(
            organization_id=org.id,
            email=f"emp-{uuid.uuid4().hex[:6]}@x.com",
            full_name="Emp",
            password_hash=hash_password("pw123456"),
            role=Role.EMPLOYEE,
        )
        mgr = User(
            organization_id=org.id,
            email=f"mgr-{uuid.uuid4().hex[:6]}@x.com",
            full_name="Mgr",
            password_hash=hash_password("pw123456"),
            role=Role.PROCUREMENT_MANAGER,
        )
        apr = User(
            organization_id=org.id,
            email=f"apr-{uuid.uuid4().hex[:6]}@x.com",
            full_name="Apr",
            password_hash=hash_password("pw123456"),
            role=Role.APPROVER,
        )
        s.add_all([emp, mgr, apr])
        await s.flush()
        s.add(
            Supplier(
                organization_id=org.id,
                name="Acme Corp",
                rating=Decimal("4.5"),
                delivery_performance=Decimal("90"),
            )
        )
        await s.flush()
        await s.commit()
        return {
            "org": org.id,
            "emp_token": create_access_token(
                user_id=emp.id, organization_id=org.id, role=emp.role.value
            ),
            "mgr_token": create_access_token(
                user_id=mgr.id, organization_id=org.id, role=mgr.role.value
            ),
            "apr_token": create_access_token(
                user_id=apr.id, organization_id=org.id, role=apr.role.value
            ),
        }


@pytest.mark.asyncio
async def test_full_workflow_pauses_at_human_approval(setup):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://t") as c:
        # 1. Create PR
        r = await c.post(
            "/api/v1/purchase-requests",
            json={
                "title": "Widget procurement",
                "description": "Need widgets",
                "department": "Engineering",
                "priority": "normal",
                "estimated_budget": "500.00",
                "currency": "USD",
                "items": [
                    {"product_name": "Widget", "quantity": "10", "estimated_unit_price": "12.50"}
                ],
            },
            headers={"Authorization": f"Bearer {setup['emp_token']}"},
        )
        assert r.status_code == 201, r.text
        pr_id = r.json()["id"]

        # 2. Transition (mgr) SUBMITTED
        for target in ["SUBMITTED", "UNDER_REVIEW", "AI_PROCESSING"]:
            r = await c.post(
                f"/api/v1/purchase-requests/{pr_id}/transition/{target}",
                headers={"Authorization": f"Bearer {setup['mgr_token']}"},
            )
            assert r.status_code == 200, f"{target}: {r.text}"

        # 3. Upload quotation document
        r = await c.post(
            "/api/v1/documents",
            files={
                "file": (
                    "q1.txt",
                    io.BytesIO(b"Quotation Q-001 Acme Corp Widget 10 units at 12.50 USD"),
                    "text/plain",
                )
            },
            data={"kind": "QUOTATION", "purchase_request_id": pr_id},
            headers={"Authorization": f"Bearer {setup['mgr_token']}"},
        )
        assert r.status_code == 201, r.text

        # 4. Start workflow
        r = await c.post(
            f"/api/v1/workflows/{pr_id}/start",
            headers={"Authorization": f"Bearer {setup['mgr_token']}"},
        )
        assert r.status_code == 200, r.text
        assert r.json()["status"] == "PAUSED"
        assert r.json()["current_step"] == "human_approval"
