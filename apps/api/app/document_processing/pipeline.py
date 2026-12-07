from __future__ import annotations

import hashlib
import tempfile
import uuid
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import ValidationFailed
from app.core.logging import get_logger
from app.db.base import DocumentKind
from app.document_processing.base import Parser
from app.document_processing.chunking import chunk_pages
from app.document_processing.md_parser import MarkdownParser
from app.document_processing.pdf_parser import PdfParser
from app.document_processing.txt_parser import TxtParser
from app.models.document import Document, DocumentChunk
from app.security.tenant import TenantContext

log = get_logger(__name__)
_settings = get_settings()

PARSERS: list[Parser] = [PdfParser(), TxtParser(), MarkdownParser()]
UPLOAD_DIR = Path(tempfile.gettempdir()) / "procurement-ai" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def _pick_parser(mime: str) -> Parser | None:
    for parser in PARSERS:
        if mime in parser.mime_types:
            return parser
    return None


def _validate_upload(filename: str, mime: str, size: int) -> None:
    max_bytes = _settings.max_upload_mb * 1024 * 1024
    if size <= 0:
        raise ValidationFailed("Empty file")
    if size > max_bytes:
        raise ValidationFailed(f"File exceeds {_settings.max_upload_mb}MB")
    if _pick_parser(mime) is None:
        raise ValidationFailed(f"Unsupported MIME type: {mime}")


async def ingest_document(
    *,
    db: AsyncSession,
    ctx: TenantContext,
    filename: str,
    mime: str,
    data: bytes,
    kind: DocumentKind,
    purchase_request_id: uuid.UUID | None,
) -> Document:
    _validate_upload(filename, mime, len(data))
    sha = hashlib.sha256(data).hexdigest()
    doc_id = uuid.uuid4()
    path = UPLOAD_DIR / f"{doc_id}-{filename}"
    path.write_bytes(data)

    doc = Document(
        id=doc_id,
        organization_id=ctx.organization_id,
        uploaded_by=ctx.user_id,
        purchase_request_id=purchase_request_id,
        kind=kind,
        filename=filename,
        mime_type=mime,
        size_bytes=len(data),
        sha256=sha,
        storage_path=str(path),
        parse_status="pending",
    )
    db.add(doc)
    await db.flush()

    parser = _pick_parser(mime)
    assert parser is not None
    try:
        parsed = parser.parse(data)
    except Exception as exc:
        doc.parse_status = "failed"
        await db.flush()
        log.warning("doc.parse.failed", doc_id=str(doc.id), error=str(exc))
        return doc

    if not parsed.full_text.strip():
        doc.parse_status = "empty"
        await db.flush()
        return doc

    doc.extracted_text_hash = hashlib.sha256(parsed.full_text.encode()).hexdigest()

    for chunk in chunk_pages(parsed):
        db.add(
            DocumentChunk(
                organization_id=ctx.organization_id,
                document_id=doc.id,
                chunk_index=chunk.index,
                page=chunk.page,
                content=chunk.text,
            )
        )
    doc.parse_status = "parsed"
    await db.flush()
    return doc
