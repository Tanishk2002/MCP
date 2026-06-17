"""MCP Client — connects to MCP Server, discovers tools, wraps as LangChain tools."""
import asyncio
import json
from typing import Any

from langchain_core.tools import StructuredTool
from mcp import ClientSession
from mcp.client.sse import sse_client
from pydantic import create_model
from pydantic.fields import FieldInfo

from utils.config import config
from utils.logger import get_logger

logger = get_logger(__name__)


class MCPClient:
    """Manages connection to the MCP Server and exposes tools as LangChain StructuredTools."""

    def __init__(self) -> None:
        self._base_url = f"http://{config.mcp_server_host}:{config.mcp_server_port}/sse"
        self._tools: list[StructuredTool] = []
        self._raw_tools: list[Any] = []

    # ── Connection & discovery ───────────────────────────────────────────────
    async def connect_and_discover(self) -> list[StructuredTool]:
        """Open SSE session, discover MCP tools, return as LangChain tools."""
        logger.info("Connecting to MCP Server at %s", self._base_url)
        async with sse_client(self._base_url) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools_response = await session.list_tools()
                self._raw_tools = tools_response.tools
                logger.info("Discovered %d MCP tools", len(self._raw_tools))
                self._tools = [self._wrap_tool(session, tool) for tool in self._raw_tools]
        return self._tools

    # ── Tool wrapping ────────────────────────────────────────────────────────
    def _wrap_tool(self, session: ClientSession, mcp_tool: Any) -> StructuredTool:
        """Wrap a single MCP tool as a LangChain StructuredTool."""
        tool_name: str = mcp_tool.name
        description: str = mcp_tool.description or tool_name
        schema: dict[str, Any] = mcp_tool.inputSchema or {}

        # Build a Pydantic model from the JSON schema properties
        fields: dict[str, Any] = {}
        properties = schema.get("properties", {})
        required_fields = set(schema.get("required", []))
        for field_name, field_schema in properties.items():
            python_type = self._json_type_to_python(field_schema)
            default = ... if field_name in required_fields else None
            fields[field_name] = (python_type, FieldInfo(default=default, description=field_schema.get("description", "")))

        ArgsModel = create_model(f"{tool_name}_args", **fields)  # type: ignore[call-overload]

        async def _async_invoke(**kwargs: Any) -> str:
            async with sse_client(self._base_url) as (read, write):
                async with ClientSession(read, write) as sess:
                    await sess.initialize()
                    logger.info("Invoking MCP tool '%s' with args: %s", tool_name, kwargs)
                    result = await sess.call_tool(tool_name, arguments=kwargs)
                    content = result.content
                    if content and hasattr(content[0], "text"):
                        return content[0].text
                    return json.dumps({"result": str(content)})

        def _sync_invoke(**kwargs: Any) -> str:
            return asyncio.run(_async_invoke(**kwargs))

        return StructuredTool(
            name=tool_name,
            description=description,
            args_schema=ArgsModel,
            func=_sync_invoke,
            coroutine=_async_invoke,
        )

    @staticmethod
    def _json_type_to_python(field_schema: dict[str, Any]) -> type:
        type_map: dict[str, type] = {
            "string": str,
            "integer": int,
            "number": float,
            "boolean": bool,
            "array": list,
            "object": dict,
        }
        return type_map.get(field_schema.get("type", "string"), str)

    @property
    def tools(self) -> list[StructuredTool]:
        return self._tools

    @property
    def tool_names(self) -> list[str]:
        return [t.name for t in self._tools]
