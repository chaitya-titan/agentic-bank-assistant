"""The assistant's web app: POST /chat with a customer and a message."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from functools import lru_cache
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, status

from .conversation import answer_for
from .llm import LanguageModel, ModelUnavailableError, OllamaModel
from .prompts import read_bank_rules
from .schemas import ChatRequest, ChatResponse
from .settings import Settings, get_settings
from .tools import BankTools, McpBankTools, ToolsUnavailableError


@lru_cache(maxsize=1)
def get_model() -> LanguageModel:
    """The real model. Tests override this with a fake, so they never go out."""
    return OllamaModel(get_settings())


@lru_cache(maxsize=1)
def get_tools() -> BankTools:
    """The real tools. Tests override this with a fake, so no server is started."""
    return McpBankTools(get_settings())


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Shuts the bank's tools down with the app, if they were ever started."""
    yield
    tools = get_tools()
    if isinstance(tools, McpBankTools):
        await tools.aclose()


app = FastAPI(
    title="Bank assistant",
    description=(
        "Answers customers' questions from the bank's rules, and acts on the "
        "customer's own account through the bank's tools."
    ),
    lifespan=lifespan,
)


@app.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    model: Annotated[LanguageModel, Depends(get_model)],
    tools: Annotated[BankTools, Depends(get_tools)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> ChatResponse:
    customer = request.customer.strip()
    message = request.message.strip()
    if not customer:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="A customer is required"
        )
    if not message:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="A message is required"
        )

    bank_rules = read_bank_rules(settings.bank_rules_path)
    try:
        answer = await answer_for(
            customer,
            message,
            model=model,
            tools=tools,
            bank_rules=bank_rules,
            max_steps=settings.max_steps,
        )
    except ModelUnavailableError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(error)
        ) from error
    except ToolsUnavailableError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(error)
        ) from error

    return ChatResponse(answer=answer)
