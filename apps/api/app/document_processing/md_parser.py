from __future__ import annotations

from app.document_processing.base import ParsedPage, Parser, ParseResult


class MarkdownParser(Parser):
    mime_types = ("text/markdown", "text/x-markdown")

    def parse(self, data: bytes) -> ParseResult:
        text = data.decode("utf-8", errors="replace")
        return ParseResult(pages=[ParsedPage(page=1, text=text)])
