"""Minimal Telegram Bot API client (getUpdates long polling and sendMessage)."""

from __future__ import annotations

from typing import Any, Protocol

import httpx


class ChatBlocked(Exception):
    """The user blocked the bot or deleted the chat; stop messaging it."""


class Messenger(Protocol):
    def send(self, chat_id: int, text: str) -> None: ...


class TelegramClient:
    def __init__(self, token: str, api_url: str = "https://api.telegram.org", client=None):
        self._client = client or httpx.Client(base_url=f"{api_url}/bot{token}", timeout=20.0)

    def _call(self, method: str, payload: dict[str, Any]) -> Any:
        response = self._client.post(f"/{method}", json=payload)
        if response.status_code == 403:
            raise ChatBlocked(response.json().get("description", "forbidden"))
        response.raise_for_status()
        body = response.json()
        if not body.get("ok"):
            raise RuntimeError(f"Telegram {method} failed: {body.get('description')}")
        return body["result"]

    def get_updates(self, offset: int | None) -> list[dict[str, Any]]:
        payload: dict[str, Any] = {"timeout": 0, "allowed_updates": ["message"]}
        if offset is not None:
            payload["offset"] = offset
        return self._call("getUpdates", payload)

    def send(self, chat_id: int, text: str) -> None:
        self._call(
            "sendMessage",
            {
                "chat_id": chat_id,
                "text": text,
                "parse_mode": "HTML",
                "link_preview_options": {"is_disabled": True},
            },
        )
