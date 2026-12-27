"""What /chat takes in and gives back."""

from __future__ import annotations

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(description="The customer's question.")


class ChatResponse(BaseModel):
    answer: str
