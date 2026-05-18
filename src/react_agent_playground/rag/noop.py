from react_agent_playground.rag.base import SearchResult


class NoOpRetriever:
    async def search(self, query: str, *, limit: int = 5) -> list[SearchResult]:
        return []
