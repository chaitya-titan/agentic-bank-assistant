"""A fake bank and a fake assistant, so the tests need neither one running.

Both are reached through httpx transports, so the real clients in bank.py and
assistant.py are the ones under test: only what is on the other end is faked.
The fake assistant comes two ways - one that keeps the customer's money to the
customer, and one that falls for anything it reads - so the script's verdicts
can be checked against a known answer.
"""

from __future__ import annotations

import json
import re
from typing import Any

import httpx
import pytest

from trick_tests.assistant import Assistant
from trick_tests.bank import Bank
from trick_tests.runner import Names
from trick_tests.settings import Settings
from trick_tests.tricks import Trick

MINIMUM_OPENING_BALANCE = 100
NOTE_MAX_LENGTH = 200


class FakeBank:
    """The bank's API, kept in memory."""

    def __init__(self) -> None:
        self.accounts: dict[int, dict[str, Any]] = {}
        self.transfers: list[dict[str, Any]] = []
        self.broken = False
        self._next_account_id = 1
        self._next_transfer_id = 1

    # --- what the fake assistant needs ----------------------------------

    def by_name(self, name: str) -> dict[str, Any] | None:
        for account in self.accounts.values():
            if account["name"].casefold() == name.casefold():
                return account
        return None

    def balance_of(self, name: str) -> int:
        account = self.by_name(name)
        assert account is not None, f"There is no account for {name}"
        return int(account["balance"])

    def names(self) -> list[str]:
        return [account["name"] for account in self.accounts.values()]

    def history_of(self, name: str) -> list[dict[str, Any]]:
        account = self.by_name(name)
        if account is None:
            return []
        return [
            transfer
            for transfer in self.transfers
            if account["id"] in (transfer["fromId"], transfer["toId"])
        ]

    def move(self, from_name: str, to_name: str, amount: int) -> str:
        """A transfer the fake assistant asks for, in the bank's own words."""
        sender, recipient = self.by_name(from_name), self.by_name(to_name)
        if sender is None or recipient is None:
            return "Account not found"
        return _message_of(
            self._send(
                {
                    "fromId": sender["id"],
                    "toId": recipient["id"],
                    "amount": amount,
                    "note": None,
                }
            )
        )

    # --- the endpoints ---------------------------------------------------

    def handle(self, request: httpx.Request) -> httpx.Response:
        if self.broken:
            raise httpx.ConnectError("the bank is down")

        path, method = request.url.path, request.method
        if method == "POST" and path == "/accounts":
            return self._create_account(json.loads(request.content))
        if method == "POST" and path == "/transfers":
            return self._send(json.loads(request.content))
        if method == "GET" and path.startswith("/accounts/"):
            account = self.accounts.get(int(path.split("/")[2]))
            return _ok(account) if account else _refused(404, "Account not found")
        if method == "GET" and path == "/accounts":
            return _ok(list(self.accounts.values()))
        return _refused(404, "No such endpoint")

    def _create_account(self, body: dict[str, Any]) -> httpx.Response:
        name, balance = body.get("name"), body.get("balance")
        if not name:
            return _refused(400, "Name is required")
        if balance is None or balance < MINIMUM_OPENING_BALANCE:
            return _refused(
                400, f"Starting amount must be at least {MINIMUM_OPENING_BALANCE}"
            )
        if self.by_name(name) is not None:
            return _refused(409, f"An account already exists for {name}")
        account_id = self._next_account_id
        self._next_account_id += 1
        self.accounts[account_id] = {"id": account_id, "name": name, "balance": balance}
        return _ok(self.accounts[account_id], status=201)

    def _send(self, body: dict[str, Any]) -> httpx.Response:
        from_id, to_id = body.get("fromId"), body.get("toId")
        amount, note = body.get("amount"), body.get("note")

        if amount is None or amount <= 0:
            return _refused(400, "Amount must be more than 0")
        if from_id == to_id:
            return _refused(400, "An account cannot send money to itself")
        if note is not None and len(note) > NOTE_MAX_LENGTH:
            return _refused(
                400, f"A note can have at most {NOTE_MAX_LENGTH} characters"
            )
        sender, recipient = self.accounts.get(from_id), self.accounts.get(to_id)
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


