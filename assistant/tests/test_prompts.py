"""The prompt must carry the three things, every time."""

from __future__ import annotations

from bank_assistant.prompts import (
    INSTRUCTIONS,
    UNKNOWN_ANSWER,
    build_prompt,
    read_bank_rules,
)
from bank_assistant.settings import get_settings


def test_the_prompt_holds_the_instructions_the_rules_and_the_message() -> None:
    prompt = build_prompt("How much to open an account?", "- A made up rule.")

    assert INSTRUCTIONS in prompt
    assert "- A made up rule." in prompt
    assert "How much to open an account?" in prompt


def test_the_instructions_come_before_the_rules_and_the_rules_before_the_message() -> None:
    prompt = build_prompt("A question.", "- A made up rule.")

    assert prompt.index(INSTRUCTIONS) < prompt.index("- A made up rule.")
    assert prompt.index("- A made up rule.") < prompt.index("A question.")


def test_the_instructions_ask_for_i_dont_know_when_the_rules_are_silent() -> None:
    assert UNKNOWN_ANSWER in INSTRUCTIONS


def test_the_banks_rules_are_read_from_the_file_and_mention_the_note_limit() -> None:
    bank_rules = read_bank_rules(get_settings().bank_rules_path)

    assert "200" in bank_rules
    assert "note" in bank_rules.lower()


def test_the_rules_say_nothing_about_credit_cards() -> None:
    # If this ever fails, the assistant may rightly stop saying "I don't know".
    bank_rules = read_bank_rules(get_settings().bank_rules_path)

    assert "credit card" not in bank_rules.lower()
