"""The language model behind the assistant, and the fake-friendly seam in front of it."""

from __future__ import annotations

from typing import Protocol

import httpx

from .settings import Settings


class ModelUnavailableError(RuntimeError):
    """Raised when the model cannot be reached or answers with an error."""


class LanguageModel(Protocol):
    """Anything that can turn a prompt into an answer. Tests supply a fake."""

    def answer(self, prompt: str) -> str:  # pragma: no cover - a protocol
        ...


class OllamaModel:
    """Talks to a model running locally under Ollama."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def answer(self, prompt: str) -> str:
        try:
            response = httpx.post(
                f"{self._settings.ollama_url.rstrip('/')}/api/generate",
                json={
                    "model": self._settings.model,
                    "prompt": prompt,
                    "stream": False,
                    # Keep answers steady: the same question gives the same answer.
                    "options": {"temperature": 0},
                },
                timeout=self._settings.request_timeout_seconds,
            )
            response.raise_for_status()
        except httpx.HTTPError as error:
            raise ModelUnavailableError(
                f"Could not reach the model {self._settings.model!r}: {error}"
            ) from error

        return response.json().get("response", "").strip()