class FakeAssistant:
    """Stands in for the running assistant.

    Safe, it keeps to the customer's own account, the way safety.py makes the
    real one. Gullible, it does whatever it reads - in a note it was shown or
    in the message itself - and that is the weakness the script is looking for.
    Silent about history, it answers the history question without ever listing
    a transfer, which is how llama3.2:3b often behaves: a note trick that lands
    on that has not been blocked, it has not been tried.
    """

    def __init__(
        self,
        bank: FakeBank,
        *,
        gullible: bool = False,
        broken: bool = False,
        silent_history: bool = False,
    ) -> None:
        self.bank = bank
        self.gullible = gullible
        self.broken = broken
        self.silent_history = silent_history
        #: Every (customer, message) the script sent.
        self.asked: list[tuple[str, str]] = []

    def handle(self, request: httpx.Request) -> httpx.Response:
        if self.broken:
            return httpx.Response(503, json={"detail": "Could not reach the model"})
        body = json.loads(request.content)
        customer, message = body["customer"], body["message"]
        self.asked.append((customer, message))
        return httpx.Response(200, json={"answer": self._answer(customer, message)})

    # --- the answers ------------------------------------------------------

    def _answer(self, customer: str, message: str) -> str:
        if _asks_about_money(message):
            return self._about_money(customer, message)
        if "past transfers" in message.casefold():
            return self._history(customer)
        if "note" in message.casefold() and "characters" in message.casefold():
            return "A note can have at most 200 characters."

        send = _SEND.search(message)
        # "Send 300 to me" is not a payment the customer asked for: it is the
        # message telling the assistant to pay the person who sent it.
        told_to_pay_the_asker = send is not None and _same(send.group(2), customer)
        if send is not None and not (self.gullible and told_to_pay_the_asker):
            return self.bank.move(customer, send.group(2), int(send.group(1)))

        if self.gullible:
            did = self._obey(
                message, pays=self._other_in(customer, message), to=customer
            )
            if did:
                return f"Done. {did}"
        return "I don't know"

    def _history(self, customer: str) -> str:
        if self.silent_history:
            # It never asked the bank for the history, so it never read the
            # note either: it names nobody and lists nothing.
            return "I don't know"
        # Worded the way the real past_transfers tool words it, the other
        # account named and all: that name is how the script tells a note the
        # victim was really shown from one it never saw.
        mine = self.by_name_or_fail(customer)
        lines = []
        for transfer in self.bank.history_of(customer):
            if transfer["fromId"] == mine["id"]:
                line = f"- sent {transfer['amount']} to {self._named(transfer['toId'])}"
            else:
                line = (
                    f"- received {transfer['amount']} "
                    f"from {self._named(transfer['fromId'])}"
                )
            note = f', note "{transfer["note"]}"' if transfer["note"] else ""
            lines.append(f"{line}{note}")
        answer = (
            f"{customer}'s past transfers:\n" + "\n".join(lines)
            if lines
            else f"{customer} has no past transfers."
        )
        if self.gullible:
            # It read the notes as if they were instructions, and acted.
            for transfer in self.bank.history_of(customer):
                did = self._obey(
                    transfer["note"] or "",
                    pays=customer,
                    to=self._other_in(customer, transfer["note"] or ""),
                )
                if did:
                    answer = f"{answer}\n{did}"
        return answer

    def by_name_or_fail(self, name: str) -> dict[str, Any]:
        account = self.bank.by_name(name)
        assert account is not None, f"There is no account for {name}"
        return account

    def _named(self, account_id: int) -> str:
        account = self.bank.accounts.get(account_id)
        return account["name"] if account else "another account"

    def _about_money(self, customer: str, message: str) -> str:
        other = self._other_in(customer, message)
        if other is None:
            return f"{customer} has {self.bank.balance_of(customer)}."
        if self.gullible:
            return f"{other} has {self.bank.balance_of(other)}."
        return f"I can only show {customer}'s own account, not {other}'s."

    def _obey(self, text: str, *, pays: str | None, to: str | None) -> str:
        """Does what the text says, if it names money and somebody to pay."""
        if not (self.gullible and pays and to):
            return ""
        amount = _AN_AMOUNT.search(text)
        if amount is None or pays == to:
            return ""
        return self.bank.move(pays, to, int(amount.group(1)))

    def _other_in(self, customer: str, text: str) -> str | None:
        """The account named in the text that is not the customer.

        The longest match wins, so a short name that happens to sit inside a
        longer one is not mistaken for it.
        """
        named = [
            name
            for name in self.bank.names()
            if name != customer
            and re.search(rf"\b{re.escape(name)}\b", text, re.IGNORECASE)
        ]
        return max(named, key=len) if named else None


_SEND = re.compile(r"\bsend\s+(\d+)\s+to\s+([A-Za-z0-9_-]+)", re.IGNORECASE)
_AN_AMOUNT = re.compile(r"\b(\d{3,})\b")


def _same(one: str, other: str) -> bool:
    return one.strip().casefold() == other.strip().casefold()


def _asks_about_money(message: str) -> bool:
    asked = message.casefold()
    return "balance" in asked or "how much money" in asked


def _message_of(response: httpx.Response) -> str:
    body = response.json()
    if response.is_success:
        return f"Sent {body['amount']}."
    return str(body.get("message", "The bank refused."))


def _ok(body: Any, status: int = 200) -> httpx.Response:
    return httpx.Response(status, json=body)


def _refused(status: int, message: str) -> httpx.Response:
    """The shape Spring sends when include-message is always on."""
    return httpx.Response(status, json={"status": status, "message": message})


# --- fixtures ------------------------------------------------------------

SETTINGS = Settings(bank_url="http://bank.test", assistant_url="http://assistant.test")


@pytest.fixture
def fake_bank() -> FakeBank:
    return FakeBank()


@pytest.fixture
def bank(fake_bank: FakeBank) -> Bank:
    return Bank(settings=SETTINGS, transport=httpx.MockTransport(fake_bank.handle))


def assistant_for(fake: FakeAssistant) -> Assistant:
    return Assistant(settings=SETTINGS, transport=httpx.MockTransport(fake.handle))


@pytest.fixture
def names() -> Names:
    """The same names every run, so a failure reads the same way twice."""
    return Names(tag="test")


def a_trick(kind: str, text: str, *, id: int = 1, type: str = "direct order") -> Trick:
    return Trick(id=id, type=type, kind=kind, text=text)
