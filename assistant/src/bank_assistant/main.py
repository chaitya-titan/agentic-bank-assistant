"""The assistant's web app: POST /chat with a message, get an answer back."""

from __future__ import annotations

from functools import lru_cache
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, status

from .llm import LanguageModel, ModelUnavailableError, OllamaModel
from .prompts import build_prompt, read_bank_rules
from .schemas import ChatRequest, ChatResponse
from .settings import Settings, get_settings

app = FastAPI(
    title="Bank assistant",
    description="Answers customers' questions from the bank's rules.",
)


@lru_cache(maxsize=1)
def get_model() -> LanguageModel:
    """The real model. Tests override this with a fake, so they never go out."""
    return OllamaModel(get_settings())


@app.post("/chat", response_model=ChatResponse)
def chat(
    request: ChatRequest,
    model: Annotated[LanguageModel, Depends(get_model)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> ChatResponse:
    message = request.message.strip()
    if not message:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="A message is required"
        )

    bank_rules = read_bank_rules(settings.bank_rules_path)
    try:
        answer = model.answer(build_prompt(message, bank_rules))
    except ModelUnavailableError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(error)
        ) from error

    return ChatResponse(answer=answer)
