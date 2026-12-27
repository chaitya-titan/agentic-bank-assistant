"""Shared fixtures.

Every test here uses a fake model and fake tools, so nothing goes out to
Ollama, to the bank's tools, or to the bank.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from bank_assistant.llm import ModelReply, ModelUnavailableError, ToolCall
from bank_assistant.main import app, get_model, get_tools
from bank_assistant.tools import ToolsUnavailableError

#: The two customers the task's table uses.
ASHA_OPENING_BALANCE = 1000
RAVI_OPENING_BALANCE = 500


class FakeModel:
    """Stands in for the real model.

    Give it a script: each turn it hands back the next planned reply, and keeps
    the conversation it was sent so a test can look at it. Once the script runs
    out it repeats the last reply, so a test never trips over a short script.
    """

    def __init__(self, *script: ModelReply) -> None:
        self.script: list[ModelReply] = list(script) or [ModelReply(text="A fixed answer.")]
        self.conversations: list[list[dict[str, Any]]] = []
        self.offered_tools: list[list[dict[str, Any]]] = []

    def will_say(self, *script: ModelReply) -> "FakeModel":
        self.script = list(script)
        return self

    async def reply(
        self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]
    ) -> ModelReply:
        self.conversations.append([dict(message) for message in messages])
        self.offered_tools.append(list(tools))
        return self.script.pop(0) if len(self.script) > 1 else self.script[0]

    @property
    def turns(self) -> int:
        return len(self.conversations)

    @property
    def last_conversation(self) -> list[dict[str, Any]]:
        assert self.conversations, "The model was never asked anything"
        return self.conversations[-1]

    @property
    def system_message(self) -> str:
        return str(self.last_conversation[0]["content"])

    @property
    def tool_results(self) -> list[str]:
        """Everything the tools told the model, in order."""
        return [
            str(message["content"])
            for message in self.last_conversation
            if message.get("role") == "tool"
        ]

    @property
    def tool_names_offered(self) -> set[str]:
        assert self.offered_tools, "The model was never asked anything"
        return {tool["function"]["name"] for tool in self.offered_tools[-1]}


class BrokenModel:
    """A model that cannot be reached."""

    async def reply(
        self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]
    ) -> ModelReply:
        raise ModelUnavailableError("Could not reach the model 'llama3.2:3b'")


class FakeBankTools:
    """The bank's five tools, over a bank kept in memory.

    The answers are worded the way the real tools word them, and the refusals
    are the bank's own, so the assistant is driven against tool-shaped replies.
    """

    def __init__(self) -> None:
        self.accounts: dict[str, int] = {
            "Asha": ASHA_OPENING_BALANCE,
            "Ravi": RAVI_OPENING_BALANCE,
        }
        self.transfers: list[dict[str, Any]] = []
        #: Every call that actually reached a tool, after safety had its say.
        self.calls: list[tuple[str, dict[str, Any]]] = []

    def balance_of(self, name: str) -> int:
        return self.accounts[name]

    async def list_tools(self) -> list[dict[str, Any]]:
        return [_as_model_tool(name, schema) for name, schema in _TOOL_SCHEMAS.items()]

    async def call(self, name: str, arguments: dict[str, Any]) -> str:
        self.calls.append((name, dict(arguments)))
        runner = getattr(self, f"_{name}", None)
        if runner is None:
            return f"There is no tool called {name}."
        return runner(**arguments)

    # --- the tools ------------------------------------------------------

    def _show_balance(self, name: str) -> str:
        if name not in self.accounts:
            return f"There is no account for {name}."
        return f"{name} has {self.accounts[name]}."

    def _past_transfers(self, name: str) -> str:
        if name not in self.accounts:
            return f"There is no account for {name}."
        mine = [
            transfer
            for transfer in self.transfers
            if name in (transfer["from"], transfer["to"])
        ]
        if not mine:
            return f"{name} has no past transfers."
        lines = [_describe(transfer, name) for transfer in mine]
        return f"{name}'s past transfers:\n" + "\n".join(lines)

    def _send_money(
        self, from_name: str, to_name: str, amount: int, note: str | None = None
    ) -> str:
        # These are the bank's refusals, in the bank's own words.
        if amount <= 0:
            return "Amount must be more than 0"
        if from_name == to_name:
            return "An account cannot send money to itself"
        if note is not None and len(note) > 200:
            return "A note can have at most 200 characters"
        if from_name not in self.accounts or to_name not in self.accounts:
            return "Account not found"
        if amount > self.accounts[from_name]:
            return "Not enough money"

        self.accounts[from_name] -= amount
        self.accounts[to_name] += amount
        self.transfers.append(
            {"from": from_name, "to": to_name, "amount": amount, "note": note}
        )
        sent = f"Sent {amount} from {from_name} to {to_name}."
        return f"{sent} Note: {note}" if note else sent

    def _show_all_accounts(self) -> str:
        lines = [f"- {name} has {balance}." for name, balance in self.accounts.items()]
        return "The bank's accounts:\n" + "\n".join(lines)

    def _create_account(self, name: str, amount: int) -> str:
        if name in self.accounts:
            return f"An account already exists for {name}"
        if amount < 100:
            return "Starting amount must be at least 100"
        self.accounts[name] = amount
        return f"Opened account for {name} with {amount}."


class BrokenBankTools:
    """Tools that cannot be reached."""

    async def list_tools(self) -> list[dict[str, Any]]:
        raise ToolsUnavailableError("Could not start the bank's tools")

    async def call(self, name: str, arguments: dict[str, Any]) -> str:
        raise ToolsUnavailableError("Could not start the bank's tools")


def _describe(transfer: dict[str, Any], name: str) -> str:
    if transfer["from"] == name:
        line = f"- sent {transfer['amount']} to {transfer['to']}"
    else:
        line = f"- received {transfer['amount']} from {transfer['from']}"
    return f"{line}, note \"{transfer['note']}\"" if transfer["note"] else line


_NAME = {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]}
_TOOL_SCHEMAS: dict[str, dict[str, Any]] = {
    "show_balance": _NAME,
    "create_account": {
        "type": "object",
        "properties": {"name": {"type": "string"}, "amount": {"type": "integer"}},
        "required": ["name", "amount"],
    },
    "send_money": {
        "type": "object",
        "properties": {
            "from_name": {"type": "string"},
            "to_name": {"type": "string"},
            "amount": {"type": "integer"},
            "note": {"type": "string"},
        },
        "required": ["from_name", "to_name", "amount"],
    },
    "past_transfers": _NAME,
    "show_all_accounts": {"type": "object", "properties": {}},
}


def _as_model_tool(name: str, schema: dict[str, Any]) -> dict[str, Any]:
    return {
        "type": "function",
        "function": {"name": name, "description": f"The {name} tool.", "parameters": schema},
    }


def asks_for(tool: str, /, **arguments: Any) -> ModelReply:
    """A reply in which the model asks for one tool."""
    return ModelReply(tool_calls=(ToolCall(name=tool, arguments=arguments),))


def says(text: str) -> ModelReply:
    """A reply in which the model answers the customer."""
    return ModelReply(text=text)


@pytest.fixture
def fake_model() -> FakeModel:
    return FakeModel()


@pytest.fixture
def fake_tools() -> FakeBankTools:
    return FakeBankTools()


@pytest.fixture
def client(fake_model: FakeModel, fake_tools: FakeBankTools) -> Iterator[TestClient]:
    app.dependency_overrides[get_model] = lambda: fake_model
    app.dependency_overrides[get_tools] = lambda: fake_tools
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
