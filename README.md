# Nemo — Telegram <-> Desktop AI Bridge

Control your open Antigravity (or Claude / Codex) desktop session from Telegram when you are away from your laptop, and receive the agent's final replies back in Telegram automatically.

Works on **macOS**, **Windows**, and **Linux** (X11 & Wayland) with **zero external Python packages**.

## How It Works

1. **Telegram -> Desktop App (`bot.py` + `gui_injector.py`)**:
   - Runs a lightweight Telegram long-polling bot.
   - When you send a prompt from Telegram, it focuses `TARGET_APP`, pastes your prompt into the active chat box (preserving your clipboard), and presses `Enter`:
     - **macOS**: `osascript` + `pbcopy`/`pbpaste`
     - **Windows**: PowerShell (`WScript.Shell` + `Set-Clipboard`)
     - **Linux**: `xdotool` + `xclip`/`xsel` (X11) or `wtype` + `wl-copy` (Wayland)
2. **Antigravity -> Telegram (`hook_notify.py`)**:
   - Registered as an Antigravity `Stop` hook in `.agents/hooks.json` (per-project) or `~/.gemini/config/hooks.json` (global).
   - Whenever Antigravity finishes a turn, it reads the latest assistant reply from `transcriptPath` and forwards it to your Telegram chat.

## Easy Setup (Any Laptop / OS)

### 1. Check Prerequisites (Auto-Installs Missing Tools)
```bash
python3 preflight.py
```
*(Use `python` on Windows.)*
- On **Linux**, if `xdotool`/`xclip` (X11) or `wtype`/`wl-clipboard` (Wayland) is missing, `preflight.py` asks and installs them automatically.
- On **macOS**, grant **Accessibility** permission to your terminal app in **System Settings -> Privacy & Security -> Accessibility**.
- On **Windows**, PowerShell is built in (Windows 10/11).

### 2. Connect a Project / Ongoing Chat (Interactive)
Run `setup.py` pointing at your project folder:
```bash
python3 setup.py --workspace /path/to/your/project
```
It will:
1. Check OS prerequisites (and offer to install anything missing).
2. Ask for your Telegram Bot Token (from `@BotFather`).
3. Auto-detect your `TELEGRAM_CHAT_ID` when you send `/start` to your bot.
4. Save an isolated `<project>/.nemo/.env` and install `<project>/.agents/hooks.json`.

### 3. Start the Bot
```bash
python3 bot.py --env /path/to/your/project/.nemo/.env
```
*(Or simply `python3 bot.py` if using the root `.env`.)*

### Telegram Commands
- `/status` — Check if the target app is currently running
- `/app <Name>` — Switch target app (e.g. `/app Antigravity`, `/app Antigravity IDE`, `/app Claude`, `/app Codex`)
- `/id` — Show your Telegram `chat_id`
- `/ping` — Health check
