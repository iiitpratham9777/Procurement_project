from __future__ import annotations

from dataclasses import dataclass

from app.document_processing.base import ParseResult


@dataclass
class Chunk:
    page: int
    index: int
    text: str


def chunk_pages(result: ParseResult, *, max_chars: int = 1200, overlap: int = 150) -> list[Chunk]:
    chunks: list[Chunk] = []
    idx = 0
    for page in result.pages:
        text = page.text.strip()
        if not text:
            continue
        start = 0
        while start < len(text):
            end = min(start + max_chars, len(text))
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(Chunk(page=page.page, index=idx, text=chunk))
                idx += 1
            if end == len(text):
                break
            start = end - overlap
    return chunks
