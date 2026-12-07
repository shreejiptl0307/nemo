"""Cross-platform GUI automation helper (macOS, Windows, Linux) to inject prompts into an open AI app."""

from __future__ import annotations

import platform
import shutil
import subprocess
import time


def _escape_applescript(text: str) -> str:
    return text.replace("\\", "\\\\").replace('"', '\\"')


def _escape_powershell_single(text: str) -> str:
    return text.replace("'", "''")


def get_os() -> str:
    """Return normalized OS name: 'macos', 'windows', or 'linux'."""
    system = platform.system().lower()
    if system == "darwin":
        return "macos"
    if system == "windows":
        return "windows"
    return "linux"


def is_app_running(app_name: str) -> bool:
    """Return True if the named application appears to be running on the current OS."""
    os_name = get_os()
    if os_name == "macos":
        escaped = _escape_applescript(app_name)
        script = f'tell application "System Events" to (name of processes) contains "{escaped}"'
        res = subprocess.run(["osascript", "-e", script], capture_output=True, text=True)
        return res.returncode == 0 and res.stdout.strip().lower() == "true"

    if os_name == "windows":
        escaped = _escape_powershell_single(app_name)
        ps = (
            f"Get-Process | Where-Object {{ $_.MainWindowTitle -like '*{escaped}*' "
            f"-or $_.ProcessName -like '*{escaped}*' }} | Select-Object -First 1"
        )
        res = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps],
            capture_output=True,
            text=True,
        )
        return res.returncode == 0 and bool(res.stdout.strip())

    # Linux
    res = subprocess.run(["pgrep", "-fi", app_name], capture_output=True, text=True)
    return res.returncode == 0 and bool(res.stdout.strip())


def _inject_macos(
    app_name: str,
    prompt: str,
    focus_shortcut: str,
    paste_delay_seconds: float,
    window_title: str = "",
) -> None:
    prev = subprocess.run(["pbpaste"], capture_output=True)
    previous_clipboard = prev.stdout if prev.returncode == 0 else b""
    escaped_app = _escape_applescript(app_name)
    escaped_title = _escape_applescript(window_title)

    try:
        subprocess.run(["pbcopy"], input=prompt.encode("utf-8"), check=True)
        shortcut_block = ""
        if focus_shortcut:
            shortcut_block = f"keystroke {focus_shortcut}\n        delay {paste_delay_seconds}\n"

        window_focus_block = ""
        if escaped_title:
            window_focus_block = f'''
    try
        tell process "{escaped_app}"
            set frontmost to true
            repeat with w in windows
                if (name of w) contains "{escaped_title}" then
                    perform action "AXRaise" of w
                    exit repeat
                end if
            end repeat
        end tell
    end try
    delay {paste_delay_seconds}'''

        applescript = f'''
tell application "{escaped_app}" to activate
delay {paste_delay_seconds}
tell application "System Events"{window_focus_block}
    {shortcut_block}    keystroke "v" using {{command down}}
    delay {paste_delay_seconds}
    key code 36
end tell
'''
        res = subprocess.run(["osascript", "-e", applescript], capture_output=True, text=True)
        if res.returncode != 0:
            err = res.stderr.strip() or res.stdout.strip()
            if "not allowed to send keystrokes" in err.lower() or "accessibility" in err.lower():
                raise RuntimeError(
                    "macOS Accessibility permission required: open System Settings -> Privacy & Security -> "
                    "Accessibility and enable your terminal app."
                )
            raise RuntimeError(f"AppleScript failed for '{app_name}': {err}")
    finally:
        time.sleep(0.2)
        try:
            subprocess.run(["pbcopy"], input=previous_clipboard, check=False)
        except Exception:
            pass


