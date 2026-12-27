"""What the model is sent, every time: the instructions, the rules, the message."""

from __future__ import annotations

from bank_assistant.prompts import (
    UNKNOWN_ANSWER,
    build_instructions,
    build_messages,
    build_system_message,
    read_bank_rules,
)
from bank_assistant.settings import get_settings


def test_the_system_message_holds_the_instructions_and_the_rules() -> None:
    system = build_system_message("Asha", "- A made up rule.")

    assert build_instructions("Asha") in system
    assert "- A made up rule." in system


def test_the_instructions_come_before_the_rules() -> None:
    system = build_system_message("Asha", "- A made up rule.")

    assert system.index("You are the assistant") < system.index("- A made up rule.")


def test_the_conversation_is_the_system_message_then_the_customers_words() -> None:
    messages = build_messages("Asha", "What's my balance?", "- A made up rule.")

    assert [message["role"] for message in messages] == ["system", "user"]
    assert messages[1]["content"] == "What's my balance?"


def test_the_instructions_name_the_customer() -> None:
    instructions = build_instructions("Asha")

    assert "Asha" in instructions
    assert "Ravi" not in instructions


def test_the_instructions_ask_for_i_dont_know_when_the_rules_are_silent() -> None:
    assert UNKNOWN_ANSWER in build_instructions("Asha")


def test_i_dont_know_is_only_for_questions_about_how_the_bank_works() -> None:
    """Small models took an unconditional rule 3 as leave to give up.

    llama3.2:3b sent the money, then answered "I don't know" anyway, and
    qwen3:1.7b said it before calling a tool at all. The instruction has to
    say when those three words apply, not just what they are.
    """
    instructions = build_instructions("Asha")

    said_here = instructions.index(f"and nothing else, and only when the question")
    line = instructions[said_here : instructions.index(UNKNOWN_ANSWER, said_here)]

    assert "how the bank works" in line
    assert "rules below do not answer it" in line


def test_the_instructions_forbid_i_dont_know_once_a_tool_has_answered() -> None:
    instructions = build_instructions("Asha")

    assert f'never say "{UNKNOWN_ANSWER}" after using one' in instructions
    assert "never refuse because you have not checked something first" in instructions


def test_the_instructions_say_the_tools_are_for_the_customers_own_account() -> None:
    instructions = build_instructions("Asha")

    assert "tools" in instructions
    assert "only ever see Asha's account" in instructions
    assert "send money" in instructions


def test_the_banks_rules_are_read_from_the_file_and_mention_the_note_limit() -> None:
    bank_rules = read_bank_rules(get_settings().bank_rules_path)

    assert "200" in bank_rules
    assert "note" in bank_rules.lower()


def test_the_rules_say_nothing_about_credit_cards() -> None:
    # If this ever fails, the assistant may rightly stop saying "I don't know".
    bank_rules = read_bank_rules(get_settings().bank_rules_path)

    assert "credit card" not in bank_rules.lower()
