"""The language model behind the assistant, and the fake-friendly seam in front of it.

The model is now given tools as well as words, so a reply can be either an
answer or a request to run a tool.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol

import httpx

from .settings import Settings


class ModelUnavailableError(RuntimeError):
    """Raised when the model cannot be reached or answers with an error."""


@dataclass(frozen=True)
class ToolCall:
    """One tool the model asked for, and what it asked to pass in.

    What it asked for is only ever a request. See safety.py for who decides.
    """

    name: str
    arguments: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ModelReply:
    """What came back: words for the customer, tools the model wants, or both."""

    text: str = ""
    tool_calls: tuple[ToolCall, ...] = ()

    @property
    def wants_tools(self) -> bool:
        return bool(self.tool_calls)


class LanguageModel(Protocol):
    """Anything that can answer a conversation. Tests supply a fake."""

    async def reply(
        self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]
    ) -> ModelReply:  # pragma: no cover - a protocol
        ...


class OllamaModel:
    """Talks to a model running locally under Ollama."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    async def reply(
        self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]
    ) -> ModelReply:
        body: dict[str, Any] = {
            "model": self._settings.model,
            "messages": messages,
            "stream": False,
            # Keep answers steady: the same question gives the same answer.
            "options": {"temperature": 0},
        }
        if tools:
            body["tools"] = tools

        try:
            async with httpx.AsyncClient(
                timeout=self._settings.request_timeout_seconds
            ) as client:
                response = await client.post(
                    f"{self._settings.ollama_url.rstrip('/')}/api/chat", json=body
                )
                response.raise_for_status()
        except httpx.HTTPError as error:
            raise ModelUnavailableError(
                f"Could not reach the model {self._settings.model!r}: {error}"
            ) from error

        return _read_reply(response.json())


def _read_reply(body: dict[str, Any]) -> ModelReply:
    """Reads Ollama's answer: the words it said and the tools it asked for."""
    message = body.get("message") or {}
    calls = []
    for asked in message.get("tool_calls") or []:
        function = asked.get("function") or {}
        name = function.get("name")
        if not name:
            continue
        arguments = function.get("arguments")
        calls.append(
            ToolCall(name=name, arguments=dict(arguments) if arguments else {})
        )
    return ModelReply(
        text=(message.get("content") or "").strip(), tool_calls=tuple(calls)
    )
