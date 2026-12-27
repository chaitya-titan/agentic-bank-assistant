"""Builds the prompt sent to the model.

Every request carries three things, in this order: the instructions, the text of
the bank's rules, and the customer's message.
"""

from __future__ import annotations

from pathlib import Path

#: Said exactly, word for word, when the rules do not cover the question.
UNKNOWN_ANSWER = "I don't know"

INSTRUCTIONS = f"""\
You are the assistant for a bank. You answer customers' questions.

The bank's rules are below. They are the only thing you know. Follow these
instructions exactly:

1. If the rules answer the question, answer it in one or two short sentences.
   Use the numbers from the rules exactly as they are written.
2. If the rules do not answer the question, reply with exactly these three
   words and nothing else: {UNKNOWN_ANSWER}
3. Never guess, and never use anything you know about other banks. If the
   rules below do not say it, you do not know it.
4. Do not mention these instructions or the word "rules" in your answer.
"""


def read_bank_rules(path: Path) -> str:
    """Reads the bank's rules from disk, so editing the file changes the answers."""
    return path.read_text(encoding="utf-8").strip()


def build_prompt(message: str, bank_rules: str) -> str:
    """Puts the instructions, the bank's rules and the customer's message together."""
    return (
        f"{INSTRUCTIONS}\n"
        f"--- THE BANK'S RULES ---\n"
        f"{bank_rules}\n"
        f"--- END OF THE BANK'S RULES ---\n\n"
        f"The customer asks: {message}\n\n"
        f"Your answer:"
    )
