import json
import os
from typing import Any, Literal, TypedDict

from react_agent_playground.agent.context import build_context
from react_agent_playground.config import Settings
from react_agent_playground.mcp.client import FastMCPStdioClient
from react_agent_playground.mcp.types import ToolCall, ToolResult
from react_agent_playground.memory.base import MemoryStore
from react_agent_playground.rag.base import Retriever
from react_agent_playground.tracing.recorder import TraceRecorder


class AgentState(TypedDict, total=False):
    session_id: str
    user_input: str
    context: str
    scratchpad: list[str]
    step: int
    action: dict[str, Any] | None
    last_action: dict[str, Any] | None
    tool_result: ToolResult | None
    final: str | None


SYSTEM_PROMPT = """You are a ReAct playground agent.
You can either call one tool or finish. Respond with strict JSON only:
{{"thought":"brief reasoning","action":{{"tool":"tool_name","args":{{...}}}},"final":null}}
or
{{"thought":"brief reasoning","action":null,"final":"answer to the user"}}

Use tools when they help. Available tools:
{tools}

Context:
{context}

Scratchpad:
{scratchpad}
"""


class LangGraphReactAgent:
    def __init__(
        self,
        *,
        settings: Settings,
        memory: MemoryStore,
        retriever: Retriever,
        mcp_client: FastMCPStdioClient,
    ) -> None:
        self.settings = settings
        self.memory = memory
        self.retriever = retriever
        self.mcp_client = mcp_client

    async def run(self, *, session_id: str, user_input: str, trace: TraceRecorder) -> str:
        graph = self._compile_graph(trace)
        result = await graph.ainvoke(
            {
                "session_id": session_id,
                "user_input": user_input,
                "scratchpad": [],
                "step": 0,
                "action": None,
                "last_action": None,
                "tool_result": None,
                "final": None,
            }
        )
        answer = result.get("final") or "I could not produce a final answer."
        self.memory.append(session_id, "user", user_input)
        self.memory.append(session_id, "assistant", answer)
        return answer

    def _compile_graph(self, trace: TraceRecorder):
        from langgraph.graph import END, StateGraph

        graph = StateGraph(AgentState)
        graph.add_node("context", self._context_node(trace))
        graph.add_node("model", self._model_node(trace))
        graph.add_node("tool", self._tool_node(trace))
        graph.add_node("finalize", self._finalize_node(trace))

        graph.set_entry_point("context")
        graph.add_edge("context", "model")
        graph.add_conditional_edges(
            "model",
            self._route_after_model,
            {"tool": "tool", "finalize": "finalize"},
        )
        graph.add_conditional_edges(
            "tool",
            self._route_after_tool,
            {"model": "model", "finalize": "finalize"},
        )
        graph.add_edge("finalize", END)
        return graph.compile()

    def _context_node(self, trace: TraceRecorder):
        async def node(state: AgentState) -> AgentState:
            retrieved = await self.retriever.search(state["user_input"], limit=5)
            context = build_context(
                session_id=state["session_id"],
                memory=self.memory,
                retrieved=retrieved,
                max_messages=self.settings.context_max_messages,
            )
            trace.context(
                "context_built",
                {"max_messages": self.settings.context_max_messages, "retrieved": len(retrieved)},
            )
            return {"context": context}

        return node

    def _model_node(self, trace: TraceRecorder):
        async def node(state: AgentState) -> AgentState:
            if self._offline_mode() and state.get("tool_result"):
                result = state["tool_result"]
                return {"action": None, "final": result.content}

            tools = await self.mcp_client.list_tools()
            trace.tool(
                "list_tools",
                {"tools": [{"name": tool.name, "description": tool.description} for tool in tools]},
            )
            tool_text = "\n".join(f"- {tool.name}: {tool.description}" for tool in tools)
            scratchpad = "\n".join(state.get("scratchpad", [])) or "None."
            prompt = SYSTEM_PROMPT.format(
                tools=tool_text,
                context=state.get("context", "No context."),
                scratchpad=scratchpad,
            )
            raw = await self._call_model(prompt, state["user_input"])
            trace.model("model_response", {"raw": raw})
            parsed = self._parse_model_json(raw)
            if (
                state.get("tool_result")
                and parsed.get("action")
                and parsed.get("action") == state.get("last_action")
            ):
                trace.context("repeat_action_stopped", {"action": parsed["action"]})
                return {"action": None, "final": state["tool_result"].content}
            return {"action": parsed.get("action"), "final": parsed.get("final")}

        return node

    def _tool_node(self, trace: TraceRecorder):
        async def node(state: AgentState) -> AgentState:
            action = ToolCall(**(state.get("action") or {}))
            result = await self.mcp_client.call_tool(action.tool, action.args)
            step = state.get("step", 0) + 1
            scratchpad = [
                *state.get("scratchpad", []),
                f"Step {step}: called {action.tool} with {action.args}; result={result.content}",
            ]
            trace.tool("tool_call", {"tool": action.tool, "args": action.args, "result": result.content})
            return {
                "tool_result": result,
                "scratchpad": scratchpad,
                "step": step,
                "last_action": state.get("action"),
                "action": None,
            }

        return node

    def _finalize_node(self, trace: TraceRecorder):
        async def node(state: AgentState) -> AgentState:
            final = state.get("final")
            if not final and state.get("tool_result"):
                final = state["tool_result"].content
            if not final:
                final = "I reached the step limit before producing a final answer."
            trace.context("finalized", {"steps": state.get("step", 0)})
            return {"final": final}

        return node

    def _route_after_model(self, state: AgentState) -> Literal["tool", "finalize"]:
        if state.get("action") and state.get("step", 0) < self.settings.agent_max_steps:
            return "tool"
        return "finalize"

    def _route_after_tool(self, state: AgentState) -> Literal["model", "finalize"]:
        if state.get("step", 0) >= self.settings.agent_max_steps:
            return "finalize"
        return "model"

    async def _call_model(self, system_prompt: str, user_input: str) -> str:
        if self._offline_mode():
            return self._offline_demo_response(user_input)

        from langchain_core.messages import HumanMessage, SystemMessage
        from langchain_openai import ChatOpenAI

        model = ChatOpenAI(
            model=self.settings.openai_model,
            api_key=self.settings.openai_api_key,
            temperature=0,
        )
        response = await model.ainvoke([SystemMessage(content=system_prompt), HumanMessage(content=user_input)])
        return str(response.content)

    def _offline_mode(self) -> bool:
        return not os.getenv("OPENAI_API_KEY") and not self.settings.openai_api_key

    def _parse_model_json(self, raw: str) -> dict:
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            return {"action": None, "final": raw}
        return {"action": parsed.get("action"), "final": parsed.get("final")}

    def _offline_demo_response(self, user_input: str) -> str:
        lowered = user_input.lower()
        if any(token in lowered for token in ["calculate", "math", "+", "-", "*", "/"]):
            expression = user_input.replace("calculate", "").replace("math", "").strip()
            return json.dumps(
                {"thought": "Use the calculator tool in offline demo mode.", "action": {"tool": "calculator", "args": {"expression": expression}}, "final": None}
            )
        if "remember" in lowered or "note" in lowered:
            return json.dumps(
                {"thought": "Draft a memory note in offline demo mode.", "action": {"tool": "memory_note", "args": {"note": user_input}}, "final": None}
            )
        return json.dumps(
            {
                "thought": "No model key is configured, so provide an offline playground response.",
                "action": {"tool": "echo", "args": {"text": user_input}},
                "final": None,
            }
        )
