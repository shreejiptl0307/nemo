"""Interactive or CLI setup for connecting a specific project/chat to its own Telegram bot."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from install_hook import install_hook, resolve_hooks_path
from preflight import ensure_prerequisites
from telegram_client import TelegramClient


def wait_for_chat_id(tg: TelegramClient, bot_username: str) -> str:
    """Poll Telegram getUpdates until the user sends a message to the bot."""
    print(f"\nSend any message (e.g. /start) to @{bot_username} in Telegram now...")
    offset: int | None = None
    while True:
        updates = tg.get_updates(offset=offset, timeout=20)
        for upd in updates:
            offset = upd["update_id"] + 1
            msg = upd.get("message") or {}
            chat = msg.get("chat") or {}
            chat_id = chat.get("id")
            if chat_id is not None:
                return str(chat_id)


def write_env_file(env_path: Path, token: str, chat_id: str, target_app: str) -> None:
    env_path.parent.mkdir(parents=True, exist_ok=True)
    content = (
        f"TELEGRAM_BOT_TOKEN={token}\n"
        f"TELEGRAM_CHAT_ID={chat_id}\n"
        f"TARGET_APP={target_app}\n"
        "FOCUS_SHORTCUT=\n"
        "PASTE_DELAY_SECONDS=0.25\n"
        "POLL_TIMEOUT_SECONDS=30\n"
        "MAX_REPLY_CHARS=12000\n"
    )
    env_path.write_text(content, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Configure Nemo Telegram bridge for a project/chat.")
    parser.add_argument("--workspace", type=Path, default=None, help="Target project directory (installs per-workspace hook & .env)")
    parser.add_argument("--token", default="", help="Telegram Bot Token from @BotFather")
    parser.add_argument("--chat-id", default="", help="Telegram chat_id (auto-detected if omitted)")
    parser.add_argument("--app", default="", help="Target desktop app name (default: Antigravity)")
    parser.add_argument("--global-hook", action="store_true", help="Install Stop hook globally in ~/.gemini/config/hooks.json")
    parser.add_argument("--yes", "-y", action="store_true", help="Auto-install missing OS prerequisites without prompting")
    args = parser.parse_args()

    if not ensure_prerequisites(auto_yes=args.yes, interactive=not args.yes):
        print("Error: Required prerequisites are missing.", file=sys.stderr)
        sys.exit(1)

    token = args.token.strip() or input("Enter Telegram Bot Token (from @BotFather): ").strip()
    if not token:
        print("Error: Telegram Bot Token is required.", file=sys.stderr)
        sys.exit(1)

    tg = TelegramClient(token, timeout=30)
    me = tg._request("getMe")
    bot_username = me.get("username", "your_bot")
    print(f"Verified bot: @{bot_username}")

    chat_id = args.chat_id.strip()
    if not chat_id:
        entered = input("Enter your Telegram chat_id (leave blank to auto-detect from Telegram): ").strip()
        chat_id = entered or wait_for_chat_id(tg, bot_username)
    print(f"Using chat_id: {chat_id}")

    target_app = args.app.strip() or input("Target macOS app [Antigravity]: ").strip() or "Antigravity"

    if args.workspace:
        workspace = args.workspace.resolve()
        env_path = workspace / ".nemo" / ".env"
        hooks_path = resolve_hooks_path(workspace=None if args.global_hook else workspace)
    else:
        env_path = Path(__file__).resolve().parent / ".env"
        hooks_path = resolve_hooks_path()

    write_env_file(env_path, token, chat_id, target_app)
    print(f"Saved config to {env_path}")

    hook_file = install_hook(hooks_path=hooks_path, env_file=env_path)
    print(f"Installed Stop hook in {hook_file}")

    tg.send_message(chat_id, f"Nemo connected! Bot @{bot_username} is linked to {env_path.parent}.")
    print("\nSetup complete! Start the bot with:")
    print(f'  python3 "{Path(__file__).resolve().parent / "bot.py"}" --env "{env_path}"')


if __name__ == "__main__":
    main()
