import os
import sys
from types import TracebackType

from mcp import ClientSession, StdioServerParameters, types
from mcp.client.stdio import stdio_client

from react_agent_playground.mcp.types import ToolResult, ToolSpec


class FastMCPStdioClient:
    """MCP stdio client adapter for the playground's bundled FastMCP server."""

    async def list_tools(self) -> list[ToolSpec]:
        async with self._session() as session:
            response = await session.list_tools()
            return [
                ToolSpec(
                    name=tool.name,
                    description=tool.description or "",
                    input_schema=tool.inputSchema,
                )
                for tool in response.tools
            ]

    async def call_tool(self, name: str, args: dict) -> ToolResult:
        async with self._session() as session:
            response = await session.call_tool(name, args)
            content = self._content_to_text(response.content)
            return ToolResult(
                tool=name,
                ok=not bool(response.isError),
                content=content,
                raw=response.model_dump(mode="json", by_alias=True),
            )

    def _session(self):
        server = StdioServerParameters(
            command=sys.executable,
            args=["-m", "react_agent_playground.mcp.dummy_server"],
        )
        return _MCPStdioSession(server)

    def _content_to_text(self, content: list[types.ContentBlock]) -> str:
        parts: list[str] = []
        for item in content:
            if isinstance(item, types.TextContent):
                parts.append(item.text)
            else:
                parts.append(item.model_dump_json())
        return "\n".join(parts)


class _MCPStdioSession:
    def __init__(self, server: StdioServerParameters) -> None:
        self.server = server
        self._stdio_cm = None
        self._session_cm = None
        self._errlog = None

    async def __aenter__(self) -> ClientSession:
        self._errlog = open(os.devnull, "w")
        self._stdio_cm = stdio_client(self.server, errlog=self._errlog)
        read, write = await self._stdio_cm.__aenter__()
        self._session_cm = ClientSession(read, write)
        session = await self._session_cm.__aenter__()
        await session.initialize()
        return session

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        if self._session_cm is not None:
            await self._session_cm.__aexit__(exc_type, exc, tb)
        if self._stdio_cm is not None:
            await self._stdio_cm.__aexit__(exc_type, exc, tb)
        if self._errlog is not None:
            self._errlog.close()


DummyMCPClient = FastMCPStdioClient
