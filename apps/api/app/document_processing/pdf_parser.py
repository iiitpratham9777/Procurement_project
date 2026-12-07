from __future__ import annotations

import io
import logging

import pdfplumber

from app.document_processing.base import ParseResult, ParsedPage, Parser

log = logging.getLogger(__name__)


class PdfParser(Parser):
    mime_types = ("application/pdf",)

    def parse(self, data: bytes) -> ParseResult:
        pages: list[ParsedPage] = []
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            for i, page in enumerate(pdf.pages, start=1):
                text = page.extract_text() or ""
                pages.append(ParsedPage(page=i, text=text))
        return ParseResult(pages=pages)
