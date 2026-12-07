from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document import Document, DocumentChunk
from app.models.policy import PolicyChunk
from app.retrieval.embeddings import get_embedding_provider
from app.security.tenant import TenantContext


class EmbeddingService:
    def __init__(self, db: AsyncSession, ctx: TenantContext):
        self.db = db
        self.ctx = ctx
        self.provider = get_embedding_provider()

    async def embed_document(self, doc_id: uuid.UUID) -> int:
        res = await self.db.execute(
            select(DocumentChunk)
            .where(
                DocumentChunk.organization_id == self.ctx.organization_id,
                DocumentChunk.document_id == doc_id,
            )
            .order_by(DocumentChunk.chunk_index)
        )
        chunks = list(res.scalars().all())
        if not chunks:
            return 0
        vectors = await self.provider.embed([c.content for c in chunks])
        for c, v in zip(chunks, vectors, strict=True):
            c.embedding = v
        await self.db.flush()

        doc_res = await self.db.execute(
            select(Document).where(
                Document.organization_id == self.ctx.organization_id, Document.id == doc_id
            )
        )
        doc = doc_res.scalar_one_or_none()
        if doc and doc.kind.value == "POLICY":
            # Mirror into policy_chunks for dedicated policy retrieval.
            for c, v in zip(chunks, vectors, strict=True):
                self.db.add(PolicyChunk(
                    organization_id=self.ctx.organization_id,
                    document_id=doc.id,
                    chunk_id=c.id,
                    policy_name=doc.filename,
                    page=c.page,
                    content=c.content,
                    embedding=v,
                ))
            await self.db.flush()
        return len(chunks)
