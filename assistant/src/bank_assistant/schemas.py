"""What /chat takes in and gives back."""

from __future__ import annotations

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    customer: str = Field(description="The name of the customer who is talking.")
    message: str = Field(description="What the customer said.")


class ChatResponse(BaseModel):
    answer: str
