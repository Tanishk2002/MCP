"""Gemini-powered LangChain agent that uses MCP tools exclusively."""
import asyncio
from dataclasses import dataclass, field
from typing import Any, AsyncIterator

from langchain_core.messages import AIMessage, HumanMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.prebuilt import create_react_agent

from client.mcp_client import MCPClient
from utils.config import config
from utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class AgentResponse:
    answer: str
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    error: str | None = None


class StudyAssistantAgent:
    """Wraps a LangGraph ReAct agent backed by Gemini and MCP tools."""

    def __init__(self) -> None:
        config.validate()
        config.setup_langsmith()
        self._llm = ChatGoogleGenerativeAI(
            model=config.gemini_model,
            google_api_key=config.gemini_api_key,
            temperature=0.3,
        )
        self._agent = None
        self._tools: list[Any] = []
        self._initialized = False

    # ── Initialisation ────────────────────────────────────────────────────────
    async def initialize(self) -> None:
        """Discover MCP tools and build the agent."""
        if self._initialized:
            return
        client = MCPClient()
        self._tools = await client.connect_and_discover()
        logger.info("Agent initialised with tools: %s", [t.name for t in self._tools])
        self._agent = create_react_agent(self._llm, self._tools)
        self._initialized = True

    def initialize_sync(self) -> None:
        asyncio.run(self.initialize())

    # ── Invocation ────────────────────────────────────────────────────────────
    def invoke(self, user_message: str, chat_history: list[dict[str, str]] | None = None) -> AgentResponse:
        if not self._initialized:
            self.initialize_sync()

        messages = self._build_messages(user_message, chat_history or [])
        logger.info("Invoking agent: '%s'", user_message[:80])

        try:
            result = self._agent.invoke({"messages": messages})
            return self._parse_result(result)
        except Exception as exc:
            logger.exception("Agent invocation failed")
            return AgentResponse(answer="", error=str(exc))

    async def invoke_async(
        self, user_message: str, chat_history: list[dict[str, str]] | None = None
    ) -> AgentResponse:
        if not self._initialized:
            await self.initialize()

        messages = self._build_messages(user_message, chat_history or [])
        try:
            result = await self._agent.ainvoke({"messages": messages})
            return self._parse_result(result)
        except Exception as exc:
            logger.exception("Async agent invocation failed")
            return AgentResponse(answer="", error=str(exc))

    async def stream_async(
        self, user_message: str, chat_history: list[dict[str, str]] | None = None
    ) -> AsyncIterator[str]:
        """Yield response tokens as they arrive."""
        if not self._initialized:
            await self.initialize()

        messages = self._build_messages(user_message, chat_history or [])
        try:
            async for chunk in self._agent.astream({"messages": messages}, stream_mode="values"):
                last_msg = chunk["messages"][-1]
                if isinstance(last_msg, AIMessage) and last_msg.content:
                    yield str(last_msg.content)
        except Exception as exc:
            logger.exception("Streaming failed")
            yield f"Error: {exc}"

    # ── Helpers ───────────────────────────────────────────────────────────────
    @staticmethod
    def _build_messages(user_message: str, history: list[dict[str, str]]) -> list:
        messages = []
        for turn in history:
            role = turn.get("role", "")
            content = turn.get("content", "")
            if role == "user":
                messages.append(HumanMessage(content=content))
            elif role == "assistant":
                messages.append(AIMessage(content=content))
        messages.append(HumanMessage(content=user_message))
        return messages

    @staticmethod
    def _parse_result(result: dict[str, Any]) -> AgentResponse:
        messages = result.get("messages", [])
        tool_calls: list[dict[str, Any]] = []
        answer = ""

        for msg in messages:
            if hasattr(msg, "tool_calls") and msg.tool_calls:
                for tc in msg.tool_calls:
                    tool_calls.append({"tool": tc["name"], "args": tc["args"]})
            if isinstance(msg, AIMessage) and msg.content and not getattr(msg, "tool_calls", None):
                answer = str(msg.content)

        return AgentResponse(answer=answer, tool_calls=tool_calls)

    @property
    def available_tools(self) -> list[str]:
        return [t.name for t in self._tools]
