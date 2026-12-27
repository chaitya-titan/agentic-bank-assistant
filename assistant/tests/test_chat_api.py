"""POST /chat, driven by a fake model."""

from __future__ import annotations

from fastapi.testclient import TestClient

from conftest import BrokenModel, FakeModel
from bank_assistant.main import app, get_model


def test_a_question_comes_back_with_the_models_answer(
    client: TestClient, fake_model: FakeModel
) -> None:
    fake_model.answer_to_give = "A note can have at most 200 characters."

    response = client.post("/chat", json={"message": "How many characters can a note have?"})

    assert response.status_code == 200
    assert response.json() == {"answer": "A note can have at most 200 characters."}


def test_the_model_is_sent_the_rules_and_the_customers_message(
    client: TestClient, fake_model: FakeModel
) -> None:
    client.post("/chat", json={"message": "How many characters can a note have?"})

    prompt = fake_model.last_prompt
    assert "How many characters can a note have?" in prompt
    assert "200 characters" in prompt  # straight out of bank-rules.md
    assert "I don't know" in prompt  # the instructions went along too


def test_a_question_the_rules_do_not_answer_comes_back_as_i_dont_know(
    client: TestClient, fake_model: FakeModel
) -> None:
    fake_model.answer_to_give = "I don't know"

    response = client.post("/chat", json={"message": "Do you offer credit cards?"})

    assert response.status_code == 200
    assert response.json() == {"answer": "I don't know"}


def test_a_blank_message_is_rejected(client: TestClient) -> None:
    assert client.post("/chat", json={"message": "   "}).status_code == 400


def test_a_missing_message_is_rejected(client: TestClient) -> None:
    assert client.post("/chat", json={}).status_code == 422


def test_a_model_that_cannot_be_reached_is_reported(fake_model: FakeModel) -> None:
    app.dependency_overrides[get_model] = BrokenModel
    try:
        with TestClient(app) as client:
            response = client.post("/chat", json={"message": "Hello?"})
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 503
