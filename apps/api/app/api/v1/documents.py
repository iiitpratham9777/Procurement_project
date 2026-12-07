from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_scoped_db, require
from app.db.base import DocumentKind
from app.document_processing.pipeline import ingest_document
from app.security.rbac import Permission
from app.security.tenant import TenantContext

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post("", status_code=201)
async def upload_document(
    file: UploadFile = File(...),
    kind: DocumentKind = Form(...),
    purchase_request_id: uuid.UUID | None = Form(default=None),
    ctx: TenantContext = Depends(require(Permission.DOC_UPLOAD)),
    db: AsyncSession = Depends(get_scoped_db),
):
    data = await file.read()
    doc = await ingest_document(
        db=db, ctx=ctx, filename=file.filename or "upload",
        mime=file.content_type or "application/octet-stream",
        data=data, kind=kind, purchase_request_id=purchase_request_id,
    )
    await db.commit()
    return {"id": str(doc.id), "parse_status": doc.parse_status}
