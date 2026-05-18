from typing import Protocol


class MemoryStore(Protocol):
    def append(self, session_id: str, role: str, content: str) -> None:
        """Append a message or note to memory."""

    def get_recent(self, session_id: str, limit: int) -> list[dict[str, str]]:
        """Return recent messages in chronological order."""

    def clear(self, session_id: str) -> None:
        """Clear a session's memory."""
