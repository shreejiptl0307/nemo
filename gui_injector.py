"""macOS GUI automation helper to inject prompts into an open desktop AI app."""

from __future__ import annotations

import subprocess
import time


def _escape_applescript(text: str) -> str:
    return text.replace("\\", "\\\\").replace('"', '\\"')


def is_app_running(app_name: str) -> bool:
    """Return True if the named macOS application is currently running."""
    escaped = _escape_applescript(app_name)
    script = f'tell application "System Events" to (name of processes) contains "{escaped}"'
    res = subprocess.run(["osascript", "-e", script], capture_output=True, text=True)
    return res.returncode == 0 and res.stdout.strip().lower() == "true"


def _get_clipboard() -> bytes:
    res = subprocess.run(["pbpaste"], capture_output=True)
    return res.stdout if res.returncode == 0 else b""


def _set_clipboard(data: bytes) -> None:
    subprocess.run(["pbcopy"], input=data, check=True)


def inject_prompt_to_app(
    app_name: str,
    prompt: str,
    *,
    focus_shortcut: str = "",
    paste_delay_seconds: float = 0.25,
) -> None:
    """Bring `app_name` to front, paste `prompt` into the active input, and press Return.

    Requires macOS Accessibility permission for the terminal/Python process running the bot.
    """
    if not prompt.strip():
        raise ValueError("Prompt cannot be empty.")

    previous_clipboard = _get_clipboard()
    escaped_app = _escape_applescript(app_name)

    try:
        _set_clipboard(prompt.encode("utf-8"))

        shortcut_block = ""
        if focus_shortcut:
            # Example format: "l using {command down}"
            shortcut_block = f'keystroke {focus_shortcut}\n        delay {paste_delay_seconds}\n'

        applescript = f'''
tell application "{escaped_app}" to activate
delay {paste_delay_seconds}
tell application "System Events"
    {shortcut_block}    keystroke "v" using {{command down}}
    delay {paste_delay_seconds}
    key code 36
end tell
'''
        res = subprocess.run(["osascript", "-e", applescript], capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError(
                f"AppleScript failed for '{app_name}': {res.stderr.strip() or res.stdout.strip()}"
            )
    finally:
        # Small delay before restoring clipboard so the target app finishes reading Cmd+V.
        time.sleep(0.2)
        try:
            _set_clipboard(previous_clipboard)
        except Exception:
            pass
