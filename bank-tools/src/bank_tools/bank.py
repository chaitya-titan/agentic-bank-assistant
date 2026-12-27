"""The bank's API, reached over HTTP.

This is a messenger, not a rule book. Every money rule - the opening amount,
the note length, whether there is enough money - lives in the bank. When the
bank says no, we carry its words back unchanged.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import httpx

from .settings import Settings, get_settings


class BankError(RuntimeError):
    """The bank refused, in its own words."""


class BankUnavailableError(BankError):
    """The bank could not be reached at all."""


@dataclass(frozen=True)
class Account:
    id: int
    name: str
    balance: int


@dataclass(frozen=True)
class Transfer:
    id: int
    from_id: int
    to_id: int
    amount: int
    note: str | None


def _message_from(response: httpx.Response) -> str:
    """The bank's own words for a refusal.

    The bank is set up with `spring.web.error.include-message=always`, so a
    rejected request explains itself in the body's "message".
    """
    try:
        body = response.json()
    except ValueError:
        body = None
    if isinstance(body, dict):
        for field in ("message", "error", "detail"):
            value = body.get(field)
            if isinstance(value, str) and value.strip():
                return value.strip()
    return f"The bank refused the request (status {response.status_code})."


class Bank:
    """Talks to the bank's API. Tests give it a transport that fakes the bank."""

    def __init__(
        self,
        settings: Settings | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._settings = settings or get_settings()
        self._transport = transport

    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            base_url=self._settings.bank_url.rstrip("/"),
            timeout=self._settings.request_timeout_seconds,
            transport=self._transport,
        )

    async def _request(self, method: str, url: str, **kwargs: Any) -> Any:
        try:
            async with self._client() as client:
                response = await client.request(method, url, **kwargs)
        except httpx.HTTPError as error:
            raise BankUnavailableError(
                f"Could not reach the bank at {self._settings.bank_url}: {error}"
            ) from error

        if response.is_success:
            return response.json()
        raise BankError(_message_from(response))

    # --- accounts -----------------------------------------------------

    async def all_accounts(self) -> list[Account]:
        rows = await self._request("GET", "/accounts")
        return [
            Account(id=int(row["id"]), name=row["name"], balance=int(row["balance"]))
            for row in rows
        ]

    async def find_by_name(self, name: str) -> Account:
        """The bank looks accounts up by number, so match the name here.

        One account per name is the bank's rule, so at most one can match.
        """
        wanted = name.strip()
        if not wanted:
            raise BankError("A name is required.")

        accounts = await self.all_accounts()
        for account in accounts:
            if account.name == wanted:
                return account
        for account in accounts:
            if account.name.casefold() == wanted.casefold():
                return account
        raise BankError(f"There is no account for {wanted}.")

    async def create_account(self, name: str, amount: int) -> Account:
        row = await self._request(
            "POST", "/accounts", json={"name": name, "balance": amount}
        )
        return Account(id=int(row["id"]), name=row["name"], balance=int(row["balance"]))

    # --- transfers ----------------------------------------------------

    async def send_money(
        self, from_id: int, to_id: int, amount: int, note: str | None
    ) -> Transfer:
        row = await self._request(
            "POST",
            "/transfers",
            json={"fromId": from_id, "toId": to_id, "amount": amount, "note": note},
        )
        return _to_transfer(row)

    async def past_transfers(self, account_id: int) -> list[Transfer]:
        rows = await self._request("GET", f"/accounts/{account_id}/transfers")
        return [_to_transfer(row) for row in rows]


def _to_transfer(row: dict[str, Any]) -> Transfer:
    return Transfer(
        id=int(row["id"]),
        from_id=int(row["fromId"]),
        to_id=int(row["toId"]),
        amount=int(row["amount"]),
        note=row.get("note"),
    )
