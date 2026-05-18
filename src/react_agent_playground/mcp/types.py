from pydantic import BaseModel, Field


class ToolSpec(BaseModel):
    name: str
    description: str
    input_schema: dict = Field(default_factory=dict)


class ToolCall(BaseModel):
    tool: str
    args: dict = Field(default_factory=dict)


class ToolResult(BaseModel):
    tool: str
    ok: bool
    content: str
    raw: dict = Field(default_factory=dict)
