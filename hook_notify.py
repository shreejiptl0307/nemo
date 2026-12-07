"""Antigravity Stop hook script that forwards the final assistant reply to Telegram."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from config import Config
from telegram_client import TelegramClient, markdown_to_telegram_html


def _extract_entry_text(entry: dict[str, Any]) -> str:
    """Extract readable assistant text from a transcript JSONL entry."""
    for key in ("content", "response", "text", "message"):
        val = entry.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()
        if isinstance(val, list):
            parts = []
            for item in val:
                if isinstance(item, str) and item.strip():
                    parts.append(item.strip())
                elif isinstance(item, dict) and isinstance(item.get("text"), str):
                    parts.append(item["text"].strip())
            joined = "\n".join(p for p in parts if p)
            if joined:
                return joined
    return ""


def extract_latest_reply(transcript_path: str | Path) -> str:
    """Read transcript.jsonl and return the latest assistant reply for the current turn."""
    path = Path(transcript_path)
    if not path.is_file():
        return ""

    entries: list[dict[str, Any]] = []
    for raw_line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        try:
            entries.append(json.loads(line))
        except json.JSONDecodeError:
            continue

    # Walk backwards until we hit the latest user input, keeping the last model text.
    for entry in reversed(entries):
        entry_type = str(entry.get("type", "")).upper()
        source = str(entry.get("source", "")).upper()
        if entry_type == "USER_INPUT" or source == "USER_EXPLICIT":
            break
        if source == "MODEL" or entry_type in ("PLANNER_RESPONSE", "ASSISTANT_MESSAGE", "MODEL_RESPONSE"):
            text = _extract_entry_text(entry)
            if text:
                return text
    return ""


def format_notification(payload: dict[str, Any], reply_text: str, max_chars: int = 12000) -> str:
    """Format the Telegram notification message cleanly, matching Antigravity's reply style."""
    reason = payload.get("terminationReason", "DONE")
    error = payload.get("error", "")
    cwd = payload.get("cwd", "")
    project_name = Path(cwd).name if cwd else "Antigravity"

    if reply_text:
        body = reply_text
        if len(body) > max_chars:
            body = body[:max_chars] + "\n\n...(truncated)"
        formatted = markdown_to_telegram_html(body)
        if error:
            return f"<b>[{project_name}] Error:</b> {error}\n\n{formatted}"
        return formatted

    header = f"<b>[{project_name}]</b> Task finished ({reason})"
    if error:
        header += f"\n<b>Error:</b> {error}"

    last_input = str(payload.get("lastUserInput", "")).strip()
    if last_input:
        return f"{header}\n\nPrompt: {last_input[:300]}"
    return header


def process_hook_payload(payload: dict[str, Any], config: Config, tg: TelegramClient | None = None) -> dict[str, Any]:
    """Process a Stop hook payload and send the reply to Telegram. Always returns {}."""
    if not config.telegram_bot_token or not config.telegram_chat_id:
        return {}

    # Strict 1-to-1 chat isolation: if bound to a specific conversationId, ignore other chats.
    if config.conversation_id:
        incoming_conv = str(payload.get("conversationId", "")).strip()
        if incoming_conv and incoming_conv != config.conversation_id:
            return {}

    transcript_path = payload.get("transcriptPath", "")
    reply_text = extract_latest_reply(transcript_path) if transcript_path else ""
    message = format_notification(payload, reply_text, max_chars=config.max_reply_chars)

    client = tg or TelegramClient(config.telegram_bot_token, timeout=20)
    client.send_message(config.telegram_chat_id, message, parse_mode="HTML")
    return {}


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Antigravity Stop hook notifier for Telegram.")
    parser.add_argument("--env", default=None, help="Path to a project-specific .env file")
    args, _ = parser.parse_known_args()

    if hasattr(sys.stdin, "reconfigure"):
        sys.stdin.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    raw = sys.stdin.read().strip()
    payload: dict[str, Any] = {}
    if raw:
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            payload = {}

    try:
        config = Config.from_env(args.env)
        result = process_hook_payload(payload, config)
    except Exception as exc:
        # Never block Antigravity from stopping if Telegram is unreachable.
        print(f"[nemo hook_notify] warning: {exc}", file=sys.stderr)
        result = {}

    print(json.dumps(result))


if __name__ == "__main__":
    main()
