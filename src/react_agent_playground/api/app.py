from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from react_agent_playground.agent.graph import LangGraphReactAgent
from react_agent_playground.config import get_settings
from react_agent_playground.mcp.client import FastMCPStdioClient
from react_agent_playground.memory.in_memory import InMemoryStore
from react_agent_playground.rag.noop import NoOpRetriever
from react_agent_playground.schemas import ChatRequest, ChatResponse
from react_agent_playground.tracing.recorder import TraceControls, TraceRecorder

ROOT = Path(__file__).resolve().parents[1]
STATIC_DIR = ROOT / "ui" / "static"

app = FastAPI(title="ReAct Agent Playground")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

settings = get_settings()
memory = InMemoryStore()
agent = LangGraphReactAgent(
    settings=settings,
    memory=memory,
    retriever=NoOpRetriever(),
    mcp_client=FastMCPStdioClient(),
)


@app.get("/")
async def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
async def health() -> dict:
    return {"ok": True, "model": settings.openai_model}


@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    trace = TraceRecorder(
        TraceControls(
            model=request.trace_model,
            tools=request.trace_tools,
            context=request.trace_context,
        )
    )
    answer = await agent.run(
        session_id=request.session_id,
        user_input=request.message,
        trace=trace,
    )
    return ChatResponse(session_id=request.session_id, answer=answer, trace=trace.events)


@app.delete("/api/sessions/{session_id}")
async def clear_session(session_id: str) -> dict:
    memory.clear(session_id)
    return {"ok": True}


def main() -> None:
    import uvicorn

    uvicorn.run("react_agent_playground.api.app:app", host="127.0.0.1", port=8000, reload=True)
