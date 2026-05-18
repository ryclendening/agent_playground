from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(min_length=1)
    session_id: str = "default"
    trace_model: bool = True
    trace_tools: bool = True
    trace_context: bool = True


class TraceEvent(BaseModel):
    kind: str
    label: str
    payload: dict


class ChatResponse(BaseModel):
    session_id: str
    answer: str
    trace: list[TraceEvent]
