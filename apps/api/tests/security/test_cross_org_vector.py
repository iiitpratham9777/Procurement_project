from __future__ import annotations

import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.db.base import Base, Role
from app.models.document import Document, DocumentChunk
from app.models.organization import Organization
from app.retrieval.embeddings import MockEmbeddings
from app.retrieval.vector_store import VectorStore
from app.security.tenant import TenantContext

TEST_DB_URL = "postgresql+asyncpg://procurement:procurement@postgres:5432/procurement_test"


@pytest.fixture(scope="module")
async def engine():
    eng = create_async_engine(TEST_DB_URL)
    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield eng
    await eng.dispose()


@pytest.mark.asyncio
async def test_cross_organization_vector_search_denied(engine, tmp_path):
    maker = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    emb = MockEmbeddings()
    async with maker() as s:
        a = Organization(id=uuid.uuid4(), name="A", slug=f"va-{uuid.uuid4().hex[:6]}")
        b = Organization(id=uuid.uuid4(), name="B", slug=f"vb-{uuid.uuid4().hex[:6]}")
        s.add_all([a, b])
        await s.flush()
        # Use persisted users while inserting records directly instead of running upload ingestion.
        # The cross-organization vectors are isolated at the database level.
        from app.core.security import hash_password
        from app.models.user import User

        ua = User(
            organization_id=a.id,
            email=f"ua-{uuid.uuid4().hex[:6]}@x.com",
            full_name="U",
            password_hash=hash_password("pw123456"),
            role=Role.EMPLOYEE,
        )
        s.add(ua)
        await s.flush()
        doc_a = Document(
            organization_id=a.id,
            uploaded_by=ua.id,
            kind="POLICY",
            filename="A Policy",
            mime_type="text/plain",
            size_bytes=10,
            sha256="x" * 64,
            storage_path=str(tmp_path / "a"),
        )
        doc_b = Document(
            organization_id=b.id,
            uploaded_by=ua.id,
            kind="POLICY",
            filename="B Policy",
            mime_type="text/plain",
            size_bytes=10,
            sha256="y" * 64,
            storage_path=str(tmp_path / "b"),
        )
        s.add_all([doc_a, doc_b])
        await s.flush()
        for d, txt in [(doc_a, "alpha content"), (doc_b, "beta content")]:
            v = (await emb.embed([txt]))[0]
            s.add(
                DocumentChunk(
                    organization_id=d.organization_id,
                    document_id=d.id,
                    chunk_index=0,
                    page=1,
                    content=txt,
                    embedding=v,
                )
            )
        await s.commit()

        store_a = VectorStore(
            s, TenantContext(organization_id=a.id, user_id=ua.id, role=Role.EMPLOYEE)
        )
        q = (await emb.embed(["beta content"]))[0]
        results = await store_a.search_all_documents(q, top_k=10)
        assert all(r.document_id == doc_a.id for r in results)
        assert not any("beta content" in r.content for r in results)
