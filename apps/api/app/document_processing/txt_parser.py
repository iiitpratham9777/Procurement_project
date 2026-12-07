from __future__ import annotations

from app.document_processing.base import ParseResult, ParsedPage, Parser


class TxtParser(Parser):
    mime_types = ("text/plain",)

    def parse(self, data: bytes) -> ParseResult:
        text = data.decode("utf-8", errors="replace")
        return ParseResult(pages=[ParsedPage(page=1, text=text)])
