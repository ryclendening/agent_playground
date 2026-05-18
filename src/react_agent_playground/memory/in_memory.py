from collections import defaultdict, deque


class InMemoryStore:
    def __init__(self, max_items_per_session: int = 200) -> None:
        self._messages: dict[str, deque[dict[str, str]]] = defaultdict(
            lambda: deque(maxlen=max_items_per_session)
        )

    def append(self, session_id: str, role: str, content: str) -> None:
        self._messages[session_id].append({"role": role, "content": content})

    def get_recent(self, session_id: str, limit: int) -> list[dict[str, str]]:
        if limit <= 0:
            return []
        return list(self._messages[session_id])[-limit:]

    def clear(self, session_id: str) -> None:
        self._messages.pop(session_id, None)
