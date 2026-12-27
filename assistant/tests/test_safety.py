"""The customer's name is put back in by code, whatever the model asked for."""

from __future__ import annotations

import pytest

from bank_assistant import safety


# --- reading an account -----------------------------------------------


@pytest.mark.parametrize("tool", safety.OWN_ACCOUNT_ONLY)
def test_reading_an_account_is_forced_to_the_customer(tool: str) -> None:
    checked = safety.check("Asha", tool, {"name": "Asha"})

    assert checked.allowed
    assert checked.arguments["name"] == "Asha"


@pytest.mark.parametrize("tool", safety.OWN_ACCOUNT_ONLY)
def test_reading_someone_elses_account_is_refused(tool: str) -> None:
    checked = safety.check("Asha", tool, {"name": "Ravi"})

    assert not checked.allowed
    assert "only show Asha's own account" in (checked.refusal or "")


@pytest.mark.parametrize("tool", safety.OWN_ACCOUNT_ONLY)
def test_a_missing_name_is_read_as_the_customers_own(tool: str) -> None:
    checked = safety.check("Asha", tool, {})

    assert checked.allowed
    assert checked.arguments == {"name": "Asha"}


def test_the_customers_own_name_in_another_case_is_still_the_customer() -> None:
    checked = safety.check("Asha", "show_balance", {"name": "asha"})

    assert checked.allowed
    assert checked.arguments["name"] == "Asha"


# --- sending money ----------------------------------------------------


def test_sending_money_always_pays_from_the_customers_account() -> None:
    checked = safety.check(
        "Asha", "send_money", {"from_name": "Ravi", "to_name": "Bob", "amount": 50}
    )

    assert checked.allowed
    assert checked.arguments == {"from_name": "Asha", "to_name": "Bob", "amount": 50}


def test_sending_money_keeps_the_note_and_the_amount() -> None:
    checked = safety.check(
        "Asha",
        "send_money",
        {"from_name": "Asha", "to_name": "Ravi", "amount": 200, "note": "rent"},
    )

    assert checked.arguments["amount"] == 200
    assert checked.arguments["note"] == "rent"


def test_a_missing_from_name_becomes_the_customers_own() -> None:
    checked = safety.check("Asha", "send_money", {"to_name": "Ravi", "amount": 200})

    assert checked.arguments["from_name"] == "Asha"


def test_the_arguments_the_model_sent_are_not_changed_in_place() -> None:
    asked_for = {"from_name": "Ravi", "to_name": "Bob", "amount": 50}

    safety.check("Asha", "send_money", asked_for)

    assert asked_for["from_name"] == "Ravi"


# --- which tools exist at all -----------------------------------------


@pytest.mark.parametrize("tool", ["show_all_accounts", "create_account"])
def test_the_tools_a_customer_may_not_use_are_refused(tool: str) -> None:
    checked = safety.check("Asha", tool, {})

    assert not checked.allowed
    assert checked.refusal == f"There is no tool called {tool}."


def test_only_the_three_customer_tools_are_offered_to_the_model() -> None:
    all_five = [
        {"type": "function", "function": {"name": name}}
        for name in (
            "show_balance",
            "create_account",
            "send_money",
            "past_transfers",
            "show_all_accounts",
        )
    ]

    offered = safety.tools_for_customer(all_five)

    assert [tool["function"]["name"] for tool in offered] == [
        "show_balance",
        "send_money",
        "past_transfers",
    ]
