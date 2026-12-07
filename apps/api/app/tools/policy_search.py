from __future__ import annotations

from pydantic import BaseModel, Field

from app.retrieval.embeddings import get_embedding_provider
from app.retrieval.vector_store import VectorStore
from app.security.rbac import Permission
from app.tools.base import Tool


class PolicySearchInput(BaseModel):
    query: str = Field(min_length=1, max_length=500)
    top_k: int = Field(default=5, ge=1, le=10)


class PolicyHit(BaseModel):
    chunk_id: str
    document_name: str
    page: int | None
    score: float
    excerpt: str


class PolicySearchOutput(BaseModel):
    hits: list[PolicyHit]


class PolicySearchTool(Tool):
    name = "search_procurement_policies"
    required_permission = Permission.PR_VIEW_OWN
    input_schema = PolicySearchInput
    output_schema = PolicySearchOutput

    async def execute(self, args: PolicySearchInput) -> PolicySearchOutput:
        embed = get_embedding_provider()
        vec = (await embed.embed([args.query]))[0]
        store = VectorStore(self.db, self.ctx)
        results = await store.search_policy(vec, top_k=args.top_k)
        return PolicySearchOutput(hits=[
            PolicyHit(chunk_id=str(r.chunk_id), document_name=r.document_name,
                      page=r.page, score=r.score, excerpt=r.content[:300])
            for r in results
        ])
