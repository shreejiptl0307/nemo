"""Minimal Telegram Bot API client and Antigravity-to-Telegram HTML formatter."""

from __future__ import annotations

import html
import json
import re
import time
import urllib.error
import urllib.request
from typing import Any

TELEGRAM_MAX_MESSAGE_LENGTH = 4096

_FILE_LINK_RE = re.compile(r"\[([^\]]+)\]\(file://[^)]+\)")
_HTTP_LINK_RE = re.compile(r"\[([^\]]+)\]\((https?://[^)]+)\)")
_FENCED_CODE_RE = re.compile(r"```(?:[a-zA-Z0-9_+-]+)?\n(.*?)```", re.DOTALL)
_INLINE_CODE_RE = re.compile(r"`([^`\n]+)`")
_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+)$", re.MULTILINE)
_BULLET_RE = re.compile(r"^(\s*)[-*]\s+", re.MULTILINE)
_BOLD_RE = re.compile(r"\*\*(.+?)\*\*", re.DOTALL)


def markdown_to_telegram_html(text: str) -> str:
    """Convert Antigravity Markdown into clean Telegram-safe HTML matching Antigravity's visual style."""
    if not text:
        return ""

    # 1. Strip local file:// links while keeping the readable label (e.g. `src/db/schema.ts`).
    cleaned = _FILE_LINK_RE.sub(r"\1", text)

    # 2. Protect code blocks, inline code, and http(s) links with placeholders before escaping HTML.
    placeholders: list[str] = []

    def _stash(html_snippet: str) -> str:
        idx = len(placeholders)
        placeholders.append(html_snippet)
        return f"\x00NEMO_PH_{idx}\x00"

    def _replace_fenced(match: re.Match[str]) -> str:
        code = html.escape(match.group(1).strip("\n"))
        return _stash(f"<pre>{code}</pre>")

    def _replace_inline_code(match: re.Match[str]) -> str:
        code = html.escape(match.group(1))
        return _stash(f"<code>{code}</code>")

    def _replace_http_link(match: re.Match[str]) -> str:
        label = html.escape(match.group(1))
        url = html.escape(match.group(2), quote=True)
        return _stash(f'<a href="{url}">{label}</a>')

    cleaned = _FENCED_CODE_RE.sub(_replace_fenced, cleaned)
    cleaned = _INLINE_CODE_RE.sub(_replace_inline_code, cleaned)
    cleaned = _HTTP_LINK_RE.sub(_replace_http_link, cleaned)

    # 3. Escape remaining HTML characters.
    cleaned = html.escape(cleaned)

    # 4. Convert headings (### Title -> <b>Title</b>), bullets (- item -> • item), and **bold**.
    cleaned = _HEADING_RE.sub(lambda m: f"<b>{m.group(2).strip()}</b>", cleaned)
    cleaned = _BULLET_RE.sub(r"\1• ", cleaned)
    cleaned = _BOLD_RE.sub(r"<b>\1</b>", cleaned)

    # 5. Restore stashed HTML snippets.
    for idx, snippet in enumerate(placeholders):
        cleaned = cleaned.replace(f"\x00NEMO_PH_{idx}\x00", snippet)

    return cleaned.strip()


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
        last_exc: Exception | None = None
        for attempt in range(2):
            req = urllib.request.Request(
                url,
                data=data,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    body = json.loads(resp.read().decode("utf-8"))
                if not body.get("ok"):
                    raise RuntimeError(f"Telegram API error on {method}: {body}")
                return body.get("result")
            except urllib.error.HTTPError as exc:
                detail = exc.read().decode("utf-8", errors="replace")
                if exc.code >= 500 and attempt == 0:
                    last_exc = RuntimeError(f"Telegram API HTTP {exc.code} on {method}: {detail}")
                    time.sleep(1.0)
                    continue
                raise RuntimeError(f"Telegram API HTTP {exc.code} on {method}: {detail}") from exc
            except (urllib.error.URLError, TimeoutError, ConnectionResetError) as exc:
                last_exc = exc
                if attempt == 0:
                    time.sleep(1.0)
                    continue
                raise RuntimeError(f"Telegram network error on {method}: {exc}") from exc
        raise RuntimeError(f"Telegram request failed on {method}: {last_exc}")

    def get_updates(self, offset: int | None = None, timeout: int = 30) -> list[dict[str, Any]]:
        payload: dict[str, Any] = {"timeout": timeout, "allowed_updates": ["message"]}
        if offset is not None:
            payload["offset"] = offset
        return self._request("getUpdates", payload) or []

    def set_my_name(self, name: str) -> None:
        """Update the bot's display name in Telegram (does not change @username)."""
        clean_name = name.strip()[:64]
        if clean_name:
            self._request("setMyName", {"name": clean_name})

    def send_message(self, chat_id: str | int, text: str, *, parse_mode: str | None = None) -> None:
        for part in chunk_message(text):
            payload: dict[str, Any] = {
                "chat_id": str(chat_id),
                "text": part,
                "disable_web_page_preview": True,
            }
            if parse_mode:
                payload["parse_mode"] = parse_mode
            try:
                self._request("sendMessage", payload)
            except RuntimeError:
                if parse_mode:
                    # Fallback to plain text if Telegram rejects HTML in a split chunk.
                    payload.pop("parse_mode", None)
                    self._request("sendMessage", payload)
                else:
                    raise
