from react_agent_playground.agent.context import build_context
from react_agent_playground.memory.in_memory import InMemoryStore


def test_memory_returns_recent_messages_in_order():
    memory = InMemoryStore()
    memory.append("s", "user", "one")
    memory.append("s", "assistant", "two")
    memory.append("s", "user", "three")

    assert memory.get_recent("s", 2) == [
        {"role": "assistant", "content": "two"},
        {"role": "user", "content": "three"},
    ]


def test_context_includes_recent_conversation():
    memory = InMemoryStore()
    memory.append("s", "user", "hello")

    context = build_context(session_id="s", memory=memory, retrieved=[], max_messages=4)

    assert "Recent conversation" in context
    assert "user: hello" in context
