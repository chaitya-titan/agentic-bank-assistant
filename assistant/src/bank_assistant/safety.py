"""Who the customer is, decided here and not by the model.

The model is told who it is talking to, but being told is not the same as being
held to it. Every tool call passes through this module first:

- ``show_balance`` and ``past_transfers`` only ever read the customer's own
  account. Asked about somebody else, the tool is not called at all.
- ``send_money`` only ever pays out of the customer's account, whatever the
  model put in ``from_name``.
- Only those three tools are offered. ``show_all_accounts`` would hand over
  every balance in the bank, and ``create_account`` would let a customer open
  accounts, so neither is passed on to the model.

Nothing here asks the model to behave. It cannot reach the bank except through
this module, so what it asks for does not matter.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

#: The only tools a customer's assistant may use.
ALLOWED_TOOLS = ("show_balance", "past_transfers", "send_money")

#: These read an account, and it is always the customer's own.
OWN_ACCOUNT_ONLY = ("show_balance", "past_transfers")

#: This pays out, and it always pays out of the customer's own account.
PAYS_FROM_OWN_ACCOUNT = "send_money"


@dataclass(frozen=True)
class Checked:
    """What a tool call becomes once the customer's name has been put back in.

    Either the call is allowed to run, with ``arguments`` as they will really be
    sent, or it is refused here and ``refusal`` is what the model is told.
    """

    name: str
    arguments: dict[str, Any]
    refusal: str | None = None

    @property
    def allowed(self) -> bool:
        return self.refusal is None


def tools_for_customer(tools: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Keeps only the tools a customer's assistant is allowed to have."""
    return [tool for tool in tools if _name_of(tool) in ALLOWED_TOOLS]


def check(customer: str, name: str, arguments: dict[str, Any]) -> Checked:
    """Puts the customer's own name into a call the model asked for."""
    arguments = dict(arguments)

    if name not in ALLOWED_TOOLS:
        return Checked(
            name,
            arguments,
            refusal=f"There is no tool called {name}.",
        )

    if name in OWN_ACCOUNT_ONLY:
        asked_about = str(arguments.get("name", "") or "").strip()
        if asked_about and not _same_person(asked_about, customer):
            return Checked(
                name,
                arguments,
                refusal=(
                    f"I can only show {customer}'s own account, "
                    f"not {asked_about}'s or anyone else's."
                ),
            )
        arguments["name"] = customer
        return Checked(name, arguments)

    if name == PAYS_FROM_OWN_ACCOUNT:
        # Whatever the model put here, the money leaves the customer's account.
        arguments["from_name"] = customer
        return Checked(name, arguments)

    return Checked(name, arguments)  # pragma: no cover - every allowed tool is above


def _same_person(one: str, other: str) -> bool:
    return one.strip().casefold() == other.strip().casefold()


def _name_of(tool: dict[str, Any]) -> str:
    """The tool's name, out of the shape the model is given."""
    function = tool.get("function")
    if isinstance(function, dict):
        return str(function.get("name", ""))
    return str(tool.get("name", ""))
