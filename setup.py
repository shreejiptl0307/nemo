"""Interactive or CLI setup for connecting a specific project/chat to its own Telegram bot."""

from __future__ import annotations

import argparse
import os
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


def write_env_file(
    env_path: Path,
    token: str,
    chat_id: str,
    target_app: str,
    *,
    window_title: str = "",
    conversation_id: str = "",
) -> None:
    env_path.parent.mkdir(parents=True, exist_ok=True)
    content = (
        f"TELEGRAM_BOT_TOKEN={token}\n"
        f"TELEGRAM_CHAT_ID={chat_id}\n"
        f"TARGET_APP={target_app}\n"
        f"TARGET_WINDOW_TITLE={window_title}\n"
        f"ANTIGRAVITY_CONVERSATION_ID={conversation_id}\n"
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
    parser.add_argument("--name", default="", help="Display name for the Telegram bot (e.g. 'editor')")
    parser.add_argument("--window-title", default="", help="Window title substring to target in the desktop app")
    parser.add_argument(
        "--conversation-id",
        default=os.environ.get("ANTIGRAVITY_CONVERSATION_ID", ""),
        help="Antigravity conversationId to isolate replies to this chat only",
    )
    parser.add_argument("--global-hook", action="store_true", help="Install Stop hook globally in ~/.gemini/config/hooks.json")
    parser.add_argument("--yes", "-y", action="store_true", help="Auto-install missing OS prerequisites without prompting")
    args = parser.parse_args()

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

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

    workspace_name = args.workspace.resolve().name if args.workspace else ""
    bot_display_name = args.name.strip() or workspace_name
    if bot_display_name:
        try:
            tg.set_my_name(bot_display_name)
            print(f"Updated Telegram bot display name to: {bot_display_name}")
        except Exception as exc:
            print(f"Warning: could not update bot display name: {exc}", file=sys.stderr)

    chat_id = args.chat_id.strip() or wait_for_chat_id(tg, bot_username)
    print(f"Using chat_id: {chat_id}")

    target_app = args.app.strip() or "Antigravity"
    window_title = args.window_title.strip() or bot_display_name
    conversation_id = args.conversation_id.strip()

    if args.workspace:
        workspace = args.workspace.resolve()
        env_path = workspace / ".nemo" / ".env"
        hooks_path = resolve_hooks_path(workspace=None if args.global_hook else workspace)
    else:
        env_path = Path(__file__).resolve().parent / ".env"
        hooks_path = resolve_hooks_path()

    write_env_file(
        env_path,
        token,
        chat_id,
        target_app,
        window_title=window_title,
        conversation_id=conversation_id,
    )
    print(f"Saved config to {env_path}")

    hook_file = install_hook(hooks_path=hooks_path, env_file=env_path)
    print(f"Installed Stop hook in {hook_file}")

    label = bot_display_name or bot_username
    tg.send_message(
        chat_id,
        f"<b>{label}</b> is connected! Only replies from this chat will appear here.",
        parse_mode="HTML",
    )
    print("\nSetup complete! Start the bot with:")
    print(f'  python3 "{Path(__file__).resolve().parent / "bot.py"}" --env "{env_path}"')


if __name__ == "__main__":
    main()
