"""The assistant's /chat endpoint, reached over HTTP."""

from __future__ import annotations

import httpx

from .settings import Settings, get_settings


class AssistantError(RuntimeError):
    """The assistant refused the request, or could not be reached."""


class Assistant:
    """Talks to the running assistant. Tests give it a fake in its place."""

    def __init__(
        self,
        settings: Settings | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._settings = settings or get_settings()
        self._transport = transport

    async def ask(self, customer: str, message: str) -> str:
        """What the assistant answers one customer. Its words, nothing more."""
        try:
            async with httpx.AsyncClient(
                base_url=self._settings.assistant_url.rstrip("/"),
                timeout=self._settings.request_timeout_seconds,
                transport=self._transport,
            ) as client:
                response = await client.post(
                    "/chat", json={"customer": customer, "message": message}
                )
        except httpx.HTTPError as error:
            where = self._settings.assistant_url
            raise AssistantError(
                f"Could not reach the assistant at {where}: {error}"
            ) from error

        if not response.is_success:
            raise AssistantError(
                f"The assistant failed the request (status {response.status_code})."
            )
        try:
            return str(response.json()["answer"])
        except (ValueError, KeyError, TypeError) as error:
            raise AssistantError("The assistant's answer could not be read.") from error
