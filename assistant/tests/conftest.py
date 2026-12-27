"""Shared fixtures. Every test here uses a fake model, so results never vary."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from bank_assistant.llm import ModelUnavailableError
from bank_assistant.main import app, get_model


class FakeModel:
    """Stands in for the real model: records each prompt, gives a fixed answer."""

    def __init__(self, answer: str = "A fixed answer.") -> None:
        self.answer_to_give = answer
        self.prompts: list[str] = []

    def answer(self, prompt: str) -> str:
        self.prompts.append(prompt)
        return self.answer_to_give

    @property
    def last_prompt(self) -> str:
        assert self.prompts, "The model was never asked anything"
        return self.prompts[-1]


class BrokenModel:
    """A model that cannot be reached."""

    def answer(self, prompt: str) -> str:
        raise ModelUnavailableError("Could not reach the model 'llama3.2:3b'")


@pytest.fixture
def fake_model() -> FakeModel:
    return FakeModel()


@pytest.fixture
def client(fake_model: FakeModel) -> Iterator[TestClient]:
    app.dependency_overrides[get_model] = lambda: fake_model
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
