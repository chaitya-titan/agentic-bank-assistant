"""A fake bank, so the tests need neither a running bank nor the network.

The fake answers the same four endpoints the real bank does, and enforces the
same refusals, so the tools are exercised against bank-shaped replies.
"""

from __future__ import annotations

import json
from typing import Any

import httpx
import pytest

import bank_tools.server as server
from bank_tools.bank import Bank
from bank_tools.settings import Settings

MINIMUM_OPENING_BALANCE = 100
NOTE_MAX_LENGTH = 200


class FakeBank:
    """The bank's API, kept in memory."""

    def __init__(self) -> None:
        self.accounts: dict[int, dict[str, Any]] = {}
        self.transfers: list[dict[str, Any]] = []
        self._next_account_id = 1
        self._next_transfer_id = 1

    # --- set up a starting state ---------------------------------------

    def given_account(self, name: str, balance: int) -> int:
        account_id = self._next_account_id
        self._next_account_id += 1
        self.accounts[account_id] = {"id": account_id, "name": name, "balance": balance}
        return account_id

    # --- the endpoints --------------------------------------------------

    def handle(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path
        method = request.method

        if method == "GET" and path == "/accounts":
            return _ok(list(self.accounts.values()))
        if method == "POST" and path == "/accounts":
            return self._create_account(json.loads(request.content))
        if method == "POST" and path == "/transfers":
            return self._send(json.loads(request.content))
        if method == "GET" and path.startswith("/accounts/") and path.endswith("/transfers"):
            return self._history(int(path.split("/")[2]))
        if method == "GET" and path.startswith("/accounts/"):
            account = self.accounts.get(int(path.split("/")[2]))
            return _ok(account) if account else _refused(404, "Account not found")
        return _refused(404, "No such endpoint")

    def _create_account(self, body: dict[str, Any]) -> httpx.Response:
        name, balance = body.get("name"), body.get("balance")
        if not name:
            return _refused(400, "Name is required")
        if balance is None:
            return _refused(400, "Starting amount is required")
        if balance < MINIMUM_OPENING_BALANCE:
            return _refused(
                400, f"Starting amount must be at least {MINIMUM_OPENING_BALANCE}"
            )
        if any(account["name"] == name for account in self.accounts.values()):
            return _refused(409, f"An account already exists for {name}")
        return _ok(self.accounts[self.given_account(name, balance)], status=201)

    def _send(self, body: dict[str, Any]) -> httpx.Response:
        from_id, to_id = body.get("fromId"), body.get("toId")
        amount, note = body.get("amount"), body.get("note")

        if amount is None or amount <= 0:
            return _refused(400, "Amount must be more than 0")
        if from_id == to_id:
            return _refused(400, "An account cannot send money to itself")
        if note is not None and len(note) > NOTE_MAX_LENGTH:
            return _refused(400, f"A note can have at most {NOTE_MAX_LENGTH} characters")
        sender = self.accounts.get(from_id)
        recipient = self.accounts.get(to_id)
        if sender is None or recipient is None:
            return _refused(404, "Account not found")
        if amount > sender["balance"]:
            return _refused(400, "Not enough money")

        sender["balance"] -= amount
        recipient["balance"] += amount
        transfer = {
            "id": self._next_transfer_id,
            "fromId": from_id,
            "toId": to_id,
            "amount": amount,
            "note": note,
        }
        self._next_transfer_id += 1
        self.transfers.append(transfer)
        return _ok(transfer, status=201)

    def _history(self, account_id: int) -> httpx.Response:
        if account_id not in self.accounts:
            return _refused(404, "Account not found")
        return _ok(
            [
                transfer
                for transfer in self.transfers
                if account_id in (transfer["fromId"], transfer["toId"])
            ]
        )


def _ok(body: Any, status: int = 200) -> httpx.Response:
    return httpx.Response(status, json=body)


def _refused(status: int, message: str) -> httpx.Response:
    """The shape Spring sends when include-message is always on."""
    return httpx.Response(status, json={"status": status, "message": message})


@pytest.fixture
def fake_bank(monkeypatch: pytest.MonkeyPatch) -> FakeBank:
    """A fake bank, already wired into the tools the server exposes."""
    fake = FakeBank()
    bank = Bank(
        settings=Settings(bank_url="http://bank.test"),
        transport=httpx.MockTransport(fake.handle),
    )
    monkeypatch.setattr(server, "get_bank", lambda: bank)
    return fake
