"""Settings, all overridable from the environment."""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache

DEFAULT_BANK_URL = "http://localhost:8080"


@dataclass(frozen=True)
class Settings:
    """Where the bank lives, and how long to wait for it."""

    bank_url: str = DEFAULT_BANK_URL
    request_timeout_seconds: float = 30.0

    @classmethod
    def from_environment(cls) -> "Settings":
        return cls(
            bank_url=os.getenv("BANK_URL", DEFAULT_BANK_URL),
            request_timeout_seconds=float(os.getenv("REQUEST_TIMEOUT_SECONDS", "30")),
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings.from_environment()
