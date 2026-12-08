# Nemo — Telegram <-> Desktop AI Bridge

Control your open Antigravity (or Claude / Codex) desktop session from Telegram when you are away from your laptop, and receive the agent's replies back in Telegram formatted just like Antigravity.

Works on **macOS**, **Windows**, and **Linux** (X11 & Wayland) with **zero external Python packages**.

## Quick Install (macOS, Windows, Linux)

### 1. Clone & Setup
```bash
git clone https://github.com/shreejiptl0307/nemo.git
cd nemo
python3 setup.py --workspace /path/to/your/project
```
*(On Windows, use `python` instead of `python3`.)*

`setup.py` automatically:
1. Checks OS prerequisites (and offers to install missing Linux tools like `xdotool`/`xclip` or `wtype`/`wl-clipboard`).
2. Asks **only** for your Telegram Bot Token (from `@BotFather`).
3. Renames the bot's display name in Telegram to your project/chat name.
4. Auto-detects your `chat_id` when you send `/start` to the bot.
5. Saves an isolated `<project>/.nemo/.env` and installs `<project>/.agents/hooks.json` locked to that chat.

### 2. Start the Bot
```bash
python3 bot.py --env /path/to/your/project/.nemo/.env
```
- **macOS**: If prompted on first paste, enable **Accessibility** for your terminal app in **System Settings -> Privacy & Security -> Accessibility**.
- **Windows**: Uses built-in PowerShell (`SetForegroundWindow` + `Set-Clipboard` + `SendKeys`). No extra installs needed.
- **Linux**: Uses `xdotool` + `xclip`/`xsel` (X11) or `wtype` + `wl-copy` (Wayland).

### Telegram Commands
- `/status` — Check if the target app is currently running
- `/app <Name>` — Switch target app (e.g. `/app Antigravity`, `/app Antigravity IDE`, `/app Claude`, `/app Codex`)
- `/id` — Show your Telegram `chat_id`
- `/ping` — Health check
