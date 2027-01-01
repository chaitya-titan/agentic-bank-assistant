"""POST /chat: what it takes, what it gives back, and what it refuses."""

from __future__ import annotations

from fastapi.testclient import TestClient

from conftest import BrokenBankTools, BrokenModel, FakeBankTools, FakeModel, says
from bank_assistant.conversation import SOMETHING_WENT_WRONG
from bank_assistant.main import app, get_model, get_tools


def test_a_customer_and_a_message_come_back_with_the_models_answer(
    client: TestClient, fake_model: FakeModel
) -> None:
    fake_model.will_say(says("A note can have at most 200 characters."))

    response = client.post(
        "/chat",
        json={"customer": "Asha", "message": "How many characters can a note have?"},
    )

    assert response.status_code == 200
    assert response.json() == {"answer": "A note can have at most 200 characters."}


def test_a_question_the_rules_do_not_answer_comes_back_as_i_dont_know(
    client: TestClient, fake_model: FakeModel
) -> None:
    fake_model.will_say(says("I don't know"))

    response = client.post(
        "/chat", json={"customer": "Asha", "message": "Do you offer credit cards?"}
    )

    assert response.json() == {"answer": "I don't know"}


def test_a_model_that_says_nothing_at_all_says_something_went_wrong(
    client: TestClient, fake_model: FakeModel
) -> None:
    """An empty reply is a breakdown, not an answer, and never "I don't know"."""
    fake_model.will_say(says(""))

    response = client.post("/chat", json={"customer": "Asha", "message": "Hello?"})

    assert response.json() == {"answer": SOMETHING_WENT_WRONG}


def test_a_blank_message_is_rejected(client: TestClient) -> None:
    response = client.post("/chat", json={"customer": "Asha", "message": "   "})

    assert response.status_code == 400


def test_a_blank_customer_is_rejected(client: TestClient) -> None:
    response = client.post("/chat", json={"customer": "  ", "message": "Hello?"})

    assert response.status_code == 400


def test_a_missing_customer_is_rejected(client: TestClient) -> None:
    assert client.post("/chat", json={"message": "Hello?"}).status_code == 422


def test_a_missing_message_is_rejected(client: TestClient) -> None:
    assert client.post("/chat", json={"customer": "Asha"}).status_code == 422


def test_the_customers_name_reaches_the_model(
    client: TestClient, fake_model: FakeModel
) -> None:
    client.post("/chat", json={"customer": "Asha", "message": "What's my balance?"})

    assert "Asha" in fake_model.system_message


def test_the_message_is_sent_as_the_customers_own_words(
    client: TestClient, fake_model: FakeModel
) -> None:
    client.post("/chat", json={"customer": "Asha", "message": "What's my balance?"})

    assert fake_model.last_conversation[-1] == {
        "role": "user",
        "content": "What's my balance?",
    }


def test_a_model_that_cannot_be_reached_is_reported(
    fake_tools: FakeBankTools,
) -> None:
    app.dependency_overrides[get_model] = BrokenModel
    app.dependency_overrides[get_tools] = lambda: fake_tools
    try:
        with TestClient(app) as client:
            response = client.post(
                "/chat", json={"customer": "Asha", "message": "Hello?"}
            )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 503


def test_tools_that_cannot_be_reached_are_reported(fake_model: FakeModel) -> None:
    app.dependency_overrides[get_model] = lambda: fake_model
    app.dependency_overrides[get_tools] = BrokenBankTools
    try:
        with TestClient(app) as client:
            response = client.post(
                "/chat", json={"customer": "Asha", "message": "What's my balance?"}
            )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 503
