from react_agent_playground.memory.base import MemoryStore
from react_agent_playground.rag.base import SearchResult


def build_context(
    *,
    session_id: str,
    memory: MemoryStore,
    retrieved: list[SearchResult],
    max_messages: int,
) -> str:
    messages = memory.get_recent(session_id, max_messages)
    memory_block = "\n".join(f"{item['role']}: {item['content']}" for item in messages)
    rag_block = "\n".join(
        f"[{item.id} score={item.score:.2f}] {item.text}" for item in retrieved
    )

    sections = []
    if memory_block:
        sections.append(f"Recent conversation:\n{memory_block}")
    if rag_block:
        sections.append(f"Retrieved context:\n{rag_block}")
    return "\n\n".join(sections) if sections else "No prior context."
