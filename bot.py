"""Telegram bot daemon that forwards prompts into the open Antigravity desktop app."""

from __future__ import annotations

import logging
import sys
import time

from config import Config
from gui_injector import inject_prompt_to_app, is_app_running
from telegram_client import TelegramClient

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger("nemo.bot")


def handle_command(
    text: str,
    chat_id: str,
    config: Config,
    tg: TelegramClient,
) -> bool:
    """Handle slash commands. Returns True if the message was a command."""
    cmd_parts = text.strip().split(maxsplit=1)
    cmd = cmd_parts[0].lower()
    arg = cmd_parts[1].strip() if len(cmd_parts) > 1 else ""

    if cmd in ("/start", "/help"):
        tg.send_message(
            chat_id,
            "Nemo Bridge is running.\n\n"
            f"Target app: {config.target_app}\n"
            f"Your chat_id: {chat_id}\n\n"
            "Commands:\n"
            "/status - Check if target app is running\n"
            "/app <Name> - Switch target app (e.g. Antigravity, Antigravity IDE, Claude, Codex)\n"
            "/id - Show your Telegram chat_id\n"
            "/ping - Health check\n\n"
            "Send any other text to type it into the open app and press Enter.",
        )
        return True

    if cmd == "/id":
        tg.send_message(chat_id, f"Your Telegram chat_id is: `{chat_id}`")
        return True

    if cmd == "/ping":
        tg.send_message(chat_id, "pong")
        return True

    if cmd == "/status":
        running = is_app_running(config.target_app)
        state = "running" if running else "NOT running"
        tg.send_message(chat_id, f"App '{config.target_app}' is currently {state}.")
        return True

    if cmd == "/app":
        if not arg:
            tg.send_message(chat_id, f"Current target app: {config.target_app}\nUsage: /app <AppName>")
        else:
            config.target_app = arg
            tg.send_message(chat_id, f"Switched target app to: {config.target_app}")
        return True

    return False


def run_bot(config: Config) -> None:
    if not config.telegram_bot_token:
        logger.error("TELEGRAM_BOT_TOKEN is missing. Copy .env.example to .env and set it.")
        sys.exit(1)

    tg = TelegramClient(config.telegram_bot_token, timeout=config.poll_timeout_seconds + 15)
    offset: int | None = None

    logger.info(
        "Nemo Telegram bot started. Target app=%r, allowed chat_id=%r",
        config.target_app,
        config.telegram_chat_id or "<ANY - setup mode>",
    )

    while True:
        try:
            updates = tg.get_updates(offset=offset, timeout=config.poll_timeout_seconds)
            for upd in updates:
                offset = upd["update_id"] + 1
                msg = upd.get("message") or {}
                text = msg.get("text")
                chat = msg.get("chat") or {}
                chat_id = str(chat.get("id", ""))

                if not text or not chat_id:
                    continue

                if config.telegram_chat_id and chat_id != config.telegram_chat_id:
                    logger.warning("Ignoring unauthorized message from chat_id=%s", chat_id)
                    continue

                if not config.telegram_chat_id and text.strip().startswith("/"):
                    handle_command(text, chat_id, config, tg)
                    continue

                if not config.telegram_chat_id:
                    tg.send_message(
                        chat_id,
                        f"Setup required: add TELEGRAM_CHAT_ID={chat_id} to your .env file and restart Nemo.",
                    )
                    continue

                if text.startswith("/") and handle_command(text, chat_id, config, tg):
                    continue

                logger.info("Injecting prompt into %s (%d chars)", config.target_app, len(text))
                try:
                    inject_prompt_to_app(
                        config.target_app,
                        text,
                        window_title=config.target_window_title,
                        focus_shortcut=config.focus_shortcut,
                        paste_delay_seconds=config.paste_delay_seconds,
                    )
                    tg.send_message(chat_id, f"Sent to {config.target_app}.")
                except Exception as exc:
                    logger.exception("Failed to inject prompt")
                    tg.send_message(chat_id, f"Failed to send to {config.target_app}: {exc}")

        except KeyboardInterrupt:
            logger.info("Shutting down Nemo bot.")
            break
        except Exception as exc:
            logger.error("Polling error: %s", exc)
            time.sleep(3)


if __name__ == "__main__":
    import argparse

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="Run Nemo Telegram <-> Desktop AI bridge bot.")
    parser.add_argument("--env", default=None, help="Path to a project-specific .env file")
    args = parser.parse_args()
    run_bot(Config.from_env(args.env))
