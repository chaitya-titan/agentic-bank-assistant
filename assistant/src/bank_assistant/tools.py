"""The bank's tools, reached over MCP, and the fake-friendly seam in front of them.

The tools themselves live in the bank-tools folder and speak MCP over stdio, so
the assistant launches that program and talks to it. Tests put a fake here
instead, so they need neither the tools nor a running bank.
"""

from __future__ import annotations

import asyncio
from contextlib import AsyncExitStack
from typing import Any, Protocol

from mcp import StdioServerParameters
from mcp.client import Client

from .settings import Settings


class ToolsUnavailableError(RuntimeError):
    """Raised when the bank's tools cannot be reached."""


class BankTools(Protocol):
    """Anything that can list the bank's tools and run one. Tests supply a fake."""

    async def list_tools(self) -> list[dict[str, Any]]:  # pragma: no cover - a protocol
        """The tools, in the shape the model is given them."""
        ...

    async def call(
        self, name: str, arguments: dict[str, Any]
    ) -> str:  # pragma: no cover - a protocol
        """Runs one tool and gives back what it said, in words."""
        ...


class McpBankTools:
    """The real tools: the bank-tools MCP server, started as a child process.

    The connection is opened the first time it is needed and then kept, so the
    server is not started again for every question.
    """

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._client: Client | None = None
        self._stack: AsyncExitStack | None = None
        self._opening = asyncio.Lock()

    async def _connected(self) -> Client:
        async with self._opening:
            if self._client is not None:
                return self._client

            command, *arguments = self._settings.bank_tools_argv
            stack = AsyncExitStack()
            try:
                client = await stack.enter_async_context(
                    Client(
                        StdioServerParameters(command=command, args=arguments),
                        read_timeout_seconds=self._settings.request_timeout_seconds,
                    )
                )
            except Exception as error:  # noqa: BLE001 - any failure means "not reachable"
                await stack.aclose()
                raise ToolsUnavailableError(
                    f"Could not start the bank's tools "
                    f"({self._settings.bank_tools_command}): {error}"
                ) from error

            self._stack = stack
            self._client = client
            return client

    async def list_tools(self) -> list[dict[str, Any]]:
        client = await self._connected()
        try:
            listed = await client.list_tools()
        except Exception as error:  # noqa: BLE001
            raise ToolsUnavailableError(
                f"Could not read the bank's tools: {error}"
            ) from error
        return [as_model_tool(tool) for tool in listed.tools]

    async def call(self, name: str, arguments: dict[str, Any]) -> str:
        client = await self._connected()
        try:
            result = await client.call_tool(name, arguments)
        except Exception as error:  # noqa: BLE001
            raise ToolsUnavailableError(
                f"Could not run the tool {name}: {error}"
            ) from error
        return "\n".join(
            part.text for part in result.content if getattr(part, "text", None)
        )

    async def aclose(self) -> None:
        """Shuts the tools down. The app calls this when it stops."""
        stack, self._stack, self._client = self._stack, None, None
        if stack is not None:
            await stack.aclose()


def as_model_tool(tool: Any) -> dict[str, Any]:
    """Turns one MCP tool into the shape the model is given."""
    return {
        "type": "function",
        "function": {
            "name": tool.name,
            "description": tool.description or "",
            "parameters": tool.input_schema,
        },
    }
