from __future__ import annotations

import uuid
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document import Document, DocumentChunk
from app.models.policy import PolicyChunk
from app.security.tenant import TenantContext


@dataclass
class RetrievedChunk:
    chunk_id: uuid.UUID
    document_id: uuid.UUID
    document_name: str
    page: int | None
    content: str
    score: float


class VectorStore:
    def __init__(self, db: AsyncSession, ctx: TenantContext):
        self.db = db
        self.ctx = ctx

    async def search_policy(
        self, query_embedding: list[float], *, top_k: int = 8
    ) -> list[RetrievedChunk]:
        distance = PolicyChunk.embedding.cosine_distance(query_embedding).label("d")
        stmt = (
            select(PolicyChunk, distance)
            .where(PolicyChunk.organization_id == self.ctx.organization_id)
            .where(PolicyChunk.embedding.is_not(None))
            .order_by(distance)
            .limit(top_k)
        )
        rows = (await self.db.execute(stmt)).all()
        out: list[RetrievedChunk] = []
        for pc, d in rows:
            out.append(RetrievedChunk(
                chunk_id=pc.chunk_id, document_id=pc.document_id,
                document_name=pc.policy_name, page=pc.page,
                content=pc.content, score=float(1 - d),
            ))
        return out

    async def search_all_documents(
        self, query_embedding: list[float], *, top_k: int = 8
    ) -> list[RetrievedChunk]:
        distance = DocumentChunk.embedding.cosine_distance(query_embedding).label("d")
        stmt = (
            select(DocumentChunk, Document.filename, distance)
            .join(Document, DocumentChunk.document_id == Document.id)
            .where(DocumentChunk.organization_id == self.ctx.organization_id)
            .where(DocumentChunk.embedding.is_not(None))
            .order_by(distance)
            .limit(top_k)
        )
        rows = (await self.db.execute(stmt)).all()
        return [
            RetrievedChunk(
                chunk_id=c.id, document_id=c.document_id, document_name=name,
                page=c.page, content=c.content, score=float(1 - d),
            )
            for c, name, d in rows
        ]
