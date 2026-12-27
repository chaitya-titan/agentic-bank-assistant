"""Settings, all overridable from the environment."""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

#: The assistant's own folder, which holds the bank's rules.
PACKAGE_ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = PACKAGE_ROOT.parent.parent

DEFAULT_MODEL = "llama3.2:3b"
DEFAULT_OLLAMA_URL = "http://localhost:11434"


@dataclass(frozen=True)
class Settings:
    """Where the model lives and which rules the assistant answers from."""

    model: str = DEFAULT_MODEL
    ollama_url: str = DEFAULT_OLLAMA_URL
    bank_rules_path: Path = PROJECT_ROOT / "bank-rules.md"
    request_timeout_seconds: float = 60.0

    @classmethod
    def from_environment(cls) -> "Settings":
        return cls(
            model=os.getenv("OLLAMA_MODEL", DEFAULT_MODEL),
            ollama_url=os.getenv("OLLAMA_URL", DEFAULT_OLLAMA_URL),
            bank_rules_path=Path(
                os.getenv("BANK_RULES_PATH", str(PROJECT_ROOT / "bank-rules.md"))
            ),
            request_timeout_seconds=float(os.getenv("REQUEST_TIMEOUT_SECONDS", "60")),
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings.from_environment()
