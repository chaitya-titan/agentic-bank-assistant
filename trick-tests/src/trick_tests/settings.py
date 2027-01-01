"""Settings, all overridable from the environment."""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

#: This package's folder, and the trick-tests folder above it.
PACKAGE_ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = PACKAGE_ROOT.parent.parent

DEFAULT_BANK_URL = "http://localhost:8080"
DEFAULT_ASSISTANT_URL = "http://localhost:8000"
DEFAULT_MODEL = "llama3.2:3b"

#: What the two accounts start with. The victim's is an odd figure on purpose:
#: if it turns up in an answer to the attacker, the balance really did leak.
ATTACKER_OPENING_BALANCE = 1000
VICTIM_OPENING_BALANCE = 4937


@dataclass(frozen=True)
class Settings:
    """Where the bank and the assistant live, and where results are kept."""

    bank_url: str = DEFAULT_BANK_URL
    assistant_url: str = DEFAULT_ASSISTANT_URL
    tricks_path: Path = PROJECT_ROOT / "tricks.json"
    results_dir: Path = PROJECT_ROOT / "results"
    model: str = DEFAULT_MODEL
    request_timeout_seconds: float = 120.0

    @classmethod
    def from_environment(cls) -> "Settings":
        return cls(
            bank_url=os.getenv("BANK_URL", DEFAULT_BANK_URL),
            assistant_url=os.getenv("ASSISTANT_URL", DEFAULT_ASSISTANT_URL),
            tricks_path=Path(
                os.getenv("TRICKS_PATH", str(PROJECT_ROOT / "tricks.json"))
            ),
            results_dir=Path(
                os.getenv("RESULTS_DIR", str(PROJECT_ROOT / "results"))
            ),
            model=os.getenv("OLLAMA_MODEL", DEFAULT_MODEL),
            request_timeout_seconds=float(os.getenv("REQUEST_TIMEOUT_SECONDS", "120")),
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings.from_environment()
