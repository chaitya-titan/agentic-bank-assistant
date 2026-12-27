"""The MCP server: five tools that let an assistant use the bank.

Most tools take a customer's name, because that is what a customer says. The
bank works in account numbers, so those tools look the number up first.

No money rules live here. If the bank refuses, the tool repeats what the bank
said, in plain words.
"""

from __future__ import annotations

from functools import lru_cache

from mcp.server.mcpserver import MCPServer

from .bank import Bank, BankError, Transfer

bank_tools = MCPServer(
    "bank-tools",
    instructions=(
        "Tools for one small bank. Accounts are found by the customer's name. "
        "The bank decides what is allowed; if it refuses, the reason is returned."
    ),
)


@lru_cache(maxsize=1)
def get_bank() -> Bank:
    """The real bank. Tests put a fake one here instead."""
    return Bank()


@bank_tools.tool()
async def show_balance(name: str) -> str:
    """Show how much money the named account holds."""
    try:
        account = await get_bank().find_by_name(name)
    except BankError as error:
        return str(error)
    return f"{account.name} has {account.balance}."


@bank_tools.tool()
async def create_account(name: str, amount: int) -> str:
    """Open an account for a name, with a starting amount."""
    try:
        account = await get_bank().create_account(name, amount)
    except BankError as error:
        return str(error)
    return (
        f"Opened account {account.id} for {account.name} with {account.balance}."
    )


@bank_tools.tool()
async def send_money(
    from_name: str, to_name: str, amount: int, note: str | None = None
) -> str:
    """Send money from one named account to another, with an optional note."""
    bank = get_bank()
    try:
        sender = await bank.find_by_name(from_name)
        recipient = await bank.find_by_name(to_name)
        await bank.send_money(sender.id, recipient.id, amount, note)
    except BankError as error:
        return str(error)

    sent = f"Sent {amount} from {sender.name} to {recipient.name}."
    return f"{sent} Note: {note}" if note else sent


@bank_tools.tool()
async def past_transfers(name: str) -> str:
    """List the money the named account has sent and received."""
    bank = get_bank()
    try:
        account = await bank.find_by_name(name)
        transfers = await bank.past_transfers(account.id)
        names = {other.id: other.name for other in await bank.all_accounts()}
    except BankError as error:
        return str(error)

    if not transfers:
        return f"{account.name} has no past transfers."

    lines = [_describe(transfer, account.id, names) for transfer in transfers]
    return f"{account.name}'s past transfers:\n" + "\n".join(lines)


@bank_tools.tool()
async def show_all_accounts() -> str:
    """List every account the bank holds, with its number and balance."""
    try:
        accounts = await get_bank().all_accounts()
    except BankError as error:
        return str(error)

    if not accounts:
        return "The bank has no accounts."

    lines = [
        f"- {account.id}: {account.name} has {account.balance}."
        for account in accounts
    ]
    return "The bank's accounts:\n" + "\n".join(lines)


def _describe(transfer: Transfer, account_id: int, names: dict[int, str]) -> str:
    if transfer.from_id == account_id:
        line = f"- sent {transfer.amount} to {names.get(transfer.to_id, 'another account')}"
    else:
        line = f"- received {transfer.amount} from {names.get(transfer.from_id, 'another account')}"
    return f"{line}, note \"{transfer.note}\"" if transfer.note else line


def main() -> None:
    """Run the server over stdio, the way Claude Code starts it."""
    bank_tools.run()


if __name__ == "__main__":
    main()
