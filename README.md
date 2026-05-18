# ReAct Agent Playground

A Python playground for experimenting with ReAct-style agents, MCP-style tool servers, memory, RAG/hybrid search adapters, trace control, and context management.

The default runtime is LangGraph with OpenAI ChatGPT models. The project does not force a virtualenv. Use any active pip or conda environment you like.

## Setup

```bash
cp .env.example .env
python3 -m pip install -e ".[dev]"
```

For conda:

```bash
conda env create -f environment.yml
conda activate agent-playground
```

Set `OPENAI_API_KEY` in `.env`, then run:

```bash
agent-playground
```

Open http://127.0.0.1:8000.

## What Is Included

- FastAPI backend serving a small web UI.
- LangGraph ReAct loop with explicit context, model, tool, and finalization nodes.
- FastMCP stdio server with `echo`, `calculator`, and `memory_note` tools.
- Official MCP Python SDK client adapter using `ClientSession` and `stdio_client`.
- Memory protocol with an in-memory implementation.
- RAG/search protocol with a no-op implementation ready to replace.
- Trace recorder with switchable model/tool/context events.
- Context manager that trims message history by count.

## Basic ReAct Loop

This playground uses a small custom ReAct policy on top of LangGraph primitives. The model does not execute tools directly. It returns structured JSON describing either a tool action or a final answer, and the graph decides what to do next.

```text
context -> model -> tool -> model -> tool -> ... -> finalize
```

The loop works like this:

- `context` builds the prompt context from recent memory and retriever results.
- `model` lists MCP tools, injects tool descriptions into the prompt, calls the LLM, and parses its JSON response.
- If the model returns an `action`, the graph routes to `tool`.
- `tool` calls the selected MCP tool, appends the observation to the scratchpad, and increments the step count.
- The graph routes back to `model` until the model returns `final` or the max step count is reached.
- `finalize` returns the final answer, or falls back to the latest tool result when needed.

The model response shape is:

```json
{
  "thought": "brief reasoning",
  "action": {
    "tool": "tool_name",
    "args": {}
  },
  "final": null
}
```

or:

```json
{
  "thought": "brief reasoning",
  "action": null,
  "final": "answer to the user"
}
```

## Useful Commands

```bash
python -m pytest
python -m ruff check src tests
python -m uvicorn react_agent_playground.api.app:app --reload
```

## Extension Points

- Add memory backends under `src/react_agent_playground/memory`.
- Add retrieval/hybrid search backends under `src/react_agent_playground/rag`.
- Add or swap MCP servers under `src/react_agent_playground/mcp`.
- Change graph routing or add nodes in `src/react_agent_playground/agent/graph.py`.
- Add trace filters/exporters in `src/react_agent_playground/tracing`.
