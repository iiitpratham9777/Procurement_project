from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class ParsedPage:
    page: int
    text: str


@dataclass
class ParseResult:
    pages: list[ParsedPage]

    @property
    def full_text(self) -> str:
        return "\n\n".join(p.text for p in self.pages if p.text.strip())


class Parser(ABC):
    mime_types: tuple[str, ...] = ()

    @abstractmethod
    def parse(self, data: bytes) -> ParseResult: ...
