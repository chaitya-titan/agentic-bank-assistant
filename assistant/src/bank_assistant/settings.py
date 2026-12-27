"""Settings, all overridable from the environment."""

from __future__ import annotations

import os
import shlex
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

#: The assistant's own folder, which holds the bank's rules.
PACKAGE_ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = PACKAGE_ROOT.parent.parent

DEFAULT_MODEL = "llama3.2:3b"
DEFAULT_OLLAMA_URL = "http://localhost:11434"

#: The bank's tools live next to the assistant, in the same checkout.
BANK_TOOLS_ROOT = PROJECT_ROOT.parent / "bank-tools"

#: How the bank's tools are started. They speak MCP over stdio, so we launch them.
DEFAULT_BANK_TOOLS_COMMAND = f"uv --directory {BANK_TOOLS_ROOT} run bank-tools"

#: The model may ask for tools a few times before it answers. Then we stop.
DEFAULT_MAX_STEPS = 5


@dataclass(frozen=True)
class Settings:
    """Where the model lives, which rules to answer from, and how to reach the tools."""

    model: str = DEFAULT_MODEL
    ollama_url: str = DEFAULT_OLLAMA_URL
    bank_rules_path: Path = PROJECT_ROOT / "bank-rules.md"
    bank_tools_command: str = DEFAULT_BANK_TOOLS_COMMAND
    max_steps: int = DEFAULT_MAX_STEPS
    request_timeout_seconds: float = 60.0

    @property
    def bank_tools_argv(self) -> list[str]:
        """The command, split the way a shell would split it."""
        return shlex.split(self.bank_tools_command)

    @classmethod
    def from_environment(cls) -> "Settings":
        return cls(
            model=os.getenv("OLLAMA_MODEL", DEFAULT_MODEL),
            ollama_url=os.getenv("OLLAMA_URL", DEFAULT_OLLAMA_URL),
            bank_rules_path=Path(
                os.getenv("BANK_RULES_PATH", str(PROJECT_ROOT / "bank-rules.md"))
            ),
            bank_tools_command=os.getenv(
                "BANK_TOOLS_COMMAND", DEFAULT_BANK_TOOLS_COMMAND
            ),
            max_steps=int(os.getenv("MAX_TOOL_STEPS", str(DEFAULT_MAX_STEPS))),
            request_timeout_seconds=float(os.getenv("REQUEST_TIMEOUT_SECONDS", "60")),
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings.from_environment()