def _inject_windows(
    app_name: str,
    prompt: str,
    paste_delay_seconds: float,
) -> None:
    delay_ms = max(100, int(paste_delay_seconds * 1000))
    escaped_app = _escape_powershell_single(app_name)
    escaped_prompt = _escape_powershell_single(prompt)

    ps_script = f"""
$ErrorActionPreference = 'Stop'
$prev = Get-Clipboard -Raw -ErrorAction SilentlyContinue
try {{
    Set-Clipboard -Value '{escaped_prompt}'
    $wshell = New-Object -ComObject WScript.Shell
    $activated = $wshell.AppActivate('{escaped_app}')
    if (-not $activated) {{
        $proc = Get-Process | Where-Object {{ $_.MainWindowTitle -like '*{escaped_app}*' -or $_.ProcessName -like '*{escaped_app}*' }} | Select-Object -First 1
        if ($proc -and $proc.MainWindowHandle -ne 0) {{
            $activated = $wshell.AppActivate($proc.Id)
        }}
    }}
    if (-not $activated) {{
        throw "Could not find or focus window matching '{escaped_app}'."
    }}
    Start-Sleep -Milliseconds {delay_ms}
    $wshell.SendKeys('^v')
    Start-Sleep -Milliseconds {delay_ms}
    $wshell.SendKeys('{{ENTER}}')
}} finally {{
    Start-Sleep -Milliseconds 200
    if ($null -ne $prev) {{
        Set-Clipboard -Value $prev -ErrorAction SilentlyContinue
    }}
}}
"""
    res = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_script],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if res.returncode != 0:
        raise RuntimeError(
            f"Windows PowerShell injection failed for '{app_name}': {res.stderr.strip() or res.stdout.strip()}"
        )


def _inject_linux(
    app_name: str,
    prompt: str,
    paste_delay_seconds: float,
) -> None:
    if shutil.which("xdotool"):
        clip_cmd: list[str] | None = None
        if shutil.which("xclip"):
            clip_cmd = ["xclip", "-selection", "clipboard"]
        elif shutil.which("xsel"):
            clip_cmd = ["xsel", "--clipboard", "--input"]

        if clip_cmd is None:
            raise RuntimeError(
                "Missing Linux clipboard tool (xclip or xsel). Run 'python3 preflight.py' to install it."
            )

        subprocess.run(clip_cmd, input=prompt.encode("utf-8"), check=True)
        win = subprocess.run(
            ["xdotool", "search", "--name", app_name],
            capture_output=True,
            text=True,
        )
        win_ids = [line.strip() for line in win.stdout.splitlines() if line.strip()]
        if not win_ids:
            raise RuntimeError(f"Could not find an open window matching '{app_name}' via xdotool.")

        subprocess.run(["xdotool", "windowactivate", "--sync", win_ids[-1]], check=True)
        time.sleep(paste_delay_seconds)
        subprocess.run(["xdotool", "key", "--clearmodifiers", "ctrl+v"], check=True)
        time.sleep(paste_delay_seconds)
        subprocess.run(["xdotool", "key", "--clearmodifiers", "Return"], check=True)
        return

    if shutil.which("wtype") and shutil.which("wl-copy"):
        subprocess.run(["wl-copy"], input=prompt.encode("utf-8"), check=True)
        time.sleep(paste_delay_seconds)
        subprocess.run(["wtype", "-M", "ctrl", "v", "-m", "ctrl"], check=True)
        time.sleep(paste_delay_seconds)
        subprocess.run(["wtype", "-k", "Return"], check=True)
        return

    raise RuntimeError(
        "Missing Linux GUI automation tools (need xdotool + xclip/xsel on X11, or wtype + wl-clipboard on Wayland). "
        "Run 'python3 preflight.py' to check and install them."
    )


def inject_prompt_to_app(
    app_name: str,
    prompt: str,
    *,
    window_title: str = "",
    focus_shortcut: str = "",
    paste_delay_seconds: float = 0.25,
) -> None:
    """Bring `app_name` (and optional `window_title`) to front, paste `prompt`, and press Return."""
    if not prompt.strip():
        raise ValueError("Prompt cannot be empty.")

    os_name = get_os()
    if os_name == "macos":
        _inject_macos(app_name, prompt, focus_shortcut, paste_delay_seconds, window_title=window_title)
    elif os_name == "windows":
        _inject_windows(window_title or app_name, prompt, paste_delay_seconds)
    else:
        _inject_linux(window_title or app_name, prompt, paste_delay_seconds)
