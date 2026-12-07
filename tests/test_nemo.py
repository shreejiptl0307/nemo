"""Unit tests for Nemo Telegram <-> Antigravity bridge."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from config import Config, load_dotenv
from gui_injector import get_os
from hook_notify import extract_latest_reply, format_notification, process_hook_payload
from install_hook import HOOK_KEY, install_hook, resolve_hooks_path, uninstall_hook
from preflight import check_prerequisites
from telegram_client import chunk_message, markdown_to_telegram_html


class FakeTelegram:
    def __init__(self) -> None:
        self.sent: list[tuple[str, str]] = []

    def send_message(self, chat_id: str | int, text: str, *, parse_mode: str | None = None) -> None:
        self.sent.append((str(chat_id), text))


class TestNemo(unittest.TestCase):
    def test_chunk_message_splits_long_text(self) -> None:
        text = ("line\n" * 1000).strip()
        chunks = chunk_message(text, max_len=500)
        self.assertGreater(len(chunks), 1)
        for chunk in chunks:
            self.assertLessEqual(len(chunk), 500)

    def test_extract_latest_reply_ignores_previous_turns_and_tool_calls(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            transcript = Path(tmp) / "transcript.jsonl"
            lines = [
                {"source": "USER_EXPLICIT", "type": "USER_INPUT", "content": "old prompt"},
                {"source": "MODEL", "type": "PLANNER_RESPONSE", "content": "old reply"},
                {"source": "USER_EXPLICIT", "type": "USER_INPUT", "content": "new prompt"},
                {"source": "MODEL", "type": "PLANNER_RESPONSE", "thinking": "thinking...", "tool_calls": [{"name": "run_command"}]},
                {"source": "MODEL", "type": "PLANNER_RESPONSE", "content": "Final answer for user."},
            ]
            transcript.write_text("\n".join(json.dumps(x) for x in lines) + "\n", encoding="utf-8")

            reply = extract_latest_reply(transcript)
            self.assertEqual(reply, "Final answer for user.")

    def test_process_hook_payload_sends_reply(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            transcript = Path(tmp) / "transcript.jsonl"
            transcript.write_text(
                json.dumps({"source": "USER_EXPLICIT", "type": "USER_INPUT", "content": "hi"}) + "\n"
                + json.dumps({"source": "MODEL", "type": "PLANNER_RESPONSE", "content": "All tests pass!"}) + "\n",
                encoding="utf-8",
            )
            cfg = Config(telegram_bot_token="tok", telegram_chat_id="12345")
            tg = FakeTelegram()
            res = process_hook_payload(
                {
                    "transcriptPath": str(transcript),
                    "terminationReason": "NO_TOOL_CALL",
                    "cwd": "/Users/Shreeji/Downloads/Nemo",
                },
                cfg,
                tg=tg,  # type: ignore[arg-type]
            )
            self.assertEqual(res, {})
            self.assertEqual(len(tg.sent), 1)
            self.assertEqual(tg.sent[0][0], "12345")
            self.assertEqual(tg.sent[0][1], "All tests pass!")

    def test_markdown_to_telegram_html(self) -> None:
        raw = (
            "### What Was Added\n"
            "1. **Item Table ([`src/db/schema.ts`](file:///Users/Shreeji/Downloads/app/src/db/schema.ts#L43))**:\n"
            "- Added `itemAverages` & `<T>`.\n"
            "* `npx tsc --noEmit` succeeded.\n"
        )
        rendered = markdown_to_telegram_html(raw)
        self.assertIn("<b>What Was Added</b>", rendered)
        self.assertIn("<code>src/db/schema.ts</code>", rendered)
        self.assertNotIn("file://", rendered)
        self.assertIn("• Added <code>itemAverages</code> &amp; <code>&lt;T&gt;</code>.", rendered)
        self.assertIn("• <code>npx tsc --noEmit</code> succeeded.", rendered)

    def test_install_and_uninstall_hook_preserves_existing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            hooks_path = Path(tmp) / "hooks.json"
            hooks_path.write_text(json.dumps({"other-hook": {"enabled": True}}), encoding="utf-8")

            install_hook(hooks_path, python_bin="/usr/bin/python3")
            data = json.loads(hooks_path.read_text(encoding="utf-8"))
            self.assertIn("other-hook", data)
            self.assertIn(HOOK_KEY, data)
            self.assertIn("Stop", data[HOOK_KEY])

            removed = uninstall_hook(hooks_path)
            self.assertTrue(removed)
            data_after = json.loads(hooks_path.read_text(encoding="utf-8"))
            self.assertIn("other-hook", data_after)
            self.assertNotIn(HOOK_KEY, data_after)

    def test_load_dotenv(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            env_file = Path(tmp) / ".env"
            env_file.write_text('FOO_TEST_NEMO="bar"\n# comment\n', encoding="utf-8")
            loaded = load_dotenv(env_file)
            self.assertEqual(loaded["FOO_TEST_NEMO"], "bar")

    def test_format_notification_fallback_when_no_reply(self) -> None:
        msg = format_notification({"terminationReason": "ERROR", "error": "boom", "cwd": "/tmp/app"}, "")
        self.assertIn("<b>[app]</b> Task finished (ERROR)", msg)
        self.assertIn("<b>Error:</b> boom", msg)

    def test_preflight_and_os_detection(self) -> None:
        os_name = get_os()
        self.assertIn(os_name, ("macos", "windows", "linux"))
        res = check_prerequisites()
        self.assertTrue(res.python_ok)
        self.assertEqual(res.os_name, os_name)

    def test_workspace_hooks_path_and_env_arg(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "myproj"
            env_file = ws / ".nemo" / ".env"
            hooks_path = resolve_hooks_path(workspace=ws)
            self.assertEqual(hooks_path, ws.resolve() / ".agents" / "hooks.json")
            install_hook(hooks_path, python_bin="python3", env_file=env_file)
            data = json.loads(hooks_path.read_text(encoding="utf-8"))
            cmd = data[HOOK_KEY]["Stop"][0]["command"]
            self.assertIn("--env", cmd)
            self.assertIn(".nemo", cmd)

    def test_conversation_id_isolation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            transcript = Path(tmp) / "transcript.jsonl"
            transcript.write_text(
                json.dumps({"source": "MODEL", "type": "PLANNER_RESPONSE", "content": "Editor reply"}) + "\n",
                encoding="utf-8",
            )
            cfg = Config(telegram_bot_token="tok", telegram_chat_id="12345", conversation_id="conv-editor")
            tg = FakeTelegram()

            # Different conversationId -> ignored
            process_hook_payload(
                {"conversationId": "conv-other", "transcriptPath": str(transcript)},
                cfg,
                tg=tg,  # type: ignore[arg-type]
            )
            self.assertEqual(len(tg.sent), 0)

            # Matching conversationId -> forwarded
            process_hook_payload(
                {"conversationId": "conv-editor", "transcriptPath": str(transcript)},
                cfg,
                tg=tg,  # type: ignore[arg-type]
            )
            self.assertEqual(len(tg.sent), 1)
            self.assertEqual(tg.sent[0][1], "Editor reply")


if __name__ == "__main__":
    unittest.main()
