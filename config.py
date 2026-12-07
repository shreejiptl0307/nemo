"""Configuration loader for Nemo Telegram <-> Desktop AI bridge."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
DEFAULT_ENV_PATH = PROJECT_ROOT / ".env"


def resolve_env_path(env_path: str | Path | None = None) -> Path:
    """Resolve the .env path from explicit arg, NEMO_ENV_FILE env var, or default."""
    if env_path:
        return Path(env_path).expanduser().resolve()
    env_override = os.environ.get("NEMO_ENV_FILE", "").strip()
    if env_override:
        return Path(env_override).expanduser().resolve()
    return DEFAULT_ENV_PATH


def load_dotenv(env_path: Path = DEFAULT_ENV_PATH) -> dict[str, str]:
    """Load key=value pairs from a .env file into os.environ (without overwriting)."""
    loaded: dict[str, str] = {}
    if not env_path.is_file():
        return loaded

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            loaded[key] = value
            os.environ.setdefault(key, value)
    return loaded


@dataclass
class Config:
    telegram_bot_token: str
    telegram_chat_id: str
    target_app: str = "Antigravity"
    target_window_title: str = ""
    conversation_id: str = ""
    focus_shortcut: str = ""
    paste_delay_seconds: float = 0.25
    poll_timeout_seconds: int = 30
    max_reply_chars: int = 12000

    @classmethod
    def from_env(cls, env_path: str | Path | None = None) -> "Config":
        resolved = resolve_env_path(env_path)
        load_dotenv(resolved)
        token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
        chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
        target_app = os.environ.get("TARGET_APP", "Antigravity").strip() or "Antigravity"
        target_window_title = os.environ.get("TARGET_WINDOW_TITLE", "").strip()
        conversation_id = os.environ.get("ANTIGRAVITY_CONVERSATION_ID", "").strip()
        focus_shortcut = os.environ.get("FOCUS_SHORTCUT", "").strip()
        paste_delay = float(os.environ.get("PASTE_DELAY_SECONDS", "0.25"))
        poll_timeout = int(os.environ.get("POLL_TIMEOUT_SECONDS", "30"))
        max_reply_chars = int(os.environ.get("MAX_REPLY_CHARS", "12000"))
        return cls(
            telegram_bot_token=token,
            telegram_chat_id=chat_id,
            target_app=target_app,
            target_window_title=target_window_title,
            conversation_id=conversation_id,
            focus_shortcut=focus_shortcut,
            paste_delay_seconds=paste_delay,
            poll_timeout_seconds=poll_timeout,
            max_reply_chars=max_reply_chars,
        )
