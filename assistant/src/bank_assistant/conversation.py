"""The back and forth: the model asks for tools, we run them, it answers.

One turn is one trip to the model. If the model asks for tools, each call goes
through safety.py first, the result goes back into the conversation, and the
model is asked again. After a fixed number of turns we stop, so a model that
keeps asking for tools cannot keep us here.
"""

from __future__ import annotations

from typing import Any

from . import safety
from .llm import LanguageModel, ToolCall
from .prompts import UNKNOWN_ANSWER, build_messages
from .tools import BankTools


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

    said = ""
    for _ in range(max_steps):
        reply = await model.reply(messages, offered)
        said = reply.text or said

        if not reply.wants_tools:
            return reply.text or UNKNOWN_ANSWER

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

    # Out of turns. Whatever the model last managed to say is the best we have.
    return said or UNKNOWN_ANSWER


async def _run(customer: str, call: ToolCall, tools: BankTools) -> str:
    """Runs one tool the model asked for, as the customer and no one else."""
    checked = safety.check(customer, call.name, call.arguments)
    if not checked.allowed:
        return checked.refusal or ""
    return await tools.call(checked.name, checked.arguments)
