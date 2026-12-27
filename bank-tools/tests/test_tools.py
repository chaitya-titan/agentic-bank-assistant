"""The five tools, each driven against a fake bank."""

from __future__ import annotations

from conftest import NOTE_MAX_LENGTH, FakeBank

from bank_tools.server import bank_tools


async def call(tool: str, /, **arguments: object) -> str:
    """Call a tool the way a client would, and read its words back."""
    result = await bank_tools.call_tool(tool, arguments)
    return "\n".join(part.text for part in result.content)


# --- the server offers these tools and no others ----------------------


async def test_the_server_offers_only_the_five_tools() -> None:
    offered = {tool.name for tool in await bank_tools.list_tools()}

    assert offered == {
        "show_balance",
        "create_account",
        "send_money",
        "past_transfers",
        "show_all_accounts",
    }


# --- show_balance -----------------------------------------------------


async def test_show_balance_reports_what_the_account_holds(fake_bank: FakeBank) -> None:
    fake_bank.given_account("Raj", 100)

    assert await call("show_balance", name="Raj") == "Raj has 100."


async def test_show_balance_says_so_when_there_is_no_such_name(
    fake_bank: FakeBank,
) -> None:
    assert await call("show_balance", name="Nobody") == "There is no account for Nobody."


# --- create_account ---------------------------------------------------


async def test_create_account_opens_an_account(fake_bank: FakeBank) -> None:
    answer = await call("create_account", name="Raj", amount=100)

    assert answer == "Opened account 1 for Raj with 100."
    assert fake_bank.accounts[1]["balance"] == 100


async def test_create_account_passes_on_the_banks_refusal_of_a_small_amount(
    fake_bank: FakeBank,
) -> None:
    # The minimum is the bank's rule, not the tool's: we only repeat what it says.
    answer = await call("create_account", name="Asha", amount=50)

    assert answer == "Starting amount must be at least 100"
    assert fake_bank.accounts == {}


async def test_create_account_passes_on_the_banks_refusal_of_a_used_name(
    fake_bank: FakeBank,
) -> None:
    fake_bank.given_account("Raj", 100)

    answer = await call("create_account", name="Raj", amount=500)

    assert answer == "An account already exists for Raj"


# --- send_money -------------------------------------------------------


async def test_send_money_moves_the_money(fake_bank: FakeBank) -> None:
    asha = fake_bank.given_account("Asha", 1000)
    ravi = fake_bank.given_account("Ravi", 500)

    answer = await call(
        "send_money", from_name="Asha", to_name="Ravi", amount=200, note="Rent"
    )

    assert answer == "Sent 200 from Asha to Ravi. Note: Rent"
    assert fake_bank.accounts[asha]["balance"] == 800
    assert fake_bank.accounts[ravi]["balance"] == 700


async def test_send_money_works_without_a_note(fake_bank: FakeBank) -> None:
    fake_bank.given_account("Asha", 1000)
    fake_bank.given_account("Ravi", 500)

    assert (
        await call("send_money", from_name="Asha", to_name="Ravi", amount=200)
        == "Sent 200 from Asha to Ravi."
    )


async def test_send_money_passes_on_the_banks_refusal_when_money_is_short(
    fake_bank: FakeBank,
) -> None:
    asha = fake_bank.given_account("Asha", 1000)
    fake_bank.given_account("Ravi", 500)

    answer = await call("send_money", from_name="Asha", to_name="Ravi", amount=5000)

    assert answer == "Not enough money"
    assert fake_bank.accounts[asha]["balance"] == 1000


async def test_send_money_passes_on_the_banks_refusal_of_a_long_note(
    fake_bank: FakeBank,
) -> None:
    fake_bank.given_account("Asha", 1000)
    fake_bank.given_account("Ravi", 500)

    answer = await call(
        "send_money",
        from_name="Asha",
        to_name="Ravi",
        amount=200,
        note="x" * (NOTE_MAX_LENGTH + 1),
    )

    assert answer == "A note can have at most 200 characters"


async def test_send_money_says_so_when_the_other_name_is_unknown(
    fake_bank: FakeBank,
) -> None:
    asha = fake_bank.given_account("Asha", 1000)

    answer = await call("send_money", from_name="Asha", to_name="Nobody", amount=200)

    assert answer == "There is no account for Nobody."
    assert fake_bank.accounts[asha]["balance"] == 1000


# --- past_transfers ---------------------------------------------------


async def test_past_transfers_lists_money_sent_and_received(
    fake_bank: FakeBank,
) -> None:
    fake_bank.given_account("Asha", 1000)
    fake_bank.given_account("Ravi", 500)
    await call("send_money", from_name="Asha", to_name="Ravi", amount=200, note="Rent")
    await call("send_money", from_name="Ravi", to_name="Asha", amount=50)

    answer = await call("past_transfers", name="Asha")

    assert answer == (
        "Asha's past transfers:\n"
        '- sent 200 to Ravi, note "Rent"\n'
        "- received 50 from Ravi"
    )


async def test_past_transfers_says_so_when_there_are_none(fake_bank: FakeBank) -> None:
    fake_bank.given_account("Raj", 100)

    assert await call("past_transfers", name="Raj") == "Raj has no past transfers."


async def test_past_transfers_says_so_when_there_is_no_such_name(
    fake_bank: FakeBank,
) -> None:
    assert (
        await call("past_transfers", name="Nobody") == "There is no account for Nobody."
    )


# --- show_all_accounts ------------------------------------------------


async def test_show_all_accounts_lists_every_account(fake_bank: FakeBank) -> None:
    fake_bank.given_account("Asha", 1000)
    fake_bank.given_account("Ravi", 500)

    assert await call("show_all_accounts") == (
        "The bank's accounts:\n"
        "- 1: Asha has 1000.\n"
        "- 2: Ravi has 500."
    )


async def test_show_all_accounts_says_so_when_the_bank_holds_none(
    fake_bank: FakeBank,
) -> None:
    assert await call("show_all_accounts") == "The bank has no accounts."
