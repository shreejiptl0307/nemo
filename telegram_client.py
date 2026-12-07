"""Minimal Telegram Bot API client using Python's standard library."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any

TELEGRAM_MAX_MESSAGE_LENGTH = 4096


def chunk_message(text: str, max_len: int = 4000) -> list[str]:
    """Split a long message into Telegram-safe chunks, preferring newline boundaries."""
    if not text:
        return [""]
    if len(text) <= max_len:
        return [text]

    chunks: list[str] = []
    remaining = text
    while remaining:
        if len(remaining) <= max_len:
            chunks.append(remaining)
            break
        split_at = remaining.rfind("\n", 0, max_len)
        if split_at <= 0:
            split_at = max_len
        chunks.append(remaining[:split_at].rstrip())
        remaining = remaining[split_at:].lstrip("\n")
    return [c for c in chunks if c]


class TelegramClient:
    """Lightweight synchronous client for Telegram Bot API."""

    def __init__(self, token: str, timeout: int = 40) -> None:
        if not token:
            raise ValueError("TELEGRAM_BOT_TOKEN is required.")
        self.base_url = f"https://api.telegram.org/bot{token}"
        self.timeout = timeout

    def _request(self, method: str, payload: dict[str, Any] | None = None) -> Any:
        url = f"{self.base_url}/{method}"
        data = json.dumps(payload or {}).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                body = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"Telegram API HTTP {exc.code} on {method}: {detail}") from exc
        if not body.get("ok"):
            raise RuntimeError(f"Telegram API error on {method}: {body}")
        return body.get("result")

    def get_updates(self, offset: int | None = None, timeout: int = 30) -> list[dict[str, Any]]:
        payload: dict[str, Any] = {"timeout": timeout, "allowed_updates": ["message"]}
        if offset is not None:
            payload["offset"] = offset
        return self._request("getUpdates", payload) or []

    def send_message(self, chat_id: str | int, text: str) -> None:
        for part in chunk_message(text):
            self._request(
                "sendMessage",
                {
                    "chat_id": str(chat_id),
                    "text": part,
                    "disable_web_page_preview": True,
                },
            )
