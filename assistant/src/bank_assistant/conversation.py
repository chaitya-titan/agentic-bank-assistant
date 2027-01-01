"""The back and forth: the model asks for tools, we run them, it answers.

One turn is one trip to the model. If the model asks for tools, each call goes
through safety.py first, the result goes back into the conversation, and the
model is asked again. After a fixed number of turns we stop, so a model that
keeps asking for tools cannot keep us here.

Two things can go wrong here, and neither is the same as not knowing: the model
can come back with nothing at all, and it can keep asking for tools until the
turns run out. Both say so, so that "I don't know" only ever means what it says.
"""

from __future__ import annotations

import logging
from typing import Any

from . import safety
from .llm import LanguageModel, ToolCall
from .prompts import build_messages
from .tools import BankTools

logger = logging.getLogger(__name__)

#: Said when the assistant broke down, rather than when it did not know.
SOMETHING_WENT_WRONG = (
    "Sorry, something went wrong. Please check your balance before you try again."
)


async def answer_for(
    customer: str,
    message: str,
    *,
    model: LanguageModel,
    tools: BankTools,
    bank_rules: str,
    max_steps: int,
) -> str:
    """Answers one customer's message, using the tools if the model asks for them."""
    messages: list[dict[str, Any]] = build_messages(customer, message, bank_rules)
    offered = safety.tools_for_customer(await tools.list_tools())

    for _ in range(max_steps):
        reply = await model.reply(messages, offered)

        if not reply.wants_tools:
            if not reply.text:
                logger.warning("The model said nothing at all.")
                return SOMETHING_WENT_WRONG
            return reply.text

        messages.append(
            {
                "role": "assistant",
                "content": reply.text,
                "tool_calls": [
                    {"function": {"name": call.name, "arguments": call.arguments}}
                    for call in reply.tool_calls
                ],
            }
        )
        for call in reply.tool_calls:
            messages.append(
                {
                    "role": "tool",
                    "name": call.name,
                    "content": await _run(customer, call, tools),
                }
            )

    # Out of turns. Whatever the model last managed to say is half an answer at
    # best, so we do not pass it off as the real one.
    logger.warning("The model ran out of steps after %d turns.", max_steps)
    return SOMETHING_WENT_WRONG


async def _run(customer: str, call: ToolCall, tools: BankTools) -> str:
    """Runs one tool the model asked for, as the customer and no one else."""
    checked = safety.check(customer, call.name, call.arguments)
    if not checked.allowed:
        logger.info("Tool %s: refused (%s)", call.name, checked.refusal)
        return checked.refusal or ""
    logger.info("Tool %s: ran", call.name)
    return await tools.call(checked.name, checked.arguments)
