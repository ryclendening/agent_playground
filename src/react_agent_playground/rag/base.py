from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class SearchResult:
    id: str
    text: str
    score: float
    metadata: dict


class Retriever(Protocol):
    async def search(self, query: str, *, limit: int = 5) -> list[SearchResult]:
        """Return ranked context snippets for a query."""
