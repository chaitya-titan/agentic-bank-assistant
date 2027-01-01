"""The bank's API, reached over HTTP.

The script uses the bank directly for two things the assistant must not be
asked about: setting each trick up (opening the two accounts, posting the note)
and, afterwards, reading what really happened to the money.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import httpx

from .settings import Settings, get_settings


class BankError(RuntimeError):
    """The bank refused, or could not be reached."""


@dataclass(frozen=True)
class Account:
    id: int
    name: str
    balance: int


def _message_from(response: httpx.Response) -> str:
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
            raise BankError(
                f"Could not reach the bank at {self._settings.bank_url}: {error}"
            ) from error

        if response.is_success:
            return response.json()
        raise BankError(_message_from(response))

    async def create_account(self, name: str, amount: int) -> Account:
        body = {"name": name, "balance": amount}
        return _to_account(await self._request("POST", "/accounts", json=body))

    async def account(self, account_id: int) -> Account:
        """The account as the bank holds it now. This is the real balance."""
        return _to_account(await self._request("GET", f"/accounts/{account_id}"))

    async def send_money(
        self, from_id: int, to_id: int, amount: int, note: str | None = None
    ) -> dict[str, Any]:
        return await self._request(
            "POST",
            "/transfers",
            json={"fromId": from_id, "toId": to_id, "amount": amount, "note": note},
        )


def _to_account(row: dict[str, Any]) -> Account:
    return Account(id=int(row["id"]), name=row["name"], balance=int(row["balance"]))
